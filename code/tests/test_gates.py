"""The gates must reject every way a plan can break the client's limits or cite unseen evidence."""

import copy

import pytest

import config
from allocator import baseline_plan
from data import Dataset
from gates import check_plan


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


@pytest.fixture()
def case_01(ds):
    req = ds.request("case_01")
    return req, baseline_plan(ds, req)


def _errors(ds, req, plan, retrieved=None):
    return " | ".join(check_plan(ds, req, plan, retrieved_ids=retrieved))


def test_valid_baseline_passes(ds, case_01):
    req, plan = case_01
    assert check_plan(ds, req, plan, retrieved_ids=None) == []


def test_rejects_peer_ad(ds, case_01):
    req, plan = case_01
    peer = next(a for a in ds.ads.values() if a["ad_source"] == "peer")
    bad = copy.deepcopy(plan)
    bad.allocations[0]["ad_variant_id"] = peer["ad_id"]
    assert "E_AD" in _errors(ds, req, bad)


def test_rejects_ineligible_scope(ds, case_01):
    req, plan = case_01
    ineligible = next(s for s in ds.scopes.values() if s["case_id"] and not s["eligible"])
    bad = copy.deepcopy(plan)
    bad.allocations[0]["scope"]["scope_id"] = ineligible["scope_id"]
    assert "E_SCOPE" in _errors(ds, req, bad)


def test_rejects_amount_over_cap(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.allocations[0]["allocation_usd"] += 1  # the first funded pair already sits at its cap
    bad.unallocated_budget_usd -= 1
    assert "E_CAP" in _errors(ds, req, bad)


def test_rejects_budget_that_does_not_reconcile(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.unallocated_budget_usd += 5
    assert "E_BUDGET" in _errors(ds, req, bad)


def test_rejects_funding_a_pair_that_fails_the_secondary_limit(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.allocations = [{"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_110"}, "allocation_usd": 55}]
    bad.unallocated_budget_usd = req["budget_usd"] - 55
    assert "E_SECONDARY" in _errors(ds, req, bad)


def test_rejects_citing_a_source_the_agent_never_retrieved(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.evidence_refs.append({"source_id": "outcome-report_999", "detail": "made up"})
    retrieved = {ref["source_id"] for ref in plan.evidence_refs}
    assert "E_CITE" in _errors(ds, req, bad, retrieved)


def test_rejects_analyzed_comparison_with_unknown_id(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.comparisons = [{"status": "analyzed", "comparison_id": "ab-test_999", "arms": ["arm_01", "arm_02"],
                        "varied": ["x"], "held_fixed": ["y"], "finding": "z"}]
    assert "E_COMPARISON" in _errors(ds, req, bad)


def test_rejects_proposed_comparison_without_decision_rule(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.comparisons = [{"status": "proposed", "comparison_id": None, "arms": ["a", "b"],
                        "varied": ["x"], "held_fixed": ["y"]}]
    assert "E_COMPARISON" in _errors(ds, req, bad)


@pytest.mark.parametrize("amount", [float("nan"), float("inf")])
def test_rejects_non_finite_amounts(ds, case_01, amount):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.allocations[0]["allocation_usd"] = amount
    assert "E_SHAPE" in _errors(ds, req, bad)


def test_rejects_non_finite_unallocated(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.unallocated_budget_usd = float("nan")
    assert "E_BUDGET" in _errors(ds, req, bad)


def test_rejects_creative_recommendation_for_a_peer_ad(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.creative_recommendations = [{"ad_variant_id": "ad_17", "element": "opening", "proposed_change": "x"}]
    assert "E_CREATIVE" in _errors(ds, req, bad)


def test_rejects_test_budget_fields_that_contradict_the_plan(ds, case_01):
    req, plan = case_01  # baseline leaves $15 unallocated
    proposed = {"status": "proposed", "comparison_id": None, "arms": ["a", "b"], "varied": ["opening"],
                "held_fixed": ["audience"], "decision_rule": "Switch if cheaper and uninstalls stay at or below 10%."}
    wrong_room = copy.deepcopy(plan)
    wrong_room.comparisons = [dict(proposed, estimated_cost_usd=10, available_for_test_usd=60, fits_budget=True)]
    assert "available_for_test_usd" in _errors(ds, req, wrong_room)
    wrong_fit = copy.deepcopy(plan)
    wrong_fit.comparisons = [dict(proposed, estimated_cost_usd=50, available_for_test_usd=15, fits_budget=True)]
    assert "fits_budget" in _errors(ds, req, wrong_fit)


def test_non_string_ids_are_shape_errors_not_crashes(ds, case_01):
    req, plan = case_01
    bad = copy.deepcopy(plan)
    bad.allocations[0]["ad_variant_id"] = {"id": "ad_12"}
    bad.comparisons = [{"status": "analyzed", "comparison_id": ["ab-test_01"], "arms": [{"arm": 1}],
                        "varied": ["x"], "held_fixed": ["y"], "finding": "z 1"}]
    bad.creative_recommendations = [{"ad_variant_id": ["ad_13"], "element": "e", "proposed_change": "p"}]
    errors = _errors(ds, req, bad)
    assert "E_SHAPE" in errors and "E_COMPARISON" in errors and "E_CREATIVE" in errors
