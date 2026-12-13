"""Token and cost accounting from the per-call usage log written by llm.py.

Prices: DeepSeek API "Models & Pricing" page, checked 2026-12-13, per 1M tokens for deepseek-flash.
Peak hours are 01:00-04:00 and 06:00-10:00 UTC, Monday to Friday; all other hours are off-peak.
Calls served from the local response cache cost nothing and are counted separately.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PRICES = {
    "deepseek-flash": {
        "off_peak": {"hit": 0.003, "miss": 0.15, "out": 0.60},
        "peak": {"hit": 0.006, "miss": 0.30, "out": 1.20},
    },
}
PRICING_SOURCE = "https://api-docs.deepseek.com/quick_start/pricing (checked 2026-12-13)"


def is_peak(ts: str) -> bool:
    moment = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    return moment.weekday() < 5 and (1 <= moment.hour < 4 or 6 <= moment.hour < 10)


def call_cost(usage: dict, ts: str, model: str = "deepseek-flash") -> float:
    rates = PRICES[model]["peak" if is_peak(ts) else "off_peak"]
    hit = usage.get("prompt_cache_hit_tokens") or 0
    miss = usage.get("prompt_cache_miss_tokens")
    if miss is None:
        miss = (usage.get("prompt_tokens") or 0) - hit
    out = usage.get("completion_tokens") or 0
    return (hit * rates["hit"] + miss * rates["miss"] + out * rates["out"]) / 1_000_000


def usage_summary(log_path: Path, requests: int) -> dict:
    models: dict[str, dict] = defaultdict(lambda: {"live_calls": 0, "cached_calls": 0, "failed_calls": 0,
                                                   "input_tokens": 0, "cache_hit_tokens": 0, "cache_miss_tokens": 0,
                                                   "output_tokens": 0, "reasoning_tokens": 0, "cost_usd": 0.0,
                                                   "by_purpose": defaultdict(int)})
    path = Path(log_path)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []
    for row in rows:
        m = models[row.get("model", "unknown")]
        if "error" in row:
            m["failed_calls"] += 1
            continue
        if row.get("cached"):
            m["cached_calls"] += 1
            continue
        m["live_calls"] += 1
        m["by_purpose"][row.get("purpose", "?")] += 1
        m["input_tokens"] += row.get("prompt_tokens") or 0
        m["cache_hit_tokens"] += row.get("prompt_cache_hit_tokens") or 0
        m["cache_miss_tokens"] += row.get("prompt_cache_miss_tokens") or 0
        m["output_tokens"] += row.get("completion_tokens") or 0
        m["reasoning_tokens"] += row.get("reasoning_tokens") or 0  # thinking, already part of the output
        if row.get("model") in PRICES:
            m["cost_usd"] += call_cost(row, row["ts"], row["model"])
    total_in = sum(m["input_tokens"] for m in models.values())
    total_out = sum(m["output_tokens"] for m in models.values())
    total_cost = sum(m["cost_usd"] for m in models.values())
    return {
        "requests": requests,
        "models": {k: {**v, "by_purpose": dict(v["by_purpose"])} for k, v in models.items()},
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "total_reasoning_tokens": sum(m["reasoning_tokens"] for m in models.values()),
        "total_tokens": total_in + total_out,
        "avg_tokens_per_request": round((total_in + total_out) / requests) if requests else 0,
        "total_cost_usd": round(total_cost, 4),
        "cost_per_request_usd": round(total_cost / requests, 5) if requests else 0.0,
    }


def media_index_usage(catalog: dict) -> dict:
    """One-time cost of building the vision catalog, from the usage stored with each entry."""
    totals = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    for entry in catalog.get("files", {}).values():
        usage = entry.get("usage")
        if not usage:
            continue
        totals["calls"] += 1
        totals["input_tokens"] += usage.get("prompt_tokens") or 0
        totals["output_tokens"] += usage.get("completion_tokens") or 0
        ts = entry.get("indexed_at") or "2026-12-13T10:00:00+0530"
        totals["cost_usd"] += call_cost(usage, ts, entry.get("model", "deepseek-flash"))
    totals["cost_usd"] = round(totals["cost_usd"], 4)
    return totals
