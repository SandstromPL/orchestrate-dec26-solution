"""One client for every model call: disk cache, retries, and a per-call usage log.

Every call is appended to a JSONL usage log (model, purpose, tokens, latency, cache hit),
which evaluation/usage_report.md is built from. Responses are cached on disk by a hash of
the full request, so re-running unchanged work costs nothing and returns the same answer.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import openai
from openai import OpenAI

import config

class ModelUnavailable(RuntimeError):
    """The provider cannot serve calls right now (auth, balance, outage, retries exhausted).

    Cases that hit this are retried on the next run instead of being recorded as finished.
    """


_UNAVAILABLE_STATUS = {401, 402, 403}

_RETRYABLE = (
    openai.APIConnectionError,
    openai.APITimeoutError,
    openai.RateLimitError,
    openai.InternalServerError,
)


@dataclass
class LLMResult:
    content: str
    reasoning: str | None
    tool_calls: list[dict[str, Any]] | None
    finish_reason: str | None
    usage: dict[str, Any]
    cached: bool
    latency_s: float
    model: str
    raw_message: dict[str, Any] = field(default_factory=dict)

    def json(self) -> Any:
        return json.loads(self.content)


class LLM:
    def __init__(
        self,
        model: str,
        usage_log: Path | None = None,
        cache_dir: Path | None = None,
        timeout_s: float = 180.0,
        max_attempts: int = 4,
    ) -> None:
        self.model = model
        self.usage_log = usage_log or (config.CACHE_DIR / "usage" / "usage.jsonl")
        self.cache_dir = cache_dir or (config.CACHE_DIR / "llm")
        self.max_attempts = max_attempts
        self._client: OpenAI | None = None
        self._timeout_s = timeout_s
        self._lock = threading.Lock()
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def client(self) -> OpenAI:
        if self._client is None:  # created lazily so cache-only runs need no key
            self._client = OpenAI(
                api_key=config.api_key(),
                base_url=config.DEEPSEEK_BASE_URL,
                timeout=self._timeout_s,
                max_retries=0,  # retries are handled below, with logging
            )
        return self._client

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        purpose: str,
        json_mode: bool = False,
        thinking: bool = False,
        max_tokens: int = 2000,
        tools: list[dict[str, Any]] | None = None,
        use_cache: bool = True,
        extra_log: dict[str, Any] | None = None,
        reasoning_effort: str | None = None,
    ) -> LLMResult:
        effort = reasoning_effort if thinking else None  # the level means nothing without thinking
        request = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "json_mode": json_mode,
            "thinking": thinking,
            "tools": tools,
        }
        if effort:  # only then, so cache keys of calls without a level stay as they were
            request["reasoning_effort"] = effort
        key = hashlib.sha256(
            json.dumps(request, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        cache_path = self.cache_dir / key[:2] / f"{key}.json"

        if use_cache and cache_path.exists():
            stored = json.loads(cache_path.read_text(encoding="utf-8"))
            result = LLMResult(**stored, cached=True, latency_s=0.0)
            self._log(purpose, result, key, extra_log)
            return result

        extra_body: dict[str, Any] = {"thinking": {"type": "enabled" if thinking else "disabled"}}
        if effort:
            extra_body["reasoning_effort"] = effort
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "extra_body": extra_body,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if tools:
            kwargs["tools"] = tools

        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            started = time.monotonic()
            try:
                response = self.client.chat.completions.create(**kwargs)
            except _RETRYABLE as exc:
                last_error = exc
                time.sleep(min(30.0, 2.0 * 2 ** (attempt - 1)))
                continue
            except openai.APIStatusError as exc:
                if exc.status_code in _UNAVAILABLE_STATUS:
                    self._log(purpose, None, key, {"error": f"status {exc.status_code}"})
                    raise ModelUnavailable(f"provider refused the call (HTTP {exc.status_code})") from None
                raise
            latency = time.monotonic() - started
            choice = response.choices[0]
            message = choice.message
            content = message.content or ""
            # JSON mode can return blank content when the model's output was not valid JSON.
            if json_mode and not content.strip() and attempt < self.max_attempts:
                last_error = ValueError("blank JSON content")
                self._log(purpose, None, key, {"error": "blank_json", "attempt": attempt})
                continue
            tool_calls = None
            if message.tool_calls:
                tool_calls = [tc.model_dump() for tc in message.tool_calls]
            result = LLMResult(
                content=content,
                reasoning=getattr(message, "reasoning_content", None),
                tool_calls=tool_calls,
                finish_reason=choice.finish_reason,
                usage=response.usage.model_dump() if response.usage else {},
                cached=False,
                latency_s=round(latency, 3),
                model=response.model or self.model,
                raw_message=message.model_dump(exclude_none=True),
            )
            stored = {k: v for k, v in result.__dict__.items() if k not in ("cached", "latency_s")}
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(stored), encoding="utf-8")
            self._log(purpose, result, key, extra_log)
            return result

        self._log(purpose, None, key, {"error": type(last_error).__name__})
        raise ModelUnavailable(f"model call failed after {self.max_attempts} attempts ({type(last_error).__name__})")

    def _log(
        self,
        purpose: str,
        result: LLMResult | None,
        key: str,
        extra: dict[str, Any] | None,
    ) -> None:
        entry: dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "purpose": purpose,
            "model": self.model,
            "request_hash": key[:16],
        }
        if result is not None:
            usage = result.usage or {}
            entry.update(
                {
                    "cached": result.cached,
                    "latency_s": result.latency_s,
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                    "prompt_cache_hit_tokens": usage.get("prompt_cache_hit_tokens"),
                    "prompt_cache_miss_tokens": usage.get("prompt_cache_miss_tokens"),
                    "finish_reason": result.finish_reason,
                }
            )
        if extra:
            entry.update(extra)
        line = json.dumps(entry, default=str)
        with self._lock:
            with self.usage_log.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
