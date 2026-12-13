"""output.csv must match the published header and use compact JSON cells."""

import csv
import json

import config
from allocator import Plan
from writer import HEADER, plan_to_row, write_csv


def _plan(**kw):
    base = dict(allocations=[], unallocated_budget_usd=40.0, decision_metrics=[], creative_recommendations=[],
                comparisons=[], evidence_refs=[], rationale="Hold the budget.", source="baseline")
    base.update(kw)
    return Plan(**base)


def test_header_matches_published_submission_header():
    published = (config.DATASET_DIR / "output.csv").read_text(encoding="utf-8").strip()
    assert ",".join(HEADER) == published


def test_empty_lists_and_whole_numbers():
    row = plan_to_row("case_x", _plan())
    assert row["allocations_json"] == "[]"
    assert row["unallocated_budget_usd"] == "40"


def test_json_cells_are_compact_and_round_trip():
    alloc = [{"ad_variant_id": "ad_1", "scope": {"scope_id": "scope_1"}, "allocation_usd": 55.0}]
    row = plan_to_row("case_x", _plan(allocations=alloc, unallocated_budget_usd=12.5))
    assert row["allocations_json"] == '[{"ad_variant_id":"ad_1","scope":{"scope_id":"scope_1"},"allocation_usd":55}]'
    assert row["unallocated_budget_usd"] == "12.5"


def test_write_csv_round_trips_text_with_commas_and_quotes(tmp_path):
    path = tmp_path / "out.csv"
    write_csv(path, [plan_to_row("case_x", _plan(rationale='Use "text", not video.'))])
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert rows[0]["rationale"] == 'Use "text", not video.'
    assert json.loads(rows[0]["evidence_refs_json"]) == []
    assert b"\r\n" not in path.read_bytes()
