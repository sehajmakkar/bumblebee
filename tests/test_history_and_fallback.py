"""History cap (token budget) and the Groq 429 → fallback path: both fail silently if wrong."""

import asyncio
import time

import httpx
import openai

from bumblebee.pipeline.reply_history import trim_history
from bumblebee.providers import _groq_with_fallback, fallback_params


def _conv(n_pairs: int) -> list:
    out = []
    for i in range(n_pairs):
        out += [{"role": "user", "content": f"q{i}"}, {"role": "assistant", "content": f"a{i}"}]
    return out


def test_trim_keeps_last_messages_starting_on_user():
    msgs = _conv(10) + [{"role": "user", "content": "now"}]  # 21 messages
    kept = trim_history(msgs, 16)
    assert kept[0]["role"] == "user" and kept[-1]["content"] == "now"
    assert len(kept) == 15  # 16 would start on an assistant reply → drop it
    assert trim_history(msgs, 0) == msgs and trim_history(msgs[:4], 16) == msgs[:4]


def test_fallback_params_drop_groq_extras():
    params = {
        "model": "qwen/qwen3.8-27b",
        "stream": True,
        "messages": [],
        "reasoning_effort": "none",
        "extra_body": {"reasoning_format": "hidden"},
        "max_completion_tokens": 400,
    }
    cfg = {"model": "qwen-3.8-27b", "reasoning_effort": "none", "max_completion_tokens": 400}
    out = fallback_params(params, cfg)
    assert out["model"] == "qwen-3.8-27b" and "extra_body" not in out and out["stream"]


class _Create:
    def __init__(self, result):
        self.calls, self._result = [], result

    async def create(self, **params):
        self.calls.append(params)
        if isinstance(self._result, Exception):
            raise self._result
        return self._result


class _Client:
    def __init__(self, result):
        self.chat = type("Chat", (), {})()
        self.chat.completions = _Create(result)
        self.options = []

    def with_options(self, **kw):
        self.options.append(kw)
        return self


def test_429_goes_to_fallback_then_groq_is_skipped(monkeypatch):
    from pipecat.processors.aggregators.llm_context import LLMContext

    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("CEREBRAS_API_KEY", "x")
    Service = _groq_with_fallback("cerebras", {"model": "qwen-3.8-27b"})
    llm = Service(
        api_key="x", settings=Service.Settings(model="qwen/qwen3.8-27b", system_instruction="s")
    )
    resp = httpx.Response(
        429, headers={"retry-after": "30"}, request=httpx.Request("POST", "http://x")
    )
    llm._client = _Client(openai.RateLimitError("limit", response=resp, body=None))
    llm._fb_client = _Client("fallback-stream")
    ctx = LLMContext(messages=[{"role": "user", "content": "hi"}])

    assert asyncio.run(llm.get_chat_completions(ctx)) == "fallback-stream"
    assert llm._client.options == [{"max_retries": 0}]  # no hidden SDK retry
    assert llm._fb_client.chat.completions.calls[0]["model"] == "qwen-3.8-27b"
    assert llm._groq_back_at > time.monotonic() + 25

    asyncio.run(llm.get_chat_completions(ctx))  # inside retry-after: Groq not even tried
    assert len(llm._client.chat.completions.calls) == 1 and llm.fallbacks == 2
