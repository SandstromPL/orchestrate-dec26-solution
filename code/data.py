"""Read-only access to the dataset: every table loaded once and looked up by key.

All evidence lookups take `as_of` and ignore anything reported after it. Nothing here
writes to `dataset/`.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

csv.field_size_limit(10**8)

_NUMERIC_REQUEST_FIELDS = ("budget_usd", "outcome_value_usd", "incentive_cost_usd", "secondary_limit_pct")


def _read_table(db_path: Path, table: str) -> list[dict[str, Any]]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute(f"select * from {table}")]
    finally:
        con.close()


def _read_requests(path: Path) -> dict[str, dict[str, Any]]:
    out = {}
    with path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for key in _NUMERIC_REQUEST_FIELDS:
                row[key] = float(row[key]) if row.get(key, "").strip() else None
            out[row["case_id"]] = row
    return out


def _group(rows: list[dict], *keys: str) -> dict[Any, list[dict]]:
    grouped: dict[Any, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row[keys[0]] if len(keys) == 1 else tuple(row[k] for k in keys)].append(row)
    return dict(grouped)


def _latest(rows: list[dict], as_of: str) -> dict | None:
    """The most recent row reported on or before `as_of` (ties broken by ID)."""
    visible = [r for r in rows if r["reported_on"] <= as_of]
    return max(visible, key=lambda r: (r["reported_on"], _id_number(r))) if visible else None


def _id_number(row: dict) -> int:
    for key in ("report_id", "limit_id", "segment_report_id"):
        if key in row:
            match = re.search(r"(\d+)$", row[key])
            return int(match.group(1)) if match else 0
    return 0


@dataclass
class Dataset:
    requests: dict[str, dict]
    sample_requests: dict[str, dict]
    ads: dict[str, dict]
    scopes: dict[str, dict]
    deliveries_by_id: dict[str, dict]
    _scopes_by_case: dict[str, list[dict]] = field(repr=False)
    _deliveries_by_scope: dict[str, list[dict]] = field(repr=False)
    _outcomes: dict[tuple[str, str], list[dict]] = field(repr=False)
    _secondaries: dict[tuple[str, str], list[dict]] = field(repr=False)
    _limits: dict[tuple[str, str], list[dict]] = field(repr=False)
    ab_rows: dict[str, list[dict]] = field(repr=False)
    _ab_by_delivery: dict[str, list[dict]] = field(repr=False)
    _segments: dict[str, list[dict]] = field(repr=False)
    briefs: dict[str, str] = field(repr=False)
    root: Path = field(default=Path("."))

    @classmethod
    def load(cls, dataset_dir: Path) -> "Dataset":
        d = Path(dataset_dir)
        ads = {a["ad_id"]: a for a in _read_table(d / "ads.sqlite", "ads")}
        for ad in ads.values():
            ad["media_paths"] = [p.strip() for p in (ad.get("media_path") or "").splitlines() if p.strip()]
        scopes = _read_table(d / "case_scopes.sqlite", "case_scopes")
        deliveries = _read_table(d / "delivery_report.sqlite", "delivery_report")
        outcomes = _read_table(d / "outcome_reports.sqlite", "outcome_reports")
        secondaries = _read_table(d / "secondary_reports.sqlite", "secondary_reports")
        limits = _read_table(d / "ad_limits.sqlite", "ad_limits")
        ab = _read_table(d / "ab_tests.sqlite", "ab_tests")
        segments = _read_table(d / "video_segment_metrics.sqlite", "video_segment_metrics")
        briefs = {}
        for path in sorted((d / "campaign_briefs").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            match = re.search(r"Campaign ID\*\*\s*`([^`]+)`", text)
            if match:
                briefs[match.group(1)] = text
        return cls(
            requests=_read_requests(d / "marketing_requests.csv"),
            sample_requests=_read_requests(d / "sample_marketing_requests.csv"),
            ads=ads,
            scopes={s["scope_id"]: s for s in scopes},
            deliveries_by_id={x["delivery_id"]: x for x in deliveries},
            _scopes_by_case=_group([s for s in scopes if s["case_id"]], "case_id"),
            _deliveries_by_scope=_group(deliveries, "scope_id"),
            _outcomes=_group(outcomes, "delivery_id", "event"),
            _secondaries=_group(secondaries, "delivery_id", "metric"),
            _limits=_group(limits, "scope_id", "ad_id"),
            ab_rows=_group(ab, "comparison_id"),
            _ab_by_delivery=_group(ab, "delivery_id"),
            _segments=_group(segments, "delivery_id"),
            briefs=briefs,
            root=d,
        )

    # ------------------------------------------------------------------ requests and scopes

    def request(self, case_id: str) -> dict:
        if case_id in self.requests:
            return self.requests[case_id]
        if case_id in self.sample_requests:
            return self.sample_requests[case_id]
        raise KeyError(f"unknown case_id {case_id!r}")

    def case_scopes(self, case_id: str) -> list[dict]:
        return list(self._scopes_by_case.get(case_id, []))

    def eligible_scopes(self, case_id: str) -> list[dict]:
        return [s for s in self.case_scopes(case_id) if s["eligible"]]

    def brief(self, campaign_id: str) -> str:
        return self.briefs.get(campaign_id, "")

    # ------------------------------------------------------------------ evidence (as_of aware)

    def deliveries(self, scope_id: str, ad_id: str | None = None) -> list[dict]:
        rows = self._deliveries_by_scope.get(scope_id, [])
        return [r for r in rows if ad_id is None or r["ad_id"] == ad_id]

    def latest_outcome(self, delivery_id: str, event: str, as_of: str) -> dict | None:
        return _latest(self._outcomes.get((delivery_id, event), []), as_of)

    def latest_secondary(self, delivery_id: str, metric: str, as_of: str) -> dict | None:
        return _latest(self._secondaries.get((delivery_id, metric), []), as_of)

    def outcome_events(self, delivery_id: str, as_of: str) -> list[dict]:
        """Latest pre-cutoff snapshot of every event for a delivery (funnel and decoys included)."""
        out = []
        for (d_id, _event), rows in self._outcomes.items():
            if d_id == delivery_id:
                latest = _latest(rows, as_of)
                if latest:
                    out.append(latest)
        return sorted(out, key=lambda r: r["event"])

    def live_ad_limit(self, scope_id: str, ad_id: str, as_of: str) -> dict | None:
        """The limit in force at the cutoff: reported and effective by `as_of`, most recently reported.

        A record reported before the cutoff but effective later (for example "Next allocation window
        after the current booking closes") is not live; see upcoming_ad_limits.
        """
        in_force = [r for r in self._limits.get((scope_id, ad_id), []) if (r["effective_on"] or r["reported_on"]) <= as_of]
        return _latest(in_force, as_of)

    def upcoming_ad_limits(self, scope_id: str, ad_id: str, as_of: str) -> list[dict]:
        """Limits already announced at the cutoff that take effect after it (context only)."""
        rows = [r for r in self._limits.get((scope_id, ad_id), [])
                if r["reported_on"] <= as_of and (r["effective_on"] or r["reported_on"]) > as_of]
        return sorted(rows, key=lambda r: (r["effective_on"], r["limit_id"]))

    def ab_tests_for_case(self, case_id: str) -> dict[str, list[dict]]:
        """Comparisons with at least one arm delivered in this case's scopes."""
        scope_ids = {s["scope_id"] for s in self.case_scopes(case_id)}
        ids = set()
        for scope_id in scope_ids:
            for delivery in self._deliveries_by_scope.get(scope_id, []):
                for row in self._ab_by_delivery.get(delivery["delivery_id"], []):
                    ids.add(row["comparison_id"])
        return {cid: sorted(self.ab_rows[cid], key=lambda r: r["arm_id"]) for cid in sorted(ids)}

    def segments(self, delivery_id: str, as_of: str) -> list[dict]:
        rows = [r for r in self._segments.get(delivery_id, []) if r["reported_on"] <= as_of]
        return sorted(rows, key=lambda r: (r["segment_start_ms"], r["segment_end_ms"]))
