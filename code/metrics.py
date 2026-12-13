"""Per (ad, scope) metrics, computed only from evidence reported by the request's cutoff.

Statuses follow dataset/output_json.md:
- confirmed: every contributing report has settled by the cutoff
- pending: a contributing report is still open at the cutoff (count or numerator is null)
- unavailable: no usable value at the cutoff (no report, zero denominator, missing unit value)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from data import Dataset

PRIMARY_UNITS = {"cost_per_outcome": "USD", "net_value": "USD", "max_confirmed_outcomes": "count"}


@dataclass
class PairMetrics:
    ad_id: str
    scope_id: str
    spend_usd: float | None
    qualifying_outcomes: int | None
    primary: dict
    secondary: dict
    delivery_ids: list[str] = field(default_factory=list)
    source_ids: list[str] = field(default_factory=list)
    secondary_counts: tuple[int, int] | None = None  # pooled numerator, denominator


def meets_limit(value: float | None, operator: str, limit: float) -> bool | None:
    if value is None:
        return None
    if operator == "<=":
        return value <= limit
    if operator == ">=":
        return value >= limit
    raise ValueError(f"unknown operator {operator!r}")


def _primary(req: dict, spend: float | None, outcomes: int | None, status: str) -> dict:
    objective = req["objective"]
    value = None
    if status == "confirmed" and outcomes is not None:
        if objective == "cost_per_outcome":
            value = round(spend / outcomes, 2) if outcomes > 0 else None
        elif objective == "net_value":
            unit_value = req.get("outcome_value_usd")
            if unit_value is not None:
                net_per_outcome = unit_value - (req.get("incentive_cost_usd") or 0.0)
                value = round(outcomes * net_per_outcome - spend, 2)
        elif objective == "max_confirmed_outcomes":
            value = outcomes
        if value is None:
            status = "unavailable"
    return {"name": objective, "unit": PRIMARY_UNITS.get(objective, ""), "value": value, "status": status}


def pair_metrics(ds: Dataset, req: dict, ad_id: str, scope_id: str) -> PairMetrics:
    return metrics_for_deliveries(ds, req, ad_id, scope_id, ds.deliveries(scope_id, ad_id))


def metrics_for_deliveries(ds: Dataset, req: dict, ad_id: str, scope_id: str, deliveries: list[dict]) -> PairMetrics:
    """Pooled metrics over the given deliveries (e.g. one A/B arm), dated by the cutoff."""
    as_of = req["as_of"]
    deliveries = [d for d in deliveries if d["delivery_date"] <= as_of]
    sources = [d["delivery_id"] for d in deliveries]
    spend = round(sum(d["spend_usd"] or 0.0 for d in deliveries), 2) if deliveries else None

    # Primary: latest pre-cutoff snapshot of the request's success event, pooled over deliveries.
    counts, primary_status = [], "confirmed"
    for d in deliveries:
        report = ds.latest_outcome(d["delivery_id"], req["success_event"], as_of)
        if report is None:
            primary_status = "unavailable"
            continue
        sources.append(report["report_id"])
        if report["count"] is None:
            primary_status = "pending" if primary_status != "unavailable" else primary_status
        else:
            counts.append(report["count"])
    if not deliveries:
        primary_status = "unavailable"
    outcomes = sum(counts) if primary_status == "confirmed" else None

    # Secondary: pooled numerator / denominator over the same deliveries.
    num = den = 0
    sec_status = "confirmed" if deliveries else "unavailable"
    for d in deliveries:
        report = ds.latest_secondary(d["delivery_id"], req["secondary_metric"], as_of)
        if report is None:
            sec_status = "unavailable"
            continue
        sources.append(report["report_id"])
        if report["numerator"] is None or report["denominator"] is None:
            sec_status = "pending" if sec_status != "unavailable" else sec_status
        else:
            num += report["numerator"]
            den += report["denominator"]
    if sec_status == "confirmed" and den == 0:
        sec_status = "unavailable"
    sec_value = round(num / den * 100, 2) if sec_status == "confirmed" else None
    limit = float(req["secondary_limit_pct"])
    secondary = {
        "name": req["secondary_metric"],
        "unit": "percent",
        "value": sec_value,
        "status": sec_status,
        "operator": req["secondary_operator"],
        "limit": limit,
        "meets_limit": meets_limit(sec_value, req["secondary_operator"], limit),
    }
    return PairMetrics(
        ad_id=ad_id,
        scope_id=scope_id,
        spend_usd=spend,
        qualifying_outcomes=outcomes,
        primary=_primary(req, spend or 0.0, outcomes, primary_status),
        secondary=secondary,
        delivery_ids=[d["delivery_id"] for d in deliveries],
        source_ids=sources,
        secondary_counts=(num, den) if sec_status == "confirmed" else None,
    )


def case_pairs(ds: Dataset, req: dict) -> list[PairMetrics]:
    """Metrics for every ad delivered in each of the case's eligible scopes."""
    pairs = []
    for scope in ds.eligible_scopes(req["case_id"]):
        ad_ids = sorted({d["ad_id"] for d in ds.deliveries(scope["scope_id"])})
        pairs.extend(pair_metrics(ds, req, ad_id, scope["scope_id"]) for ad_id in ad_ids)
    return pairs


def to_decision_metric(pm: PairMetrics) -> dict:
    return {
        "ad_variant_id": pm.ad_id,
        "scope": {"scope_id": pm.scope_id},
        "spend_usd": pm.spend_usd,
        "qualifying_outcomes": pm.qualifying_outcomes,
        "primary": dict(pm.primary),
        "secondary": dict(pm.secondary),
    }
