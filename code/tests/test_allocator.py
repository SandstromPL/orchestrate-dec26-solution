"""Baseline allocation: the deterministic plan used as the agent's starting point and fallback."""

import csv
import json

import pytest

import config
from allocator import Plan, baseline_plan, pair_cap
from data import Dataset
from gates import check_plan
from metrics import case_pairs

csv.field_size_limit(10**8)


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


def _allocs(items):
    return {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"]) for a in items}


def test_blocked_limit_caps_pair_at_zero(ds):
    req = ds.request("case_17")
    cap, sources = pair_cap(ds, req, "ad_71", "scope_114")
    assert cap == 0 and "ad-limit_02" in sources


def test_baseline_case_01_matches_worked_plan(ds):
    plan = baseline_plan(ds, ds.request("case_01"))
    assert _allocs(plan.allocations) == {("ad_12", "scope_110"): 55.0, ("ad_13", "scope_29"): 110.0}
    assert plan.unallocated_budget_usd == 15.0
    assert plan.source == "baseline"


def test_baseline_matches_at_least_36_sample_allocations(ds):
    with open(config.DATASET_DIR / "sample_output.csv", encoding="utf-8") as fh:
        samples = {r["case_id"]: r for r in csv.DictReader(fh)}
    exact = sum(
        _allocs(baseline_plan(ds, ds.request(cid)).allocations) == _allocs(json.loads(row["allocations_json"]))
        for cid, row in samples.items()
    )
    assert exact >= 36


def test_baseline_never_funds_pending_or_failing_pairs(ds):
    for case_id in list(ds.requests)[:500]:
        req = ds.request(case_id)
        status = {(p.ad_id, p.scope_id): p for p in case_pairs(ds, req)}
        for a in baseline_plan(ds, req).allocations:
            pm = status[(a["ad_variant_id"], a["scope"]["scope_id"])]
            assert pm.secondary["meets_limit"] is True and pm.primary["status"] == "confirmed"


def test_every_scored_baseline_passes_the_gates(ds):
    failures = {}
    for case_id in ds.requests:
        req = ds.request(case_id)
        plan = baseline_plan(ds, req)
        errors = check_plan(ds, req, plan, retrieved_ids=None)
        if errors:
            failures[case_id] = errors
    assert failures == {}


def test_plan_is_a_dataclass_with_source(ds):
    plan = baseline_plan(ds, ds.request("case_32"))
    assert isinstance(plan, Plan) and plan.rationale and plan.evidence_refs


def test_current_zero_limit_blocks_the_pair_despite_a_later_release(ds):
    cap, sources = pair_cap(ds, ds.request("case_62"), "ad_135", "scope_674")
    assert cap == 0 and "ad-limit_138" in sources


def test_baseline_rationale_states_an_exact_tie(ds):
    plan = baseline_plan(ds, ds.request("case_132"))
    assert "tie" in plan.rationale.lower() and "ad_11" in plan.rationale
