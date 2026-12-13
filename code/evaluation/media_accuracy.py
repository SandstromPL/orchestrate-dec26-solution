"""Accuracy of the vision catalog against hand-checked labels (evaluation/gold_media.json)."""

from __future__ import annotations

import json
from pathlib import Path

import config

GOLD_PATH = Path(__file__).resolve().parent / "gold_media.json"


def _norm(text: str) -> str:
    return " ".join(str(text).replace("’", "'").lower().split())


def _frame(desc: dict, t: float) -> dict | None:
    frames = desc.get("frames") or []
    return min(frames, key=lambda f: abs((f.get("t") or 0) - t), default=None) if frames else None


def _check(entry: dict, check: dict) -> bool:
    desc = entry.get("description") or {}
    target = _frame(desc, check["t"]) if "t" in check else desc
    if target is None:
        return False
    kind, value = check["type"], check["value"]
    if kind == "text_contains":
        return _norm(value) in _norm(" | ".join(target.get("on_screen_text") or []))
    if kind == "shows_contains":
        return _norm(value) in _norm(target.get("shows", ""))
    if kind == "flag_true":
        return target.get(value) is True
    if kind == "field_null":
        return not target.get(value)
    if kind == "product_count":
        return sum(int(p.get("count") or 0) for p in target.get("products") or []
                   if check["item"] in _norm(p.get("name", ""))) == value
    raise ValueError(f"unknown check type {kind}")


def media_accuracy(catalog: dict | None = None, gold_path: Path = GOLD_PATH) -> dict:
    if catalog is None:
        catalog = json.loads(config.MEDIA_INDEX_PATH.read_text(encoding="utf-8"))
    gold = json.loads(Path(gold_path).read_text(encoding="utf-8"))["checks"]
    misses = []
    for check in gold:
        entry = catalog["files"].get(check["file"], {})
        if not _check(entry, check):
            where = f" at {check['t']} s" if "t" in check else ""
            misses.append(f"{check['file']}{where}: {check['type']} {check.get('item', '')} {check['value']}".replace("  ", " "))
    return {"checks": len(gold), "passed": len(gold) - len(misses), "misses": misses}
