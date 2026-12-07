"""Vision provider chain: a Groq 429 goes to Gemini at once and Groq is skipped until its
retry-after passes (a silent bug here would spend the voice's token budget or hang)."""

import asyncio

import httpx
from openai import RateLimitError

from bumblebee.context.vision import Vision


def _vision(monkeypatch, groq_error=None):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GOOGLE_API_KEY", "test")
    v = Vision("qwen/qwen3.8-27b", "gemini-3.5-flash-lite")
    calls = []

    async def groq(jpeg, prompt):
        calls.append("groq")
        if groq_error:
            raise groq_error
        return "groq saw it"

    async def google(jpeg, prompt):
        calls.append("google")
        return "gemini saw it"

    v._ask_groq, v._ask_google = groq, google
    return v, calls


def _rate_limited(retry_after="30"):
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp = httpx.Response(429, headers={"retry-after": retry_after}, request=req)
    return RateLimitError("rate limited", response=resp, body=None)


def test_groq_first(monkeypatch):
    v, calls = _vision(monkeypatch)
    assert asyncio.run(v.describe(b"jpg", "ये क्या है?")) == "groq saw it"
    assert calls == ["groq"] and v.last == "qwen/qwen3.8-27b"


def test_429_falls_back_and_skips_groq(monkeypatch):
    v, calls = _vision(monkeypatch, groq_error=_rate_limited())
    assert asyncio.run(v.describe(b"jpg", "ये क्या है?")) == "gemini saw it"
    assert asyncio.run(v.describe(b"jpg", "और ये?")) == "gemini saw it"
    assert calls == ["groq", "google", "google"]  # skipped Groq while rate-limited
    assert v.last == "gemini-3.5-flash-lite"


def test_other_groq_error_falls_back(monkeypatch):
    v, calls = _vision(monkeypatch, groq_error=RuntimeError("400 image too large"))
    assert asyncio.run(v.describe(b"jpg", "ये क्या है?")) == "gemini saw it"
    assert calls == ["groq", "google"]
