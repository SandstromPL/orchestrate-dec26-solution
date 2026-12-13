"""Characterization tests for llm.py: response cache and blank-JSON retry, with a fake client."""

import json

from openai.types.chat import ChatCompletion

from llm import LLM


def _completion(content: str) -> ChatCompletion:
    return ChatCompletion.model_validate({
        "id": "x", "object": "chat.completion", "created": 0, "model": "deepseek-flash",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    })


class FakeClient:
    def __init__(self, contents):
        self.contents = list(contents)
        self.calls = 0
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.calls += 1
        return _completion(self.contents.pop(0))


def _llm(tmp_path, contents):
    llm = LLM("deepseek-flash", usage_log=tmp_path / "usage.jsonl", cache_dir=tmp_path / "cache")
    llm._client = FakeClient(contents)
    return llm


def test_identical_call_is_served_from_cache(tmp_path):
    llm = _llm(tmp_path, ['{"a": 1}'])
    msgs = [{"role": "user", "content": "say json"}]
    first = llm.chat(msgs, purpose="t", json_mode=True)
    second = llm.chat(msgs, purpose="t", json_mode=True)
    assert first.json() == second.json() == {"a": 1}
    assert llm._client.calls == 1 and second.cached
    log = [json.loads(line) for line in (tmp_path / "usage.jsonl").read_text().splitlines()]
    assert [entry["cached"] for entry in log] == [False, True]
    assert log[0]["prompt_tokens"] == 10


def test_blank_json_content_is_retried(tmp_path):
    llm = _llm(tmp_path, ["   ", '{"ok": true}'])
    result = llm.chat([{"role": "user", "content": "json"}], purpose="t", json_mode=True)
    assert result.json() == {"ok": True}
    assert llm._client.calls == 2
