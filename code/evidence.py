"""Standard evidence references, written by code with exact numbers.

Every plan cites the request, the outcome and secondary reports of every pair it compared
(losers included), and for each funded pair its scope, deliveries and live limit. The agent adds
the records only it can judge relevant (comparisons, video segments, ads, limit terms); its wording
wins when both cite the same record.
"""

from __future__ import annotations

from datetime import date

from data import Dataset
from metrics import PairMetrics


def money(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"${value:,.2f}".replace(".00", "")


def short_date(iso: str | None) -> str:
    return date.fromisoformat(iso).strftime("%b %-d") if iso else "an unknown date"


def _request_ref(req: dict) -> dict:
    return {"source_id": req["case_id"],
            "detail": (f"{money(req['budget_usd'])} budget with evidence cut off on {short_date(req['as_of'])}; objective "
                       f"{req['objective']}; {req['secondary_metric']} must be {req['secondary_operator']} "
                       f"{req['secondary_limit_pct']:g}%.")}


def standard_evidence(ds: Dataset, req: dict, pairs: list[PairMetrics], allocations: list[dict]) -> list[dict]:
    as_of, event, metric = req["as_of"], req["success_event"], req["secondary_metric"]
    funded = {(a.get("ad_variant_id"), (a.get("scope") or {}).get("scope_id")) for a in allocations}
    refs: dict[str, dict] = {req["case_id"]: _request_ref(req)}

    def add(source_id: str, detail: str) -> None:
        refs.setdefault(source_id, {"source_id": source_id, "detail": detail})

    ordered = sorted(pairs, key=lambda p: (p.ad_id, p.scope_id) not in funded)
    for pm in ordered:
        scope = ds.scopes[pm.scope_id]
        region = scope["region"]
        if (pm.ad_id, pm.scope_id) in funded:
            cap = scope["max_spend_usd"]
            add(pm.scope_id, f"Eligible {region} placement ({scope['platform']}, {scope['channel']}); scope cap "
                             f"{money(cap) if cap is not None else 'none'}.")
            limit = ds.live_ad_limit(pm.scope_id, pm.ad_id, as_of)
            if limit is not None:
                add(limit["limit_id"], f"Live limit for {pm.ad_id} in {region}: {money(limit['max_spend_usd'])}. "
                                       f"{limit['reason']}")
            for delivery_id in pm.delivery_ids:
                d = ds.deliveries_by_id[delivery_id]
                add(delivery_id, f"{pm.ad_id} delivery in {region} on {short_date(d['delivery_date'])}: "
                                 f"{money(d['spend_usd'])} spend, {d['impressions']} impressions.")
        for delivery_id in pm.delivery_ids:
            report = ds.latest_outcome(delivery_id, event, as_of)
            if report is not None:
                if report["count"] is None:
                    add(report["report_id"], f"{pm.ad_id} in {region}: {event} still pending at the cutoff; "
                                             f"settles {short_date(report.get('settles_on'))}.")
                else:
                    add(report["report_id"], f"{pm.ad_id} in {region}: {report['count']} {event} from "
                                             f"{money(pm.spend_usd)} spend (reported {short_date(report['reported_on'])}).")
            sec = ds.latest_secondary(delivery_id, metric, as_of)
            if sec is not None:
                if sec["numerator"] is None:
                    add(sec["report_id"], f"{pm.ad_id} in {region}: {metric} still pending at the cutoff; "
                                          f"settles {short_date(sec.get('settles_on'))}.")
                else:
                    rate = round(100 * sec["numerator"] / sec["denominator"], 2) if sec["denominator"] else None
                    verdict = {True: "within", False: "outside", None: "not checkable against"}[pm.secondary["meets_limit"]]
                    add(sec["report_id"], f"{pm.ad_id} in {region}: {metric} {sec['numerator']} of {sec['denominator']} "
                                          f"({rate:g}%), {verdict} the {req['secondary_limit_pct']:g}% limit."
                        if rate is not None else f"{pm.ad_id} in {region}: {metric} has no reviewed denominator.")
    return list(refs.values())


def merge_evidence(agent_refs: list[dict], standard_refs: list[dict]) -> list[dict]:
    """Agent references first (its wording wins), then standard ones for records it did not cite."""
    seen, merged = set(), []
    for ref in list(agent_refs) + list(standard_refs):
        source_id = ref.get("source_id") if isinstance(ref, dict) else None
        if source_id and source_id not in seen:
            seen.add(source_id)
            merged.append(ref)
    return merged
