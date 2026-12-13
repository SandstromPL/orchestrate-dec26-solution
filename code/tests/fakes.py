"""Fake model clients for offline tests: no network, no cost."""

import json

from llm import LLMResult, ModelUnavailable


class ScriptedLLM:
    """Replays a fixed list of (tool name, arguments) turns. A None tool name means a text-only reply."""

    model = "scripted"

    def __init__(self, steps):
        self.steps = list(steps)
        self.requests = []
        self.kwargs = []

    def chat(self, messages, **kwargs):
        self.requests.append(list(messages))  # snapshot: the agent keeps appending to the same list
        self.kwargs.append(kwargs)
        name, args = self.steps.pop(0) if self.steps else ("submit_plan", {})
        if name is None:
            return LLMResult(content=str(args), reasoning=None, tool_calls=None, finish_reason="stop",
                             usage={"prompt_tokens": 10, "completion_tokens": 5}, cached=False, latency_s=0.0,
                             model=self.model, raw_message={"role": "assistant", "content": str(args)})
        call = {"id": f"call_{len(self.requests)}", "type": "function",
                "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}
        return LLMResult(content="", reasoning=None, tool_calls=[call], finish_reason="tool_calls",
                         usage={"prompt_tokens": 100, "completion_tokens": 10}, cached=False, latency_s=0.0,
                         model=self.model, raw_message={"role": "assistant", "content": "", "tool_calls": [call]})


class FailingLLM:
    """Every call fails as if the provider were unreachable or out of balance."""

    model = "failing"

    def __init__(self, message="402 Insufficient Balance"):
        self.message = message
        self.calls = 0

    def chat(self, messages, **kwargs):
        self.calls += 1
        raise ModelUnavailable(self.message)
