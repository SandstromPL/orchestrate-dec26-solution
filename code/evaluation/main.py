"""Evaluate a full run from its traces and write evaluation.md and usage_report.md.

    .venv/bin/python code/evaluation/main.py

reads code/traces/ (one trace per scored case, written by code/main.py, plus usage_log.jsonl) and
writes code/evaluation/evaluation.md (one verdict per case) and code/evaluation/usage_report.md.
Options: --traces DIR, --out-dir DIR, --sample-csv PATH (a run over the 37 worked samples, scored
column by column against dataset/sample_output.csv).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from allocator import Plan  # noqa: E402
from data import Dataset  # noqa: E402
from evaluation.checks import evaluate_case  # noqa: E402
from evaluation.media_accuracy import media_accuracy  # noqa: E402
from evaluation.score_samples import score  # noqa: E402
from evaluation.usage import PRICES, PRICING_SOURCE, media_index_usage, usage_summary  # noqa: E402
from writer import HEADER, plan_to_row  # noqa: E402

HOW_IT_WORKS = """\
Every scored case is re-checked from its trace and the dataset, without trusting the agent:
- **Evidence:** every cited record exists and was published on or before the case's `as_of`; the agent
  retrieved the eligible scopes and every record it cites (preloaded context or tool results).
- **Reasoning:** each decision metric is recomputed from the raw reports (spend, qualifying outcomes,
  primary and secondary values, statuses, limit check); completed comparisons are analyzed when the request
  asks about a test, findings quote results, proposed tests state the secondary limit and carry cost and
  deadline checks when the request prices or dates them; video timestamps match reported segments and
  quoted copy matches the ad; numbers in the rationale trace back to code-computed values (or simple
  arithmetic on them).
- **Decision:** the plan passes the same gates as the run (eligible scope, client ad, caps, live limits,
  secondary limit, budget reconciliation); fallbacks and deviations from the baseline are reported with
  their reasons.

FAIL means a rule is broken or a number is wrong. WARN flags something a reviewer should read. PASS
means every check held.

What PASS does not mean: the checks prove the plan is legal, its numbers are right and its claims are
traceable, not that it is the best plan. Whether the agent read an ambiguous request the way the client
meant is judged only on the 37 worked samples (the development score below). Metric values are
recomputed independently with SQL over the raw tables (`evaluation/independent.py`), not with the code
that produced them, and `output.csv` is compared row by row with the traces."""


def _fmt(n: float) -> str:
    return f"{n:,.0f}" if float(n).is_integer() else f"{n:,.4f}".rstrip("0")


def _load_traces(traces_dir: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(traces_dir).glob("case_*.json"))]


def render_usage(summary: dict, media: dict, run_note: str) -> str:
    lines = ["# Token usage and cost", "", run_note, "",
             f"Provider: DeepSeek (OpenAI-compatible API). Prices: {PRICING_SOURCE}. Each call is priced at the",
             "peak or off-peak rate of the hour it was made (peak: 01:00-04:00 and 06:00-10:00 UTC, Mon-Fri).", "",
             "## Final run", "",
             "| Model | Purpose | Live calls | Cached calls | Input tokens (cache hit / miss) | Output tokens | Est. cost |",
             "|---|---|---|---|---|---|---|"]
    for model, m in summary["models"].items():
        purposes = ", ".join(f"{k} {v}" for k, v in sorted(m["by_purpose"].items())) or "-"
        lines.append(f"| {model} | {purposes} | {m['live_calls']:,} | {m['cached_calls']:,} | "
                     f"{m['input_tokens']:,} ({m['cache_hit_tokens']:,} / {m['cache_miss_tokens']:,}) | "
                     f"{m['output_tokens']:,} | ${m['cost_usd']:.4f} |")
    req = summary["requests"]
    lines += ["", "| Total | Value |", "|---|---|",
              f"| Requests in the run | {req:,} |",
              f"| Input tokens | {summary['total_input_tokens']:,} |",
              f"| Output tokens | {summary['total_output_tokens']:,} |",
              f"| Of which thinking (reasoning) tokens | {summary['total_reasoning_tokens']:,} |",
              f"| Total tokens | {summary['total_tokens']:,} |",
              f"| Average tokens per request | {summary['avg_tokens_per_request']:,} |",
              f"| Estimated total cost | ${summary['total_cost_usd']:.4f} |",
              f"| Estimated cost per request | ${summary['cost_per_request_usd']:.5f} |",
              "", "## One-time media catalog (reused by every run)", "",
              f"Built once by `code/tools/media_prep.py` with deepseek-flash vision: {media['calls']} calls, "
              f"{media['input_tokens']:,} input and {media['output_tokens']:,} output tokens, about "
              f"${media['cost_usd']:.4f}. The final run reads the stored catalog, so these tokens are not repeated.",
              "", "## Notes", "",
              "- Cached calls replay a stored response for an identical request and cost nothing; the final run was",
              "  made with fresh calls so the figures above are real spend.",
              "- DeepSeek prices cache-hit input (repeated prompt prefixes within a case) far below cache-miss input.",
              f"- Rates used: {json.dumps(PRICES)} (USD per 1M tokens)."]
    return "\n".join(lines) + "\n"


def check_output_csv(output_csv: Path, traces: list[dict], ds: Dataset) -> tuple[list[str], list[str]]:
    """Problems with output.csv itself, and the case IDs whose row differs from the plan in their trace."""
    problems, mismatches = [], []
    with Path(output_csv).open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    if reader.fieldnames != HEADER:
        problems.append(f"header is {reader.fieldnames}, expected {HEADER}")
    by_id = {r["case_id"]: r for r in rows}
    if len(by_id) != len(rows):
        problems.append("duplicate case_id rows")
    traced = {t["case_id"]: t for t in traces}
    expected_ids = set(ds.requests) if set(traced) <= set(ds.requests) and len(traced) == len(ds.requests) else set(traced)
    if set(by_id) != expected_ids:
        problems.append(f"{len(expected_ids - set(by_id))} case IDs missing, {len(set(by_id) - expected_ids)} unexpected")
    for case_id, trace in traced.items():
        if case_id in by_id and by_id[case_id] != plan_to_row(case_id, Plan.from_dict(trace["final_plan"])):
            mismatches.append(case_id)
    return problems, sorted(mismatches)


def build_reports(ds: Dataset, traces_dir: Path, out_dir: Path, sample_csv: Path | None = None,
                  output_csv: Path | None = None) -> dict:
    traces = _load_traces(traces_dir)
    verdicts = [evaluate_case(ds, t) for t in traces]
    counts = Counter(v.verdict for v in verdicts)
    sources = Counter(t.get("source") for t in traces)
    by_check = Counter(item.split(":")[0] for v in verdicts for item in v.failures + v.warnings)
    deviations = sum(1 for t in traces if t.get("baseline_deviation"))
    media = media_accuracy()
    first = traces[0] if traces else {}

    lines = ["# Evaluation report", "",
             f"Run evaluated on {time.strftime('%Y-%m-%d %H:%M %Z')}: {len(traces)} cases, model "
             f"{first.get('model')}, prompt {first.get('prompt_version')}, thinking {first.get('thinking')}, "
             f"reasoning effort {first.get('reasoning_effort')}.", "",
             "## How the evaluator works", "", HOW_IT_WORKS, "",
             "## Summary", "", "| Verdict | Cases |", "|---|---|"]
    lines += [f"| {k} | {counts.get(k, 0)} |" for k in ("PASS", "WARN", "FAIL")]
    lines += ["", "| Plan source | Cases |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sources.most_common()]
    lines += ["", f"Deviations from the baseline allocation with a quoted reason: {deviations}.", "",
              "| Check | Findings |", "|---|---|"] + [f"| {k} | {v} |" for k, v in by_check.most_common()]
    csv_problems, csv_mismatches = ([], [])
    if output_csv is not None and Path(output_csv).exists():
        csv_problems, csv_mismatches = check_output_csv(Path(output_csv), traces, ds)
        lines += ["", "## Output file check", "",
                  f"`{Path(output_csv).name}`: {len(csv_problems)} file problems, {len(csv_mismatches)} rows that do not "
                  "match their trace."]
        lines += [f"- {p}" for p in csv_problems] + [f"- {c}: row does not match its trace" for c in csv_mismatches]
    lines += ["", "## Vision catalog accuracy", "",
              f"{media['passed']} of {media['checks']} hand-checked labels match the catalog "
              f"(`evaluation/gold_media.json`, 10 files)."] + [f"- Miss: {m}" for m in media["misses"]]
    if sample_csv is not None and Path(sample_csv).exists():
        s = score(Path(sample_csv), config.DATASET_DIR / "sample_output.csv")
        failures = s.pop("failures_by_case")
        lines += ["", "## Development score on the 37 worked samples", "", "| Measure | Result |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in s.items()]
        lines += [f"- {cid}: {', '.join(f) if isinstance(f, dict) else f}" for cid, f in failures.items()]
    lines += ["", "## Verdicts by case", ""]
    for v in verdicts:
        lines.append(f"### {v.case_id} — {v.verdict}")
        lines += [f"- FAIL {x}" for x in v.failures] + [f"- WARN {x}" for x in v.warnings] + [f"- {x}" for x in v.notes]
        lines.append("")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "evaluation.md").write_text("\n".join(lines), encoding="utf-8")

    usage = usage_summary(Path(traces_dir) / "usage_log.jsonl", requests=len(traces))
    catalog = json.loads(config.MEDIA_INDEX_PATH.read_text(encoding="utf-8"))
    note = f"Run over {len(traces)} requests; usage from `traces/usage_log.jsonl` (one line per model call)."
    (out_dir / "usage_report.md").write_text(render_usage(usage, media_index_usage(catalog), note), encoding="utf-8")
    return {"verdicts": {k: counts.get(k, 0) for k in ("PASS", "WARN", "FAIL")}, "sources": dict(sources),
            "usage": usage, "csv_problems": csv_problems, "csv_mismatches": csv_mismatches}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--traces", type=Path, default=config.CODE_DIR / "traces")
    parser.add_argument("--out-dir", type=Path, default=config.CODE_DIR / "evaluation")
    parser.add_argument("--sample-csv", type=Path, help="output.csv of a run over the 37 worked samples")
    parser.add_argument("--output-csv", type=Path, default=config.REPO_DIR / "output.csv",
                        help="the submitted output.csv, checked row by row against the traces")
    args = parser.parse_args()
    summary = build_reports(Dataset.load(config.DATASET_DIR), args.traces, args.out_dir, args.sample_csv, args.output_csv)
    print(json.dumps({k: v for k, v in summary.items() if k != "usage"}, indent=1))
    if summary["csv_problems"] or summary["csv_mismatches"]:
        print("output.csv does not match the traces; see evaluation.md")
    print(f"usage: {summary['usage']['total_tokens']:,} tokens, ${summary['usage']['total_cost_usd']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
