"""Evaluator: per-case verdicts, media accuracy and the usage report."""

import json

import pytest

import config
from data import Dataset
from evaluation.checks import evaluate_case
from evaluation.media_accuracy import media_accuracy
from evaluation.usage import call_cost, usage_summary
from main import _baseline_record


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


def _trace(ds, case_id):
    record = _baseline_record(ds, ds.request(case_id))
    trace = record["trace"]
    trace["final_plan"] = record["plan"].to_dict()
    return trace


def test_clean_baseline_case_passes(ds):
    verdict = evaluate_case(ds, _trace(ds, "case_32"))
    assert verdict.verdict in ("PASS", "WARN") and not verdict.failures


def test_citing_a_record_published_after_the_cutoff_fails(ds):
    trace = _trace(ds, "case_118")
    trace["final_plan"]["evidence_refs"].append({"source_id": "outcome-report_1794", "detail": "19 orders"})
    verdict = evaluate_case(ds, trace)
    assert verdict.verdict == "FAIL" and any("after the cutoff" in f for f in verdict.failures)


def test_tampered_metric_fails_recomputation(ds):
    trace = _trace(ds, "case_32")
    trace["final_plan"]["decision_metrics"][0]["primary"]["value"] = 0.5
    verdict = evaluate_case(ds, trace)
    assert verdict.verdict == "FAIL" and any("recomputation" in f for f in verdict.failures)


def test_unsupported_number_in_rationale_is_flagged(ds):
    trace = _trace(ds, "case_32")
    trace["final_plan"]["rationale"] += " It also returned 77.7% more pickups."
    verdict = evaluate_case(ds, trace)
    assert any("77.7" in w for w in verdict.warnings)


def test_fallback_is_reported(ds):
    trace = _trace(ds, "case_01")
    trace.update({"source": "fallback", "fallback_reason": "plan failed the checks 3 times"})
    verdict = evaluate_case(ds, trace)
    assert any("fallback" in w for w in verdict.warnings)


def test_media_catalog_accuracy_against_gold():
    result = media_accuracy()
    assert result["checks"] == 17 and result["passed"] >= 15
    assert any("20/12/2026" in miss for miss in result["misses"])


def test_call_cost_uses_peak_hours():
    usage = {"prompt_cache_hit_tokens": 1_000_000, "prompt_cache_miss_tokens": 1_000_000, "completion_tokens": 1_000_000}
    off_peak = call_cost(usage, "2026-12-13T10:00:00+0530")  # Sunday: off-peak all day
    peak = call_cost(usage, "2026-12-14T07:00:00+0530")      # Monday 01:30 UTC: peak
    assert off_peak == pytest.approx(0.003 + 0.15 + 0.60)
    assert peak == pytest.approx(0.006 + 0.30 + 1.20)


def test_usage_summary_counts_live_and_cached_calls(tmp_path):
    log = tmp_path / "usage.jsonl"
    rows = [
        {"ts": "2026-12-13T10:00:00+0530", "purpose": "agent", "model": "deepseek-flash", "cached": False,
         "prompt_tokens": 1000, "completion_tokens": 200, "prompt_cache_hit_tokens": 600, "prompt_cache_miss_tokens": 400},
        {"ts": "2026-12-13T10:00:01+0530", "purpose": "agent", "model": "deepseek-flash", "cached": True,
         "prompt_tokens": 1000, "completion_tokens": 200, "prompt_cache_hit_tokens": 600, "prompt_cache_miss_tokens": 400},
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    summary = usage_summary(log, requests=2)
    model = summary["models"]["deepseek-flash"]
    assert model["live_calls"] == 1 and model["cached_calls"] == 1
    assert model["input_tokens"] == 1000 and model["output_tokens"] == 200
    assert summary["avg_tokens_per_request"] == 600


def test_derived_what_if_numbers_are_supported(ds):
    trace = _trace(ds, "case_32")
    # ad_102: 2 cancellations of 100 reviewed (2%); one more would be 3 of 100 (3%), 6 points under the 8% limit
    trace["final_plan"]["rationale"] = "One more cancellation would be 3 of 100, or 3%, still 6 points under the 8% limit; 18 plus 12 is 30."
    assert not any("rationale numbers" in w for w in evaluate_case(ds, trace).warnings)


def test_reports_have_one_verdict_per_case_and_usage_totals(ds, tmp_path):
    from evaluation.main import build_reports
    traces = tmp_path / "traces"
    traces.mkdir()
    for case_id in ("case_01", "case_32"):
        (traces / f"{case_id}.json").write_text(json.dumps(_trace(ds, case_id)))
    (traces / "usage_log.jsonl").write_text(json.dumps({
        "ts": "2026-12-13T10:00:00+0530", "purpose": "agent", "model": "deepseek-flash", "cached": False,
        "prompt_tokens": 1000, "completion_tokens": 100, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 1000}))
    out = tmp_path / "evaluation"
    summary = build_reports(ds, traces, out)
    report = (out / "evaluation.md").read_text()
    assert report.count("\n### case_") == 2 and summary["verdicts"]["FAIL"] == 0
    usage = (out / "usage_report.md").read_text()
    assert "deepseek-flash" in usage and "1,100" in usage and "per request" in usage


def test_independent_sql_recomputation_matches_known_values(ds):
    from evaluation.independent import sql_pair_metrics
    got = sql_pair_metrics(config.DATASET_DIR, ds.request("case_32"), "ad_102", "scope_123")
    assert (got["spend_usd"], got["qualifying_outcomes"], got["secondary_counts"]) == (36.0, 18, (2, 100))
    pending = sql_pair_metrics(config.DATASET_DIR, ds.request("case_118"), "ad_37", "scope_376")
    assert pending["primary_status"] == "pending" and pending["qualifying_outcomes"] is None


def test_independent_check_catches_a_metric_the_shared_code_would_also_produce(ds, monkeypatch):
    trace = _trace(ds, "case_32")
    trace["final_plan"]["decision_metrics"][0]["spend_usd"] += 1
    verdict = evaluate_case(ds, trace)
    assert any("independent" in f for f in verdict.failures)


def test_deviation_without_a_quote_is_flagged(ds):
    trace = _trace(ds, "case_01")
    trace["final_plan"]["allocations"] = [{"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_110"}, "allocation_usd": 55}]
    trace["final_plan"]["unallocated_budget_usd"] = 125
    trace.update({"source": "agent", "baseline_deviation": "I prefer Boston."})
    assert any("deviat" in w for w in evaluate_case(ds, trace).warnings)


def test_computed_value_is_recomputed_from_the_traced_call(ds):
    trace = _trace(ds, "case_59")
    args = {"ad_id": "ad_101", "scope_id": "scope_340", "contribution_per_outcome_usd": 9.2,
            "incentive_per_outcome_usd": 0.55, "reservation_usd": 135}
    trace["tool_calls"] = [{"name": "compute_value", "args": args, "result": {"net_value_usd": 46.65}}]
    trace["computed_primary"] = {"ad_101|scope_340": {"name": "net_value", "unit": "USD", "value": 99.0, "status": "projected"}}
    assert any("compute_value" in f for f in evaluate_case(ds, trace).failures)
    trace["computed_primary"]["ad_101|scope_340"]["value"] = 46.65
    assert not any("compute_value" in f for f in evaluate_case(ds, trace).failures)


def test_finding_numbers_are_checked(ds):
    trace = _trace(ds, "case_01")
    trace["final_plan"]["comparisons"] = [{"status": "analyzed", "comparison_id": "ab-test_01", "arms": ["arm_01", "arm_02"],
                                           "varied": ["video"], "held_fixed": ["copy"], "finding": "Video cost $6 with 77.7% uninstalls."}]
    assert any("finding" in w and "77.7" in w for w in evaluate_case(ds, trace).warnings)


def test_tie_decided_without_looking_at_the_creatives_warns(ds):
    trace = _trace(ds, "case_132")
    trace.update({"source": "agent", "tool_calls": [{"name": "get_limits", "args": {}, "result": {}}]})
    assert any("tie" in w for w in evaluate_case(ds, trace).warnings)


def test_output_csv_is_cross_checked_against_traces(ds, tmp_path):
    from evaluation.main import build_reports
    from writer import plan_to_row, write_csv
    from allocator import Plan
    traces = tmp_path / "traces"
    traces.mkdir()
    rows = []
    for case_id in ("case_01", "case_32"):
        trace = _trace(ds, case_id)
        (traces / f"{case_id}.json").write_text(json.dumps(trace))
        rows.append(plan_to_row(case_id, Plan.from_dict(trace["final_plan"])))
    rows[1]["unallocated_budget_usd"] = "999"
    write_csv(tmp_path / "output.csv", rows)
    summary = build_reports(ds, traces, tmp_path / "evaluation", output_csv=tmp_path / "output.csv")
    assert summary["csv_mismatches"] == ["case_32"]
    assert "does not match" in (tmp_path / "evaluation" / "evaluation.md").read_text()


def test_usage_summary_reports_thinking_tokens(tmp_path):
    log = tmp_path / "usage.jsonl"
    rows = [{"ts": "2026-12-13T10:00:00+0530", "purpose": "agent", "model": "deepseek-flash", "cached": False,
             "prompt_tokens": 1000, "completion_tokens": 200, "reasoning_tokens": 150,
             "prompt_cache_hit_tokens": 600, "prompt_cache_miss_tokens": 400},
            {"ts": "2026-12-13T10:00:01+0530", "purpose": "agent", "model": "deepseek-flash", "cached": False,
             "prompt_tokens": 1000, "completion_tokens": 100, "reasoning_tokens": None,
             "prompt_cache_hit_tokens": 600, "prompt_cache_miss_tokens": 400}]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    summary = usage_summary(log, requests=2)
    assert summary["models"]["deepseek-flash"]["reasoning_tokens"] == 150
    assert summary["total_reasoning_tokens"] == 150


def test_total_of_the_allocations_in_the_rationale_is_supported(ds):
    trace = _trace(ds, "case_22")
    amounts = [a["allocation_usd"] for a in trace["final_plan"]["allocations"]]
    assert len(amounts) >= 2  # the baseline books two $78 scopes
    trace["final_plan"]["rationale"] = f"Both caps together take ${sum(amounts):g} of the budget."
    assert not any("rationale numbers" in w for w in evaluate_case(ds, trace).warnings)


def _creative_warnings(ds, case_id, ad_id, reference):
    trace = _trace(ds, case_id)
    trace["final_plan"]["creative_recommendations"] = [{
        "ad_variant_id": ad_id, "element": "video opening", "proposed_change": "Open on that moment.",
        "reference": reference, "reason": "It drew the most CTA clicks.", "source_id": ad_id}]
    return [w for w in evaluate_case(ds, trace).warnings if "reference window" in w]


def test_reference_window_rounded_for_display_matches_its_segment(ds):
    # video-segment_562 of ad_201 is shown to the agent as 00:33–00:34.6, rounded to 0.1 s
    assert _creative_warnings(ds, "case_192", "ad_201", "00:33–00:34.6") == []


def test_reference_window_outside_the_served_segments_still_warns(ds):
    # ad_199 ran only 00:00–00:05.2 in this case; 00:09.0–00:11.5 is not a reported segment
    assert _creative_warnings(ds, "case_126", "ad_199", "00:09.0–00:11.5")
