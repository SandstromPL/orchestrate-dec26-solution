"""An independent recomputation of pair metrics straight from the SQLite files.

The agent's numbers come from data.py and metrics.py (Python over loaded rows). This module answers the
same question with SQL window functions over the raw tables, so the evaluator does not check the code
with itself: a bug in the shared code shows up as a disagreement here.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

_CONNECTIONS: dict[str, sqlite3.Connection] = {}

_LATEST = """
    SELECT delivery_id, {value_cols} FROM (
        SELECT delivery_id, {value_cols},
               ROW_NUMBER() OVER (PARTITION BY delivery_id
                                  ORDER BY reported_on DESC,
                                           CAST(SUBSTR(report_id, INSTR(report_id, '_') + 1) AS INTEGER) DESC) AS rn
        FROM {table}
        WHERE {key_col} = ? AND reported_on <= ? AND delivery_id IN ({placeholders}))
    WHERE rn = 1
"""


def _db(dataset_dir: Path) -> sqlite3.Connection:
    key = str(Path(dataset_dir).resolve())
    if key not in _CONNECTIONS:
        con = sqlite3.connect(":memory:", check_same_thread=False)
        for name in ("delivery_report", "outcome_reports", "secondary_reports"):
            con.execute(f"ATTACH DATABASE ? AS {name}", (f"file:{Path(dataset_dir) / (name + '.sqlite')}?mode=ro",))
        _CONNECTIONS[key] = con
    return _CONNECTIONS[key]


def sql_pair_metrics(dataset_dir: Path, req: dict, ad_id: str, scope_id: str) -> dict:
    con, as_of = _db(dataset_dir), req["as_of"]
    deliveries = con.execute(
        "SELECT delivery_id, spend_usd FROM delivery_report.delivery_report "
        "WHERE scope_id = ? AND ad_id = ? AND delivery_date <= ?", (scope_id, ad_id, as_of)).fetchall()
    ids = [d[0] for d in deliveries]
    out = {"spend_usd": round(sum(d[1] or 0 for d in deliveries), 2) if deliveries else None,
           "qualifying_outcomes": None, "primary_status": "unavailable",
           "secondary_counts": None, "secondary_status": "unavailable"}
    if not ids:
        return out
    marks = ",".join("?" * len(ids))
    outcomes = con.execute(_LATEST.format(value_cols="count", table="outcome_reports.outcome_reports",
                                          key_col="event", placeholders=marks),
                           [req["success_event"], as_of, *ids]).fetchall()
    if len(outcomes) == len(ids):
        if any(row[1] is None for row in outcomes):
            out["primary_status"] = "pending"
        else:
            out.update(primary_status="confirmed", qualifying_outcomes=sum(row[1] for row in outcomes))
    secondary = con.execute(_LATEST.format(value_cols="numerator, denominator", table="secondary_reports.secondary_reports",
                                           key_col="metric", placeholders=marks),
                            [req["secondary_metric"], as_of, *ids]).fetchall()
    if len(secondary) == len(ids):
        if any(row[1] is None or row[2] is None for row in secondary):
            out["secondary_status"] = "pending"
        else:
            num, den = sum(row[1] for row in secondary), sum(row[2] for row in secondary)
            if den:
                out.update(secondary_status="confirmed", secondary_counts=(num, den))
    return out


def expected_primary_value(req: dict, sql: dict) -> float | None:
    """The primary value implied by the SQL counts (None when the request does not state a unit value)."""
    n, spend = sql["qualifying_outcomes"], sql["spend_usd"]
    if sql["primary_status"] != "confirmed" or n is None:
        return None
    if req["objective"] == "cost_per_outcome":
        return round(spend / n, 2) if n else None
    if req["objective"] == "max_confirmed_outcomes":
        return n
    if req["objective"] == "net_value" and req.get("outcome_value_usd") is not None:
        return round(n * (req["outcome_value_usd"] - (req.get("incentive_cost_usd") or 0.0)) - spend, 2)
    return None
