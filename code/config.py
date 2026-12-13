"""Paths, model names and secrets loading. Every other module imports from here."""

from __future__ import annotations

import os
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
REPO_DIR = CODE_DIR.parent


def _load_dotenv() -> None:
    """Read KEY=VALUE lines from the repo-root .env (then code/.env).

    Values already in the environment win. Nothing here is ever printed or logged.
    """
    for path in (REPO_DIR / ".env", CODE_DIR / ".env"):
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def reasoning_effort_setting(raw: str) -> str:
    """DeepSeek's thinking level: low, high (the provider's default) or max."""
    value = raw.strip().lower()
    if value not in ("low", "high", "max"):
        raise ValueError(f"AGENT_REASONING_EFFORT must be low, high or max (got {raw!r})")
    return value


DATASET_DIR = Path(os.environ.get("DATASET_DIR", REPO_DIR / "dataset")).resolve()
CACHE_DIR = Path(os.environ.get("CACHE_DIR", CODE_DIR / ".cache")).resolve()
PROMPTS_DIR = CODE_DIR / "prompts"
MEDIA_INDEX_PATH = CODE_DIR / "media_index" / "media_catalog.json"

DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
# deepseek-flash is the only DeepSeek model that accepts images (checked 2026-12-13).
VISION_MODEL = os.environ.get("VISION_MODEL", "deepseek-flash")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "deepseek-flash")
AGENT_THINKING = os.environ.get("AGENT_THINKING", "enabled").lower() != "disabled"
# Low keeps thinking short: code already computes and checks every number (see README, cost section).
AGENT_REASONING_EFFORT = reasoning_effort_setting(os.environ.get("AGENT_REASONING_EFFORT", "low"))
AGENT_MAX_TOKENS = int(os.environ.get("AGENT_MAX_TOKENS", "12000"))


def api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "DEEPSEEK_API_KEY is not set. Add it to .env at the repository root "
            "(see code/.env.example) or export it in your shell."
        )
    return key
