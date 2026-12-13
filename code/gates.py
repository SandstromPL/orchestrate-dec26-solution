"""Deterministic checks every plan must pass, whoever wrote it.

`check_plan` returns a list of error strings, each starting with a code (E_AD, E_SCOPE, ...).
An empty list means the plan respects the client's limits and cites only retrieved evidence.
The agent sees these messages verbatim and gets a chance to fix its plan.
"""

from __future__ import annotations

import math
from collections import defaultdict

from allocator import Plan, fundable, pair_cap, scope_cap
from data import Dataset
from metrics import case_pairs

_EPS = 0.01
_COMPARISON_LISTS = ("arms", "varied", "held_fixed")


def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _pair_key(item) -> tuple[str, str] | None:
    """(ad, scope) of an allocation or metric row, or None when it is malformed."""
    if not isinstance(item, dict):
        return None
    scope = item.get("scope")
    scope_id = scope.get("scope_id") if isinstance(scope, dict) else None
    ad_id = item.get("ad_variant_id")
    return (ad_id, scope_id) if isinstance(ad_id, str) and isinstance(scope_id, str) else None


def _test_money_errors(i: int, c: dict, unallocated: float) -> list[str]:
    """A proposed test's money fields must agree with the plan: room = budget left after the rollout."""
    errors = []
    available, estimated, fits = c.get("available_for_test_usd"), c.get("estimated_cost_usd"), c.get("fits_budget")
    for key, value in (("available_for_test_usd", available), ("estimated_cost_usd", estimated)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
            errors.append(f"E_COMPARISON: comparison {i} {key} must be a number.")
            return errors
    if available is not None and isinstance(unallocated, (int, float)) and not abs(available - unallocated) <= _EPS:
        errors.append(f"E_COMPARISON: comparison {i} available_for_test_usd is {available:g} but the money left after "
                      f"the rollout is {unallocated:g}.")
    if fits is not None and estimated is not None:
        room = available if available is not None else unallocated
        if isinstance(room, (int, float)) and bool(fits) != (estimated <= room + _EPS):
            errors.append(f"E_COMPARISON: comparison {i} fits_budget must be {str(estimated <= room + _EPS).lower()} "
                          f"(cost {estimated:g} vs room {room:g}).")
    return errors


def check_plan(
    ds: Dataset,
    req: dict,
    plan: Plan,
    retrieved_ids: set[str] | None,
    computed_primary: dict[tuple[str, str], dict] | None = None,
) -> list[str]:
    """Validate `plan` for `req`.

    retrieved_ids: IDs the agent actually saw through its tools; None skips the citation check.
    computed_primary: primary metrics the agent computed through tools (e.g. projected net value
    from signed contribution terms), keyed by (ad_id, scope_id); they replace the historical value.
    """
    errors: list[str] = []
    case_id, budget = req["case_id"], float(req["budget_usd"])
    eligible = {s["scope_id"] for s in ds.eligible_scopes(case_id)}
    pairs = {(p.ad_id, p.scope_id): p for p in case_pairs(ds, req)}
    computed_primary = computed_primary or {}

    # Allocations: who, where, how much.
    seen, per_scope, total = set(), defaultdict(float), 0.0
    for i, a in enumerate(plan.allocations):
        try:
            ad_id, scope_id, amount = a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"E_SHAPE: allocation {i} must be {{ad_variant_id, scope: {{scope_id}}, allocation_usd}}.")
            continue
        if not isinstance(ad_id, str) or not isinstance(scope_id, str):
            errors.append(f"E_SHAPE: allocation {i} needs string ad_variant_id and scope_id.")
            continue
        if not math.isfinite(amount) or not amount > 0:
            errors.append(f"E_SHAPE: allocation {i} for {ad_id} must be a finite positive amount; drop it instead.")
            continue
        if (ad_id, scope_id) in seen:
            errors.append(f"E_DUPLICATE: {ad_id} in {scope_id} is listed twice; merge the amounts.")
        seen.add((ad_id, scope_id))
        ad = ds.ads.get(ad_id)
        if ad is None or ad["ad_source"] != "campaign" or ad["campaign_id"] != req["campaign_id"]:
            errors.append(f"E_AD: {ad_id} is not one of this client's campaign ads (peer and unknown ads cannot be funded).")
            continue
        if scope_id not in eligible:
            errors.append(f"E_SCOPE: {scope_id} is not an eligible scope of {case_id}.")
            continue
        pm = pairs.get((ad_id, scope_id))
        if pm is None:
            errors.append(f"E_EVIDENCE: {ad_id} has no delivery evidence in {scope_id}, so nothing supports funding it.")
            continue
        primary = computed_primary.get((ad_id, scope_id), pm.primary)
        if pm.secondary["meets_limit"] is not True:
            state = "fails" if pm.secondary["meets_limit"] is False else f"is {pm.secondary['status']} for"
            errors.append(f"E_SECONDARY: {ad_id} in {scope_id} {state} the {req['secondary_metric']} limit; it cannot be funded.")
        elif not fundable(ds, req, pm, primary):
            errors.append(f"E_PRIMARY: {ad_id} in {scope_id} has no confirmed, positive {primary['name']} to justify funding "
                          f"(status {primary['status']}, value {primary['value']}).")
        cap, _ = pair_cap(ds, req, ad_id, scope_id)
        if not amount <= cap + _EPS:
            errors.append(f"E_CAP: {ad_id} in {scope_id} gets ${amount:g} but its cap is ${cap:g} (scope cap and live ad limit).")
        per_scope[scope_id] += amount
        total += amount
    for scope_id, spent in per_scope.items():
        if not spent <= scope_cap(ds, scope_id) + _EPS:
            errors.append(f"E_CAP: {scope_id} receives ${spent:g} in total but its scope cap is ${scope_cap(ds, scope_id):g}.")

    # Budget reconciliation (a proposed test's cost is not part of it).
    unallocated = plan.unallocated_budget_usd
    if isinstance(unallocated, bool) or not isinstance(unallocated, (int, float)) or not math.isfinite(unallocated) \
            or not unallocated >= -_EPS:
        errors.append("E_BUDGET: unallocated_budget_usd must be a finite, non-negative number.")
    elif not abs(total + unallocated - budget) <= _EPS:
        errors.append(f"E_BUDGET: allocations ${total:g} + unallocated ${unallocated:g} must equal the budget ${budget:g}.")

    # Citations: only records the agent actually retrieved.
    for ref in plan.evidence_refs:
        if not isinstance(ref, dict) or not isinstance(ref.get("source_id"), str) or not isinstance(ref.get("detail"), str):
            errors.append("E_SHAPE: every evidence ref needs a string source_id and detail.")
            continue
        if retrieved_ids is not None and ref["source_id"] not in retrieved_ids:
            errors.append(f"E_CITE: {ref['source_id']} was cited but never retrieved by a tool in this case.")

    # Comparisons.
    case_tests = ds.ab_tests_for_case(case_id)
    for i, c in enumerate(plan.comparisons):
        if not isinstance(c, dict) or c.get("status") not in ("analyzed", "proposed"):
            errors.append(f"E_COMPARISON: comparison {i} status must be 'analyzed' or 'proposed'.")
            continue
        for key in _COMPARISON_LISTS:
            if not _is_str_list(c.get(key)) or not c.get(key):
                errors.append(f"E_COMPARISON: comparison {i} field '{key}' must be a non-empty list of strings "
                              f"(got {type(c.get(key)).__name__}).")
        if c["status"] == "analyzed":
            comparison_id = c.get("comparison_id")
            if not isinstance(comparison_id, str):
                errors.append(f"E_COMPARISON: comparison {i} needs a string comparison_id for an analyzed test.")
                continue
            arms = {r["arm_id"] for r in case_tests.get(comparison_id, [])}
            if not arms:
                errors.append(f"E_COMPARISON: {comparison_id} is not a completed comparison for {case_id}.")
            elif _is_str_list(c.get("arms")) and not set(c["arms"]) <= arms:
                errors.append(f"E_COMPARISON: arms of {comparison_id} must be from {sorted(arms)}.")
            if not isinstance(c.get("finding"), str) or not c["finding"].strip():
                errors.append("E_COMPARISON: an analyzed comparison needs a finding.")
        else:
            if c.get("comparison_id") is not None:
                errors.append("E_COMPARISON: a proposed comparison must have comparison_id null.")
            if not isinstance(c.get("decision_rule"), str) or not c["decision_rule"].strip():
                errors.append("E_COMPARISON: a proposed comparison needs a decision_rule.")
            errors.extend(_test_money_errors(i, c, plan.unallocated_budget_usd))

    # Creative recommendations.
    for r in plan.creative_recommendations:
        if not isinstance(r, dict) or not all(isinstance(r.get(k), str) and r[k].strip() for k in ("element", "proposed_change")):
            errors.append("E_CREATIVE: each creative recommendation needs element and proposed_change text.")
            continue
        ad_id = r.get("ad_variant_id")
        if ad_id is not None and not isinstance(ad_id, str):
            errors.append("E_CREATIVE: ad_variant_id must be a string or null.")
        elif ad_id is not None and (ad_id not in ds.ads or ds.ads[ad_id]["campaign_id"] != req["campaign_id"]
                                    or ds.ads[ad_id]["ad_source"] != "campaign"):
            errors.append(f"E_CREATIVE: {ad_id} is not one of this client's campaign ads (use null for a brand-new creative).")

    funded = {k for k in map(_pair_key, plan.allocations) if k}
    listed = {k for k in map(_pair_key, plan.decision_metrics) if k}
    if not funded <= listed:
        errors.append("E_METRICS: every funded pair must appear in decision_metrics.")
    if not isinstance(plan.rationale, str) or not plan.rationale.strip():
        errors.append("E_RATIONALE: the rationale is empty.")
    return errors
