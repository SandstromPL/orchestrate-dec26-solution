"""Turn plans into output.csv rows with the published header and compact JSON cells."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from allocator import Plan

HEADER = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]


def _tidy(value: Any) -> Any:
    """Whole-number floats become ints (55.0 -> 55); everything else is kept as is."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_tidy(v) for v in value]
    if isinstance(value, dict):
        return {k: _tidy(v) for k, v in value.items()}
    return value


def compact(value: Any) -> str:
    return json.dumps(_tidy(value), separators=(",", ":"), ensure_ascii=False)


def plan_to_row(case_id: str, plan: Plan) -> dict[str, str]:
    return {
        "case_id": case_id,
        "allocations_json": compact(plan.allocations),
        "unallocated_budget_usd": compact(round(float(plan.unallocated_budget_usd), 2)),
        "decision_metrics_json": compact(plan.decision_metrics),
        "creative_recommendations_json": compact(plan.creative_recommendations),
        "comparisons_json": compact(plan.comparisons),
        "evidence_refs_json": compact(plan.evidence_refs),
        "rationale": " ".join(plan.rationale.split()),
    }


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
