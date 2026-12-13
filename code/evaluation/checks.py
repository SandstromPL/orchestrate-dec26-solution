"""Per-case evaluation of an agent trace: evidence, reasoning and decision.

Each check either fails the case (a broken rule or a wrong number), warns (something a reviewer
should look at) or adds a note (the steps that led to the plan). All checks are deterministic and
recompute what they can from the dataset instead of trusting the trace.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from agent import canonical_allocations, quotes_source
from allocator import Plan, baseline_plan, tie_groups
from data import Dataset
from evaluation.independent import expected_primary_value, sql_pair_metrics
from gates import check_plan
from metrics import case_pairs

_WINDOW = re.compile(r"(\d{2}:\d{2}(?:\.\d)?)\s*[–-]\s*(\d{2}:\d{2}(?:\.\d)?)")
_DATE_WORDS = re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b|\b\d{4}-\d{2}-\d{2}\b", re.I)
_NUMBER = re.compile(r"(?<![\w.])\$?(\d+(?:,\d{3})*(?:\.\d+)?)%?")
_TEST_WORDS = re.compile(r"\b(test|comparison|arm|lift|winner|split|experiment)\b", re.I)
_CREATIVE_WORDS = re.compile(r"\b(opening|timestamp|still|image|photo|copy|headline|caption|sentence|video|creative|shot|artwork)\b", re.I)
_PRICE_WORDS = re.compile(r"\$\s?\d[\d.,]*\s*(?:of media )?(?:per|for each|each)\s+arm|per-arm|production note|price the", re.I)
_RESULT_DATE = re.compile(r"\b(?:settle|result|read out|ready)\b[^.]*\bby\b", re.I)


@dataclass
class Verdict:
    case_id: str
    verdict: str
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


_DATES_CACHE: dict[int, dict[str, str]] = {}


def _record_dates(ds: Dataset) -> dict[str, str]:
    """Publication date of every dated record, keyed by ID (built once per dataset)."""
    if id(ds) in _DATES_CACHE:
        return _DATES_CACHE[id(ds)]
    dates: dict[str, str] = {}
    for rows in list(ds._outcomes.values()) + list(ds._secondaries.values()):
        for r in rows:
            dates[r["report_id"]] = r["reported_on"]
    for rows in ds._limits.values():
        for r in rows:
            dates[r["limit_id"]] = r["reported_on"]
    for rows in ds._segments.values():
        for r in rows:
            dates[r["segment_report_id"]] = r["reported_on"]
    for cid, rows in ds.ab_rows.items():
        dates[cid] = max(r["reported_on"] for r in rows)
    for d in ds.deliveries_by_id.values():
        dates[d["delivery_id"]] = d["delivery_date"]
    _DATES_CACHE[id(ds)] = dates
    return dates


def _known_undated(ds: Dataset, source_id: str) -> bool:
    return (source_id in ds.requests or source_id in ds.sample_requests or source_id in ds.scopes
            or source_id in ds.ads or source_id in ds.briefs or re.fullmatch(r"arm_\d+", source_id) is not None)


def _numbers(text: str) -> list[float]:
    text = _DATE_WORDS.sub(" ", text)
    return [float(m.replace(",", "")) for m in _NUMBER.findall(text)]


def _allowed_numbers(ds: Dataset, req: dict, plan: dict, trace: dict) -> set[float]:
    """Numbers a rationale may quote: code-produced values only, never the model's own prose."""
    costs = [{k: c.get(k) for k in ("estimated_cost_usd", "available_for_test_usd")} for c in plan.get("comparisons", [])]
    limits = [l for s in ds.case_scopes(req["case_id"]) for k, rows in ds._limits.items() if k[0] == s["scope_id"]
              for l in rows if l["reported_on"] <= req["as_of"]]
    caps = [s["max_spend_usd"] for s in ds.case_scopes(req["case_id"])]
    tool_results = [c.get("result") for c in trace.get("tool_calls", []) if c.get("name") != "submit_plan"]
    blob = json.dumps({"req": req, "allocations": plan.get("allocations"), "unallocated": plan.get("unallocated_budget_usd"),
                       "metrics": plan.get("decision_metrics"), "costs": costs, "limits": limits, "caps": caps,
                       "tools": tool_results}, default=str)
    allowed = {round(n, 2) for n in _numbers(blob)}
    # Arithmetic a reader may do in prose: ratios, sums, one-more/one-fewer what-ifs, distance to the limit.
    pairs = case_pairs(ds, req)
    totals = [v for p in pairs for v in (p.spend_usd, p.qualifying_outcomes) if v]
    allowed.update(round(a + b, 2) for i, a in enumerate(totals) for b in totals[i + 1:])
    amounts = [a["allocation_usd"] for a in plan.get("allocations") or []
               if isinstance(a, dict) and isinstance(a.get("allocation_usd"), (int, float))]
    allowed.add(round(sum(amounts), 2))  # the total booked, e.g. two $78 scopes -> $156
    allowed.update(round(a + b, 2) for i, a in enumerate(amounts) for b in amounts[i + 1:])
    limit = float(req["secondary_limit_pct"])
    for pm in pairs:
        values = [v for v in (pm.spend_usd, pm.qualifying_outcomes) if v]
        if pm.secondary_counts:
            n, d = pm.secondary_counts
            values.extend(v for v in (n, d) if v)
            for nn, dd in ((n + 1, d), (n - 1, d), (n + 1, d + 1), (n, d + 1), (n - 1, d - 1)):
                if dd > 0 and nn >= 0:
                    allowed.update({nn, dd, round(100 * nn / dd, 2)})
        if pm.secondary["value"] is not None:
            allowed.add(round(abs(pm.secondary["value"] - limit), 2))
        allowed.update(values)
        for a in values:
            for b in values:
                if b:
                    allowed.update({round(a / b, 2), round(100 * a / b, 2)})
    return allowed


def _supported(n: float, allowed: set[float]) -> bool:
    # small integers are counts and ordinals; 0.051 tolerates one-decimal rounding (28.57 -> 28.6)
    return n <= 10 or any(abs(n - a) <= 0.051 for a in allowed)


def evaluate_case(ds: Dataset, trace: dict) -> Verdict:
    case_id = trace["case_id"]
    req = ds.request(case_id)
    plan_dict = trace["final_plan"]
    plan = Plan.from_dict(plan_dict)
    v = Verdict(case_id, "PASS")
    computed = {tuple(k.split("|")): val for k, val in (trace.get("computed_primary") or {}).items()}

    # Decision: the plan respects the client's limits.
    for error in check_plan(ds, req, plan, retrieved_ids=None, computed_primary=computed):
        v.failures.append(f"gate: {error}")

    # Evidence: dated records cited must exist and be published by the cutoff.
    dates = _record_dates(ds)
    cited = [r.get("source_id") for r in plan.evidence_refs]
    for source_id in cited:
        if source_id in dates:
            if dates[source_id] > req["as_of"]:
                v.failures.append(f"evidence: {source_id} was published after the cutoff ({dates[source_id]} > {req['as_of']}).")
        elif not _known_undated(ds, source_id):
            v.failures.append(f"evidence: {source_id} is not a record in the dataset.")
    seen = set(trace.get("retrieved_ids") or []) | set(trace.get("preloaded_ids") or [])
    if trace.get("source") == "agent":
        unseen = [s for s in cited if s not in seen]
        if unseen:
            v.warnings.append(f"evidence: cited but never retrieved by a tool: {', '.join(unseen[:5])}.")
        missing_scopes = [s["scope_id"] for s in ds.eligible_scopes(case_id) if s["scope_id"] not in seen]
        if missing_scopes:
            v.warnings.append(f"evidence: eligible scopes not retrieved: {', '.join(missing_scopes)}.")

    # Reasoning: every reported metric agrees with an independent SQL recomputation of the raw tables.
    eligible_pairs = {(p.ad_id, p.scope_id) for p in case_pairs(ds, req)}
    traced_values = _traced_compute_values(ds, req, trace, v)
    listed = set()
    for row in plan.decision_metrics:
        key = (row["ad_variant_id"], row["scope"]["scope_id"])
        listed.add(key)
        if key not in eligible_pairs:
            v.failures.append(f"reasoning: {key[0]} in {key[1]} has no deliveries in an eligible scope of this case.")
            continue
        sql = sql_pair_metrics(ds.root, req, *key)
        counts = sql["secondary_counts"]
        sec_value = round(100 * counts[0] / counts[1], 2) if counts else None
        limit = float(req["secondary_limit_pct"])
        meets = None if sec_value is None else (sec_value <= limit if req["secondary_operator"] == "<=" else sec_value >= limit)
        if key in computed:
            want_value, want_status = traced_values.get(key, (None, None))
        else:
            want_value, want_status = expected_primary_value(req, sql), sql["primary_status"]
            if want_status == "confirmed" and want_value is None:
                want_status = "unavailable"
        checks = [("spend", row.get("spend_usd"), sql["spend_usd"]),
                  ("qualifying outcomes", row.get("qualifying_outcomes"), sql["qualifying_outcomes"]),
                  ("primary value", row["primary"].get("value"), want_value),
                  ("primary status", row["primary"].get("status"), want_status),
                  ("secondary value", row["secondary"].get("value"), sec_value),
                  ("secondary status", row["secondary"].get("status"), sql["secondary_status"]),
                  ("limit check", row["secondary"].get("meets_limit"), meets)]
        for label, got, want in checks:
            same = (abs(got - want) < 0.011) if isinstance(got, (int, float)) and isinstance(want, (int, float)) \
                and not isinstance(got, bool) else got == want
            if not same:
                v.failures.append(f"reasoning: {label} for {key[0]} in {key[1]} is {got}; the independent "
                                  f"recomputation gives {want}.")
    if listed != eligible_pairs:
        v.warnings.append("reasoning: decision_metrics do not cover exactly the delivered pairs in eligible scopes.")

    # Reasoning: comparisons.
    question = req["question"]
    visible_tests = {cid: rows for cid, rows in ds.ab_tests_for_case(case_id).items()
                     if max(r["reported_on"] for r in rows) <= req["as_of"]}
    analyzed = [c for c in plan.comparisons if c.get("status") == "analyzed"]
    proposed = [c for c in plan.comparisons if c.get("status") == "proposed"]
    if visible_tests and _TEST_WORDS.search(question) and not analyzed:
        v.warnings.append(f"reasoning: completed comparison(s) {', '.join(visible_tests)} exist but none is analyzed.")
    allowed = _allowed_numbers(ds, req, plan_dict, trace)
    for c in analyzed:
        if not _numbers(c.get("finding") or ""):
            v.warnings.append(f"reasoning: the finding for {c.get('comparison_id')} quotes no results.")
    for c in plan.comparisons:
        text = f"{c.get('finding') or ''} {c.get('decision_rule') or ''}"
        stray = sorted({n for n in _numbers(text) if not _supported(n, allowed)})
        if stray:
            v.warnings.append("reasoning: finding or decision rule numbers not found in the evidence: "
                              + ", ".join(f"{n:g}" for n in stray))
    limit_text = f"{req['secondary_limit_pct']:g}"
    for c in proposed:
        if limit_text not in (c.get("decision_rule") or ""):
            v.warnings.append(f"reasoning: a proposed test's decision rule does not state the {limit_text}% secondary limit.")
        if _PRICE_WORDS.search(question) and "estimated_cost_usd" not in c:
            v.warnings.append("reasoning: the request prices the test but the proposal has no cost check.")
        if _RESULT_DATE.search(question) and "fits_deadline" not in c:
            v.warnings.append("reasoning: the request gives a date for the result but the proposal has no deadline check.")

    # Reasoning: creative claims trace back to the creative.
    for r in plan.creative_recommendations:
        ad = ds.ads.get(r.get("ad_variant_id") or "")
        reference = str(r.get("reference") or "")
        window = _WINDOW.search(reference)
        if ad is not None and window:
            windows = set()
            for scope in ds.case_scopes(case_id):
                for d in ds.deliveries(scope["scope_id"], ad["ad_id"]):
                    for s in ds.segments(d["delivery_id"], req["as_of"]):
                        windows.add((s["segment_start_ms"], s["segment_end_ms"]))
            start, end = (_to_ms(t) for t in window.groups())
            # get_creative shows windows rounded to 0.1 s, so a match may be off by half a step
            if windows and not any(abs(s - start) <= 50 and abs(e - end) <= 50 for s, e in windows):
                v.warnings.append(f"creative: reference window {window.group(0)} is not a reported segment of {ad['ad_id']}.")
        element = str(r.get("element") or "").lower()
        if ad is not None and any(w in element for w in ("copy", "sentence", "headline", "line", "caption")) and reference:
            if _norm(reference.strip('"“”')) not in _norm(ad["ad_copy"]):
                v.warnings.append(f"creative: the quoted line is not in {ad['ad_id']}'s copy.")
    if _CREATIVE_WORDS.search(question) and not plan.creative_recommendations and not proposed:
        v.notes.append("creative wording in the request but no creative recommendation (may be intended).")

    # Reasoning: numbers in the rationale come from the evidence.
    unsupported = sorted({n for n in _numbers(plan.rationale) if not _supported(n, allowed)})
    if unsupported:
        v.warnings.append("reasoning: rationale numbers not found in the evidence: " + ", ".join(f"{n:g}" for n in unsupported))

    # Steps and decision path.
    tools = [c["name"] for c in trace.get("tool_calls", []) if c.get("name") != "submit_plan"]
    rejected = sum(1 for e in trace.get("gate_errors", []) if e)
    v.notes.append(f"source {trace.get('source')}; {len(trace.get('model_calls', []))} model turns; tools: "
                   f"{', '.join(tools) or 'none'}; rejected submissions: {rejected}.")
    if trace.get("source") == "fallback":
        v.warnings.append(f"decision: fallback to the baseline ({trace.get('fallback_reason')}).")
    baseline = baseline_plan(ds, req)
    ties = tie_groups(ds, req, case_pairs(ds, req))
    deviation = trace.get("baseline_deviation")
    if canonical_allocations(plan.allocations, ties) != canonical_allocations(baseline.allocations, ties):
        sources = [req["question"]] + [l["reason"] for s in ds.case_scopes(case_id) for k, rows in ds._limits.items()
                                       if k[0] == s["scope_id"] for l in rows if l["reported_on"] <= req["as_of"]]
        if trace.get("source") == "agent" and not (deviation and quotes_source(deviation, sources)):
            v.warnings.append("decision: deviates from the baseline without quoting the request instruction that "
                              f"requires it ({deviation or 'no reason recorded'}).")
        else:
            v.notes.append(f"decision: deviates from the baseline because: {deviation or 'no reason recorded'}.")
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in plan.allocations}
    looked = {c.get("name") for c in trace.get("tool_calls", [])} & {"get_creative", "inspect_media"}
    tied_funded = sorted(f"{a} ~ {', '.join(ties[(a, sc)])}" for a, sc in funded if (a, sc) in ties)
    if tied_funded and trace.get("source") == "agent" and not looked:
        v.warnings.append(f"decision: an exact tie ({'; '.join(tied_funded)}) was decided without looking at the creatives.")
    v.verdict = "FAIL" if v.failures else "WARN" if v.warnings else "PASS"
    return v


def _traced_compute_values(ds: Dataset, req: dict, trace: dict, v: Verdict) -> dict[tuple[str, str], tuple]:
    """Recompute every compute_value call in the trace; flag results or inputs the evidence does not support."""
    from agent_tools import ToolBox, net_value

    expected: dict[tuple[str, str], tuple] = {}
    box = None
    for call in trace.get("tool_calls", []):
        args, result = call.get("args") or {}, call.get("result") or {}
        if call.get("name") != "compute_value" or "error" in result:
            continue
        key = (args.get("ad_id"), args.get("scope_id"))
        sql = sql_pair_metrics(ds.root, req, *key)
        if sql["qualifying_outcomes"] is None or not sql["spend_usd"]:
            v.failures.append(f"reasoning: compute_value ran for {key[0]} in {key[1]} without confirmed outcomes.")
            continue
        _, value, status = net_value(sql["qualifying_outcomes"], sql["spend_usd"], args["contribution_per_outcome_usd"],
                                     args.get("incentive_per_outcome_usd") or 0.0, args.get("reservation_usd"))
        expected[key] = (value, status)
        box = box or ToolBox(ds, req, catalog={})
        if not any(abs(args["contribution_per_outcome_usd"] - a) < 0.005 for a in box.stated_terms(key[0])["contribution"]):
            v.failures.append(f"reasoning: compute_value for {key[0]} used a contribution the evidence does not state.")
    for key_text, primary in (trace.get("computed_primary") or {}).items():
        key = tuple(key_text.split("|"))
        if key not in expected:
            v.failures.append(f"reasoning: computed value for {key[0]} in {key[1]} has no compute_value call in the trace.")
        elif primary.get("value") is None or abs(primary["value"] - expected[key][0]) > 0.011 or primary.get("status") != expected[key][1]:
            v.failures.append(f"reasoning: compute_value result for {key[0]} in {key[1]} is {primary.get('value')}; "
                              f"recomputing the traced call gives {expected[key][0]}.")
    return expected


def _to_ms(stamp: str) -> int:
    minutes, seconds = stamp.split(":")
    return int(round((int(minutes) * 60 + float(seconds)) * 1000))


def _norm(text: str) -> str:
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').lower().split())
