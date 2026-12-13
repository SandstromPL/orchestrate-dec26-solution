"""Standard citations: every compared pair's reports, and the funded pairs' scopes, deliveries and limits."""

import pytest

import config
from allocator import baseline_plan
from data import Dataset
from evidence import merge_evidence, standard_evidence
from metrics import case_pairs


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


def test_cites_reports_of_every_compared_pair_and_funded_details(ds):
    req = ds.request("case_01")
    allocations = [{"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_110"}, "allocation_usd": 55}]
    refs = standard_evidence(ds, req, case_pairs(ds, req), allocations)
    ids = [r["source_id"] for r in refs]
    assert len(ids) == len(set(ids))
    # both Boston arms and the Seattle video, funded or not
    assert {"outcome-report_02", "secondary-report_01", "outcome-report_04", "secondary-report_02",
            "outcome-report_06", "secondary-report_03", "secondary-report_04"} <= set(ids)
    assert {"case_01", "scope_110", "ad-limit_01"} <= set(ids)
    detail = next(r["detail"] for r in refs if r["source_id"] == "secondary-report_01")
    assert "3 of 25" in detail and "12" in detail


def test_pending_secondary_detail_says_when_it_settles(ds):
    req = ds.request("case_01")
    refs = standard_evidence(ds, req, case_pairs(ds, req), [])
    detail = next(r["detail"] for r in refs if r["source_id"] == "secondary-report_04")
    assert "pending" in detail and "Jun 8" in detail


def test_merge_keeps_the_agents_wording_for_the_same_record():
    agent = [{"source_id": "case_01", "detail": "agent wording"}]
    standard = [{"source_id": "case_01", "detail": "code wording"}, {"source_id": "scope_29", "detail": "x"}]
    merged = merge_evidence(agent, standard)
    assert merged == [{"source_id": "case_01", "detail": "agent wording"}, {"source_id": "scope_29", "detail": "x"}]


def test_baseline_plan_uses_standard_evidence(ds):
    plan = baseline_plan(ds, ds.request("case_01"))
    assert "secondary-report_04" in {r["source_id"] for r in plan.evidence_refs}
