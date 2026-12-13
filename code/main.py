"""One command from the marketing requests to output.csv.

    .venv/bin/python code/main.py

runs every scored request through the agent and writes ../output.csv (repository root) plus one
trace per case in code/traces/. Steps:
1. Build the media catalog if any file is missing from it (one vision call per media file).
2. Run cases in parallel. Each finished case is checkpointed, so an interrupted run resumes.
3. Every plan passes the deterministic gates; a plan that cannot is replaced by the baseline.
4. Write the CSV in request order and the traces.

Development options: --cases sample (the 37 worked samples), --cases case_01,case_32,
--mode baseline (no model calls), --run-id NAME (resume a named run), --no-cache.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402
from allocator import Plan, baseline_plan  # noqa: E402
from data import Dataset  # noqa: E402
from gates import check_plan  # noqa: E402
from writer import plan_to_row, write_csv  # noqa: E402


def resolve_cases(ds: Dataset, spec: str) -> list[str]:
    if spec == "all":
        return list(ds.requests)
    if spec == "sample":
        return list(ds.sample_requests)
    ids = [c.strip() for c in spec.split(",") if c.strip()]
    for case_id in ids:
        ds.request(case_id)  # raises KeyError for unknown IDs before any work starts
    return ids


def _baseline_record(ds: Dataset, req: dict, source: str = "baseline", reason: str | None = None) -> dict[str, Any]:
    plan = baseline_plan(ds, req)
    plan.source = source
    cited = sorted({ref["source_id"] for ref in plan.evidence_refs})
    trace = {"case_id": req["case_id"], "source": source, "model": None, "model_calls": [], "tool_calls": [],
             "retrieved_ids": cited, "gate_errors": [], "fallback_reason": reason}
    return {"plan": plan, "trace": trace}


def _solve(ds: Dataset, case_id: str, mode: str, agent_ctx: dict | None) -> dict[str, Any]:
    req = ds.request(case_id)
    if mode == "baseline":
        return _baseline_record(ds, req)
    from agent import run_agent  # imported lazily: baseline runs need no model client

    try:
        result = run_agent(ds, req, agent_ctx["catalog"], agent_ctx["llm"], vision_llm=agent_ctx.get("vision_llm"))
        return {"plan": result.plan, "trace": result.trace}
    except Exception as exc:  # any agent failure still yields a valid, labelled row
        record = _baseline_record(ds, req, source="fallback", reason=f"agent error: {type(exc).__name__}: {exc}")
        return record


def run_cases(ds: Dataset, case_ids: list[str], mode: str, run_dir: Path, out_csv: Path, traces_dir: Path,
              workers: int = 16, agent_ctx: dict | None = None, fresh: bool = False) -> dict[str, Any]:
    for case_id in case_ids:
        ds.request(case_id)
    run_dir, traces_dir = Path(run_dir), Path(traces_dir)
    cases_dir = run_dir / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    traces_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    summary: dict[str, Any] = {"cases": len(case_ids), "resumed": 0, "sources": Counter(), "final_gate_failures": 0}
    started = time.monotonic()

    def work(case_id: str) -> dict[str, Any]:
        path = cases_dir / f"{case_id}.json"
        if path.exists() and not fresh:
            with lock:
                summary["resumed"] += 1
            return json.loads(path.read_text(encoding="utf-8"))
        req = ds.request(case_id)
        record = _solve(ds, case_id, mode, agent_ctx)
        plan: Plan = record["plan"]
        errors = check_plan(ds, req, plan, retrieved_ids=None)
        if errors:  # last line of defence: never write a row that breaks the client's limits
            with lock:
                summary["final_gate_failures"] += 1
            fallback = _baseline_record(ds, req, source="fallback", reason="final gate: " + " | ".join(errors))
            fallback["trace"]["agent_trace"] = record["trace"]
            record = fallback
        data = {"case_id": case_id, "plan": record["plan"].to_dict(), "trace": record["trace"]}
        data["trace"]["final_plan"] = data["plan"]
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
        return data

    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(work, case_id): case_id for case_id in case_ids}
        for n, fut in enumerate(as_completed(futures), 1):
            data = fut.result()
            results[data["case_id"]] = data
            summary["sources"][data["plan"]["source"]] += 1
            if n % 25 == 0 or n == len(case_ids):
                print(f"  {n}/{len(case_ids)} cases ({time.monotonic() - started:.0f} s) {dict(summary['sources'])}",
                      flush=True)

    rows = [plan_to_row(case_id, Plan.from_dict(results[case_id]["plan"])) for case_id in case_ids]
    write_csv(out_csv, rows)
    for case_id in case_ids:
        (traces_dir / f"{case_id}.json").write_text(
            json.dumps(results[case_id]["trace"], ensure_ascii=False, indent=1), encoding="utf-8")
    if (run_dir / "usage.jsonl").exists():  # the usage report is rebuilt from the traces folder
        shutil.copyfile(run_dir / "usage.jsonl", traces_dir / "usage_log.jsonl")
    summary["sources"] = dict(summary["sources"])
    summary["seconds"] = round(time.monotonic() - started, 1)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", default="all", help="all | sample | comma-separated case IDs")
    parser.add_argument("--mode", choices=["agent", "baseline"], default="agent")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--run-id", help="name of the run folder under code/.cache/runs (resumes if it exists)")
    parser.add_argument("--out", type=Path, help="CSV path (default: ../output.csv for --cases all)")
    parser.add_argument("--traces-dir", type=Path, help="trace folder (default: code/traces for --cases all)")
    parser.add_argument("--no-cache", action="store_true", help="make fresh model calls instead of cached replies")
    parser.add_argument("--fresh", action="store_true", help="ignore checkpointed cases in the run folder")
    args = parser.parse_args()

    ds = Dataset.load(config.DATASET_DIR)
    case_ids = resolve_cases(ds, args.cases)
    run_id = args.run_id or time.strftime(f"%Y%m%d-%H%M%S-{args.mode}-{args.cases if args.cases in ('all', 'sample') else 'custom'}")
    run_dir = config.CACHE_DIR / "runs" / run_id
    full_run = args.cases == "all"
    out_csv = args.out or (config.REPO_DIR / "output.csv" if full_run else run_dir / "output.csv")
    traces_dir = args.traces_dir or (config.CODE_DIR / "traces" if full_run else run_dir / "traces")

    agent_ctx = None
    if args.mode == "agent":
        from llm import LLM
        from tools.media_prep import build_catalog, catalog_is_complete, load_catalog

        if not catalog_is_complete():
            print("Media catalog incomplete: indexing media files (one vision call per file)...")
            build_catalog()
        cache_dir = run_dir / "fresh_llm_cache" if args.no_cache else None
        agent_llm = LLM(config.AGENT_MODEL, usage_log=run_dir / "usage.jsonl", cache_dir=cache_dir)
        vision_llm = agent_llm if config.VISION_MODEL == config.AGENT_MODEL else \
            LLM(config.VISION_MODEL, usage_log=run_dir / "usage.jsonl", cache_dir=cache_dir)
        agent_ctx = {"catalog": load_catalog(), "llm": agent_llm, "vision_llm": vision_llm}
    print(f"run {run_id}: {len(case_ids)} cases, mode {args.mode}, model {config.AGENT_MODEL if agent_ctx else 'none'}")
    summary = run_cases(ds, case_ids, args.mode, run_dir, out_csv, traces_dir, args.workers, agent_ctx, args.fresh)
    summary.update({"run_id": run_id, "out_csv": str(out_csv), "traces_dir": str(traces_dir)})
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
