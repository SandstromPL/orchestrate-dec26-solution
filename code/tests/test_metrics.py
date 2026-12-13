"""Metrics must reproduce every worked sample and respect the as_of cutoff."""

import csv
import json

import pytest

import config
from data import Dataset
from metrics import case_pairs, pair_metrics, to_decision_metric

csv.field_size_limit(10**8)


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


@pytest.fixture(scope="module")
def samples():
    with open(config.DATASET_DIR / "sample_output.csv", encoding="utf-8") as fh:
        return {row["case_id"]: row for row in csv.DictReader(fh)}


def _expected_rows(samples, case_id):
    return {(d["ad_variant_id"], d["scope"]["scope_id"]): d
            for d in json.loads(samples[case_id]["decision_metrics_json"])}


def test_sample_metric_pairs_match(ds, samples):
    mismatched = []
    for case_id in samples:
        got = {(p.ad_id, p.scope_id) for p in case_pairs(ds, ds.request(case_id))}
        if got != set(_expected_rows(samples, case_id)):
            mismatched.append(case_id)
    assert mismatched == []


def test_sample_metric_values_match(ds, samples):
    problems = []
    for case_id in samples:
        req = ds.request(case_id)
        for (ad, scope), exp in _expected_rows(samples, case_id).items():
            got = to_decision_metric(pair_metrics(ds, req, ad, scope))
            for key in ("spend_usd", "qualifying_outcomes"):
                if key in exp and got[key] != pytest.approx(exp[key]):
                    problems.append((case_id, ad, scope, key, got[key], exp[key]))
            for side in ("primary", "secondary"):
                for key in ("name", "unit", "status", "value", "meets_limit", "operator"):
                    if key not in exp[side]:
                        continue
                    want, have = exp[side][key], got[side].get(key)
                    same = have == pytest.approx(want) if isinstance(want, float) else have == want
                    if not same:
                        problems.append((case_id, ad, scope, side, key, have, want))
                if side == "secondary" and got[side]["limit"] != pytest.approx(float(exp[side]["limit"])):
                    problems.append((case_id, ad, scope, "limit", got[side]["limit"], exp[side]["limit"]))
    assert problems == []


def test_case_32_single_cup_still_numbers(ds):
    pm = pair_metrics(ds, ds.request("case_32"), "ad_102", "scope_123")
    assert pm.spend_usd == 36.0 and pm.qualifying_outcomes == 18
    assert pm.primary["value"] == 2.0 and pm.primary["status"] == "confirmed"
    assert pm.secondary["value"] == 2.0 and pm.secondary["meets_limit"] is True


def test_case_01_video_fails_uninstall_limit(ds):
    pm = pair_metrics(ds, ds.request("case_01"), "ad_13", "scope_110")
    assert pm.secondary["value"] == 12.0 and pm.secondary["meets_limit"] is False


def test_pending_secondary_has_null_value_and_limit_check(ds):
    pm = pair_metrics(ds, ds.request("case_01"), "ad_12", "scope_29")
    assert pm.secondary["status"] == "pending"
    assert pm.secondary["value"] is None and pm.secondary["meets_limit"] is None


def test_post_cutoff_snapshot_ignored(ds):
    # delivery_885 reports 19 orders on 2026-11-09, after the 2026-11-04 cutoff;
    # the latest snapshot before the cutoff is still pending.
    pm = pair_metrics(ds, ds.request("case_118"), "ad_37", "scope_376")
    assert pm.primary["status"] == "pending"
    assert pm.primary["value"] is None and pm.qualifying_outcomes is None


def test_live_ad_limit_ignores_limits_reported_after_cutoff(ds):
    limit = ds.live_ad_limit("scope_1115", "ad_55", "2026-01-15")
    assert limit["limit_id"] == "ad-limit_644" and limit["max_spend_usd"] == 108.0


def test_metric_sources_are_cited(ds):
    pm = pair_metrics(ds, ds.request("case_32"), "ad_102", "scope_123")
    assert "outcome-report_1034" in pm.source_ids
    assert "secondary-report_578" in pm.source_ids


def test_live_limit_ignores_a_limit_not_yet_in_effect(ds):
    # case_62: a $125 "Next release" limit is reported on the cutoff day but takes effect Oct 11
    limit = ds.live_ad_limit("scope_674", "ad_135", "2026-10-07")
    assert limit["limit_id"] == "ad-limit_138" and limit["max_spend_usd"] == 0.0
    # case_82: the $72 signed clearance stays live; the $125 next window starts Oct 10
    limit = ds.live_ad_limit("scope_1381", "ad_135", "2026-10-06")
    assert limit["limit_id"] == "ad-limit_490" and limit["max_spend_usd"] == 72.0


def test_upcoming_limits_are_listed_separately(ds):
    upcoming = ds.upcoming_ad_limits("scope_1381", "ad_135", "2026-10-06")
    assert [l["limit_id"] for l in upcoming] == ["ad-limit_492"]
