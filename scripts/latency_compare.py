"""Quick provider latency comparison: LLM TTFT, TTS TTFB, STT (batch) on Hinglish.

Measures what the voice loop feels, on warm connections, from this Mac:
  LLM : time to the first *spoken* token (reasoning tokens don't count)
  TTS : time from sending a sentence to the first audio byte
  STT : transcript + time for the Day 1 Hinglish WAV (batch; streaming is measured live)

Run: uv run python scripts/latency_compare.py [llm|tts|stt]   (default: all)
"""

import asyncio
import base64
import json
import os
import statistics
import sys
import time
from pathlib import Path

import httpx
import websockets
from dotenv import load_dotenv

load_dotenv(".env")
PERSONA = Path("src/bumblebee/prompts/persona.md").read_text()
PROMPTS = [
    "yaar warmup",  # discarded: first call pays connection setup
    "yeh error kya hai, ModuleNotFoundError numpy?",
    "bhai Python mein list aur tuple mein kya farak hai?",
    "kal subah 7 baje ka alarm laga sakte ho?",
    "VS Code mein terminal kaise kholte hain?",
    "ek line mein batao async kya hota hai",
]
SENTENCE = "हाँ, यह error इसलिए आ रहा है क्योंकि numpy install नहीं है, एक बार pip install चलाओ।"


def ms(t0: float) -> float:
    return (time.perf_counter() - t0) * 1000


# ------------------------------------------------------------------ LLM

OPENAI_COMPAT = {
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
}
LLMS = [  # (provider, model, extra request params to minimise reasoning)
    ("google", "gemini-3.5-flash-lite", {}),
    ("cerebras", "gpt-oss-120b", {"reasoning_effort": "low"}),  # RPM-limited: pace runs
    ("cerebras", "qwen-3.8-27b", {"reasoning_effort": "none"}),
    ("groq", "openai/gpt-oss-120b", {"reasoning_effort": "low"}),
    ("groq", "openai/gpt-oss-20b", {"reasoning_effort": "low"}),
    ("groq", "qwen/qwen3.8-27b", {"reasoning_effort": "none"}),
]


def _stream_openai(http, provider, model, extra, prompt):
    base, env = OPENAI_COMPAT[provider]
    body = {
        "model": model,
        "stream": True,
        "max_tokens": 300,
        "messages": [{"role": "system", "content": PERSONA}, {"role": "user", "content": prompt}],
        **extra,
    }
    hdr = {"Authorization": f"Bearer {os.environ[env]}"}
    with http.stream("POST", f"{base}/chat/completions", json=body, headers=hdr) as r:
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {r.read()[:160]!r}")
        for line in r.iter_lines():
            if not line.startswith("data:") or line.strip() == "data: [DONE]":
                continue
            delta = json.loads(line[5:])["choices"][0].get("delta", {})
            if delta.get("content"):
                yield delta["content"]


def _stream_gemini(http, model, prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent"
    body = {
        "systemInstruction": {"parts": [{"text": PERSONA}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"thinkingConfig": {"thinkingLevel": "minimal"}},
    }
    hdr = {"x-goog-api-key": os.environ["GOOGLE_API_KEY"]}
    with http.stream("POST", url, params={"alt": "sse"}, json=body, headers=hdr) as r:
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {r.read()[:160]!r}")
        for line in r.iter_lines():
            if line.startswith("data:"):
                for c in json.loads(line[5:]).get("candidates", []):
                    for p in c.get("content", {}).get("parts", []):
                        if p.get("text") and not p.get("thought"):
                            yield p["text"]


def bench_llm():
    print("\n=== LLM: time to first spoken token (warm, 5 Hinglish prompts) ===")
    rows = []
    with httpx.Client(timeout=httpx.Timeout(20)) as http:
        for provider, model, extra in LLMS:
            ttfts, sample = [], ""
            try:
                for i, prompt in enumerate(PROMPTS):
                    t0, first, text = time.perf_counter(), None, ""
                    stream = (
                        _stream_gemini(http, model, prompt)
                        if provider == "google"
                        else _stream_openai(http, provider, model, extra, prompt)
                    )
                    for chunk in stream:
                        first = first if first is not None else ms(t0)
                        text += chunk
                    if i > 0 and first is not None:
                        ttfts.append(first)
                    if i == 2:
                        sample = text.strip().replace("\n", " ")
            except Exception as e:
                print(f"  {provider:8} {model:24} ERROR {e}")
                continue
            p50 = statistics.median(ttfts)
            rows.append((p50, provider, model))
            print(
                f"  {provider:8} {model:24} p50 {p50:6.0f} ms | max {max(ttfts):6.0f} ms"
                f" | {[round(x) for x in ttfts]}\n{'':36}↳ {sample[:110]!r}"
            )
    if rows:
        best = min(rows)
        print(f"  ⇒ fastest: {best[1]} {best[2]} ({best[0]:.0f} ms p50)")


# ------------------------------------------------------------------ TTS


def _cartesia_ttfb(http) -> float:
    body = {
        "model_id": "sonic-3.6",
        "transcript": SENTENCE,
        "voice": {"mode": "id", "id": "4459a9a5-69d6-4680-b970-e13dc51845b6"},
        "language": "hi",
        "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 24000},
    }
    hdr = {"X-API-Key": os.environ["CARTESIA_API_KEY"], "Cartesia-Version": "2025-04-16"}
    t0 = time.perf_counter()
    with http.stream("POST", "https://api.cartesia.ai/tts/bytes", json=body, headers=hdr) as r:
        first = None
        for _ in r.iter_bytes():  # read to the end so the connection can be reused
            first = first if first is not None else ms(t0)
    return first


async def _sarvam_ttfbs(model: str, speaker: str, n: int) -> list[float]:
    url = f"wss://api.sarvam.ai/text-to-speech/ws?model={model}&send_completion_event=true"
    hdr = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
    cfg = {
        "target_language_code": "hi-IN",
        "speaker": speaker,
        "speech_sample_rate": "24000",
        "output_audio_codec": "linear16",
        "model": model,
    }
    out = []
    async with websockets.connect(url, additional_headers=hdr) as ws:
        await ws.send(json.dumps({"type": "config", "data": cfg}))
        for _ in range(n):
            t0, first = time.perf_counter(), None
            await ws.send(json.dumps({"type": "text", "data": {"text": SENTENCE}}))
            await ws.send(json.dumps({"type": "flush"}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), 15))
                if m.get("type") == "audio" and first is None:
                    first = ms(t0)
                    base64.b64decode(m["data"]["audio"])
                elif m.get("type") == "error":
                    raise RuntimeError(m["data"])
                elif m.get("type") == "event" and m.get("data", {}).get("event_type") == "final":
                    break
            out.append(first)
    return out


def bench_tts():
    print("\n=== TTS: time to first audio byte (warm, same Hinglish sentence ×4) ===")
    with httpx.Client(timeout=20) as http:
        c = [_cartesia_ttfb(http) for _ in range(5)][1:]
    print(
        f"  cartesia sonic-3.6 (Siya)          p50 {statistics.median(c):5.0f} ms"
        f"  {[round(x) for x in c]}"
    )
    for model, speaker in [("bulbul:v3", "kavya"), ("bulbul:v4-flash", "kavya_hi_conversational")]:
        try:
            s = asyncio.run(_sarvam_ttfbs(model, speaker, 5))[1:]
            print(
                f"  sarvam {model:16} ({speaker[:5]})  p50 {statistics.median(s):5.0f} ms"
                f"  {[round(x) for x in s]}"
            )
        except Exception as e:
            print(f"  sarvam {model:16} ERROR {e}")


# ------------------------------------------------------------------ STT


def bench_stt():
    wav = Path("labs/out/01_me.wav")
    print(f"\n=== STT (batch) on {wav}: 'haan toh… matlab… yeh error kya hai?' ===")
    audio = wav.read_bytes()
    with httpx.Client(timeout=30) as http:
        for _ in range(2):
            t0 = time.perf_counter()
            r = http.post(
                "https://api.deepgram.com/v1/listen",
                params={"model": "nova-3", "language": "multi", "punctuate": "true"},
                headers={
                    "Authorization": f"Token {os.environ['DEEPGRAM_API_KEY']}",
                    "Content-Type": "audio/wav",
                },
                content=audio,
            )
            t = ms(t0)
        text = r.json()["results"]["channels"][0]["alternatives"][0]["transcript"]
        print(f"  deepgram nova-3 multi   {t:5.0f} ms  {text!r}")
        for model, mode in [("saaras:v4", "codemix"), ("saaras:v4", "transcribe")]:
            for _ in range(2):
                t0 = time.perf_counter()
                r = http.post(
                    "https://api.sarvam.ai/speech-to-text",
                    headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
                    files={"file": ("me.wav", audio, "audio/wav")},
                    data={"model": model, "language_code": "hi-IN", "mode": mode},
                )
                t = ms(t0)
            body = r.json()
            text = body.get("transcript", body)
            print(f"  sarvam {model} {mode:10} {t:5.0f} ms  {text!r}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "llm"):
        bench_llm()
    if which in ("all", "tts"):
        bench_tts()
    if which in ("all", "stt"):
        bench_stt()
