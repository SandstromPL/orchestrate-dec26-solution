"""Compare a run's output with the 37 worked plans in dataset/sample_output.csv, column by column.

Usage (from the repository root):
    .venv/bin/python code/evaluation/score_samples.py code/.cache/runs/<run>/output.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402

csv.field_size_limit(10**8)


def _rows(path: Path) -> dict[str, dict]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return {r["case_id"]: r for r in csv.DictReader(fh)}


def _allocs(cell: str) -> set[tuple]:
    return {(a["ad_variant_id"], a["scope"]["scope_id"], round(float(a["allocation_usd"]), 2)) for a in json.loads(cell)}


def _metrics(cell: str) -> dict[tuple, dict]:
    return {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in json.loads(cell)}


def _same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) < 0.011
    return a == b


def _metric_checks(got: dict, exp: dict) -> tuple[int, int]:
    ok = total = 0
    for key, e in exp.items():
        g = got.get(key)
        for field in ("spend_usd", "qualifying_outcomes"):
            if field in e:
                total += 1
                ok += bool(g) and _same(g.get(field), e[field])
        for side in ("primary", "secondary"):
            for field in ("value", "status", "meets_limit"):
                if field in e[side]:
                    total += 1
                    ok += bool(g) and _same(g[side].get(field), e[side][field])
    return ok, total


def _comparison_shape(cell: str) -> tuple:
    items = json.loads(cell)
    return (sorted(c["status"] for c in items),
            sorted(c.get("comparison_id") or "" for c in items if c["status"] == "analyzed"))


def score(run_csv: Path, sample_csv: Path) -> dict:
    run, exp = _rows(run_csv), _rows(sample_csv)
    result = {"cases": 0, "missing": 0, "allocations_exact": 0, "unallocated_exact": 0,
              "metric_pairs_exact": 0, "comparison_shape_match": 0, "creative_presence_match": 0}
    metric_ok = metric_total = 0
    jaccard = []
    per_case = {}
    for case_id, e in exp.items():
        result["cases"] += 1
        g = run.get(case_id)
        if g is None:
            result["missing"] += 1
            per_case[case_id] = "missing"
            continue
        checks = {
            "allocations": _allocs(g["allocations_json"]) == _allocs(e["allocations_json"]),
            "unallocated": abs(float(g["unallocated_budget_usd"]) - float(e["unallocated_budget_usd"])) < 0.011,
            "metric_pairs": set(_metrics(g["decision_metrics_json"])) == set(_metrics(e["decision_metrics_json"])),
            "comparisons": _comparison_shape(g["comparisons_json"]) == _comparison_shape(e["comparisons_json"]),
            "creative": bool(json.loads(g["creative_recommendations_json"])) == bool(json.loads(e["creative_recommendations_json"])),
        }
        result["allocations_exact"] += checks["allocations"]
        result["unallocated_exact"] += checks["unallocated"]
        result["metric_pairs_exact"] += checks["metric_pairs"]
        result["comparison_shape_match"] += checks["comparisons"]
        result["creative_presence_match"] += checks["creative"]
        ok, total = _metric_checks(_metrics(g["decision_metrics_json"]), _metrics(e["decision_metrics_json"]))
        metric_ok += ok
        metric_total += total
        got_ids = {r["source_id"] for r in json.loads(g["evidence_refs_json"])}
        exp_ids = {r["source_id"] for r in json.loads(e["evidence_refs_json"])}
        jaccard.append(len(got_ids & exp_ids) / len(got_ids | exp_ids) if got_ids | exp_ids else 1.0)
        per_case[case_id] = {k: v for k, v in checks.items() if not v}
    result["metric_values_match_pct"] = round(100.0 * metric_ok / metric_total, 2) if metric_total else 100.0
    result["evidence_id_jaccard_avg"] = round(sum(jaccard) / len(jaccard), 3) if jaccard else 0.0
    result["failures_by_case"] = {k: v for k, v in per_case.items() if v}
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_csv", type=Path)
    parser.add_argument("--sample", type=Path, default=config.DATASET_DIR / "sample_output.csv")
    args = parser.parse_args()
    result = score(args.run_csv, args.sample)
    failures = result.pop("failures_by_case")
    for key, value in result.items():
        print(f"{key:28s} {value}")
    for case_id, failed in failures.items():
        print(f"  {case_id}: {failed if failed == 'missing' else ', '.join(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
