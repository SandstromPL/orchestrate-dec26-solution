"""Creative evidence as text: ad copy, the vision catalog, and video segment numbers matched by time."""

from __future__ import annotations

from data import Dataset

_IMAGE_FIELDS = ("summary", "on_screen_text", "products", "people", "setting", "brand_elements",
                 "call_to_action", "offer_or_price", "composition", "notable_details")


def mmss(seconds: float) -> str:
    """3.0 -> '00:03', 7.8 -> '00:07.8' (the timestamp style used in worked plans)."""
    whole = int(seconds)
    text = f"{whole // 60:02d}:{whole % 60:02d}"
    fraction = round(seconds - whole, 1)
    return text + (f"{fraction:.1f}"[1:] if fraction else "")


def describe_media(catalog: dict, path: str) -> dict:
    entry = catalog.get("files", {}).get(path)
    if not entry or entry.get("status") != "ok":
        return {"path": path, "kind": "unknown", "note": "not in the media catalog"}
    desc = entry["description"]
    if entry["kind"] == "image":
        return {"path": path, "kind": "image", **{k: desc.get(k) for k in _IMAGE_FIELDS}}
    return {
        "path": path,
        "kind": "video",
        "duration_s": entry.get("duration_s"),
        "summary": desc.get("summary"),
        "captions_or_sound_labels": desc.get("captions_or_sound_labels"),
        "notable_details": desc.get("notable_details"),
        "timeline": [{"t": f.get("t"), "at": mmss(f.get("t") or 0), "shows": f.get("shows"),
                      "on_screen_text": f.get("on_screen_text", []),
                      "product_visible": f.get("product_visible"), "phone_or_app_visible": f.get("phone_or_app_visible"),
                      "call_to_action_visible": f.get("call_to_action_visible")}
                     for f in desc.get("frames", [])],
    }


def _frames_at(media: list[dict], start_s: float, end_s: float) -> list[str]:
    """Timeline labels inside a segment window. The frames themselves are listed once, in the media
    timeline, instead of again for every segment of every delivery."""
    return [f["at"] for m in media for f in m.get("timeline", [])
            if f["t"] is not None and start_s <= f["t"] <= end_s]


def get_creative(ds: Dataset, catalog: dict, req: dict, ad_id: str) -> dict:
    """Everything a viewer saw for one ad, plus how each video segment performed by the cutoff."""
    ad = ds.ads[ad_id]
    media = [describe_media(catalog, p) for p in ad["media_paths"]]
    case_scopes = {s["scope_id"]: s for s in ds.case_scopes(req["case_id"])}
    deliveries = []
    for scope_id, scope in case_scopes.items():
        for d in ds.deliveries(scope_id, ad_id):
            if d["delivery_date"] > req["as_of"]:
                continue
            segments = []
            for s in ds.segments(d["delivery_id"], req["as_of"]):
                start, end = s["segment_start_ms"] / 1000, s["segment_end_ms"] / 1000
                starts, ends = s["playbacks_at_start"], s["playbacks_at_end"]
                segments.append({
                    "segment_report_id": s["segment_report_id"],
                    "start_s": start, "end_s": end, "window": f"{mmss(start)}–{mmss(end)}",
                    "playbacks_at_start": starts, "playbacks_at_end": ends,
                    "retained_pct": round(100 * ends / starts, 2) if starts else None,
                    "cta_clicks": s["cta_clicks"],
                    "cta_clicks_per_100_playbacks": round(100 * s["cta_clicks"] / starts, 2) if starts else None,
                    "reported_on": s["reported_on"],
                    "frames_at": _frames_at(media, start, end),
                })
            deliveries.append({"delivery_id": d["delivery_id"], "scope_id": scope_id, "region": scope["region"],
                               "eligible": bool(scope["eligible"]), "delivery_date": d["delivery_date"],
                               "spend_usd": d["spend_usd"], "video_starts": d.get("video_starts"),
                               "segments": segments})
    return {"ad_id": ad_id, "brand": ad["brand"], "ad_source": ad["ad_source"], "campaign_id": ad["campaign_id"],
            "ad_copy": ad["ad_copy"], "cta": ad["cta"], "media": media, "deliveries": deliveries}
