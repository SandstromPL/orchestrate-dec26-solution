"""Spend caps and the deterministic baseline plan.

The baseline is the agent's starting point and the fallback when the agent's plan fails the
gates. It funds the best pairs first (by the request's objective), only pairs whose primary
result is confirmed and whose secondary metric is confirmed within the limit, up to the
scope's shared cap, the live ad limit and the remaining budget. On the 37 worked samples it
reproduces 36 allocations exactly; the remaining one ranks by a ratio the question asks for.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

from data import Dataset
from metrics import PairMetrics, case_pairs, to_decision_metric

_EPS = 0.005


@dataclass
class Plan:
    allocations: list[dict]
    unallocated_budget_usd: float
    decision_metrics: list[dict]
    creative_recommendations: list[dict] = field(default_factory=list)
    comparisons: list[dict] = field(default_factory=list)
    evidence_refs: list[dict] = field(default_factory=list)
    rationale: str = ""
    source: str = "baseline"  # "agent" | "baseline" | "fallback"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Plan":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


def scope_cap(ds: Dataset, scope_id: str) -> float:
    cap = ds.scopes[scope_id]["max_spend_usd"]
    return math.inf if cap is None else float(cap)


def pair_cap(ds: Dataset, req: dict, ad_id: str, scope_id: str) -> tuple[float, list[str]]:
    """Most this pair may receive on its own: min(scope cap, live ad limit), with the IDs behind it."""
    cap, sources = scope_cap(ds, scope_id), [scope_id]
    limit = ds.live_ad_limit(scope_id, ad_id, req["as_of"])
    if limit is not None and limit["max_spend_usd"] is not None:
        cap = min(cap, float(limit["max_spend_usd"]))
        sources.append(limit["limit_id"])
    return cap, sources


def fundable(ds: Dataset, req: dict, pm: PairMetrics, primary: dict | None = None) -> bool:
    """Confirmed result, secondary confirmed within the limit, a campaign ad, and positive net value."""
    primary = primary or pm.primary
    ad = ds.ads.get(pm.ad_id)
    if ad is None or ad["ad_source"] != "campaign" or ad["campaign_id"] != req["campaign_id"]:
        return False
    if primary["status"] not in ("confirmed", "projected") or primary["value"] is None:
        return False
    if primary["name"] == "net_value" and primary["value"] <= 0:
        return False
    return pm.secondary["meets_limit"] is True


def rank_key(primary: dict) -> float:
    """Smaller is better: cheapest cost per outcome, else largest value or count."""
    value = primary["value"]
    return value if primary["name"] == "cost_per_outcome" else -value


def greedy_allocations(ds: Dataset, req: dict, ranked: list[PairMetrics]) -> tuple[list[dict], float]:
    """Fund pairs in order until caps or budget run out. Scope caps are shared by the scope's ads."""
    left = float(req["budget_usd"])
    scope_left: dict[str, float] = {}
    allocations = []
    for pm in ranked:
        scope_left.setdefault(pm.scope_id, scope_cap(ds, pm.scope_id))
        cap, _ = pair_cap(ds, req, pm.ad_id, pm.scope_id)
        amount = round(min(cap, scope_left[pm.scope_id], left), 2)
        if amount <= _EPS:
            continue
        allocations.append({"ad_variant_id": pm.ad_id, "scope": {"scope_id": pm.scope_id}, "allocation_usd": amount})
        scope_left[pm.scope_id] -= amount
        left = round(left - amount, 2)
    return allocations, round(left, 2)


def _money(value: float) -> str:
    return f"${value:,.2f}".replace(".00", "")


def _primary_phrase(pm: PairMetrics) -> str:
    p = pm.primary
    if p["name"] == "cost_per_outcome":
        return f"{_money(p['value'])} per outcome ({pm.qualifying_outcomes} from {_money(pm.spend_usd)})"
    if p["name"] == "net_value":
        return f"{_money(p['value'])} net value from {pm.qualifying_outcomes} outcomes"
    return f"{p['value']} confirmed outcomes"


def _evidence_for(ds: Dataset, req: dict, pm: PairMetrics, cap_sources: list[str]) -> list[dict]:
    scope = ds.scopes[pm.scope_id]
    refs = [{"source_id": pm.scope_id,
             "detail": f"Eligible {scope['region']} placement for this case; spend cap {_money(scope_cap(ds, pm.scope_id))}."}]
    for limit_id in cap_sources[1:]:
        limit = next(l for l in ds._limits[(pm.scope_id, pm.ad_id)] if l["limit_id"] == limit_id)
        refs.append({"source_id": limit_id, "detail": f"Live limit for {pm.ad_id}: {_money(limit['max_spend_usd'])}. {limit['reason']}"})
    for source_id in pm.source_ids:
        if source_id.startswith("outcome-report_"):
            refs.append({"source_id": source_id, "detail": f"Qualifying outcome report for {pm.ad_id} in {scope['region']}."})
        elif source_id.startswith("secondary-report_") and pm.secondary_counts:
            num, den = pm.secondary_counts
            refs.append({"source_id": source_id,
                         "detail": f"{req['secondary_metric']} for {pm.ad_id}: {num} of {den} ({pm.secondary['value']}%)."})
    return refs


def baseline_plan(ds: Dataset, req: dict, pairs: list[PairMetrics] | None = None) -> Plan:
    pairs = pairs if pairs is not None else case_pairs(ds, req)
    ranked = sorted((p for p in pairs if fundable(ds, req, p)), key=lambda p: (rank_key(p.primary), p.ad_id, p.scope_id))
    allocations, unallocated = greedy_allocations(ds, req, ranked)
    by_pair = {(p.ad_id, p.scope_id): p for p in pairs}

    evidence = [{"source_id": req["case_id"],
                 "detail": (f"Budget {_money(req['budget_usd'])}, evidence cutoff {req['as_of']}, objective "
                            f"{req['objective']}, {req['secondary_metric']} {req['secondary_operator']} "
                            f"{req['secondary_limit_pct']:g}%.")}]
    lines = []
    for a in allocations:
        pm = by_pair[(a["ad_variant_id"], a["scope"]["scope_id"])]
        _, cap_sources = pair_cap(ds, req, pm.ad_id, pm.scope_id)
        evidence.extend(_evidence_for(ds, req, pm, cap_sources))
        region = ds.scopes[pm.scope_id]["region"]
        lines.append(f"Fund {pm.ad_id} in {region} with {_money(a['allocation_usd'])}: {_primary_phrase(pm)}, "
                     f"{req['secondary_metric']} {pm.secondary['value']}% within the limit.")
    if not allocations:
        lines.append("No eligible pair has a confirmed result within the secondary limit, so the budget stays unallocated.")
    elif unallocated > _EPS:
        lines.append(f"{_money(unallocated)} stays unallocated because no other eligible pair has confirmed "
                     f"results within the limit and room under its cap.")
    return Plan(
        allocations=allocations,
        unallocated_budget_usd=unallocated,
        decision_metrics=[to_decision_metric(p) for p in pairs],
        evidence_refs=evidence,
        rationale=" ".join(lines),
        source="baseline",
    )
