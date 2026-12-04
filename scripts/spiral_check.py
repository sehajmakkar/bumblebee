"""Does the reply spiral come from barge-in fragments in the history? (C-015)

Replays the Dec 4 23:47 Groq run at its first degenerate turn ("किसने बनाया तुझे बर?",
live reply "मैं सिर्फ Bumblebee") with three versions of the history, against any LLM:

  logged    : interrupted replies saved as heard ("अभी नहीं कर सकता भाई,")
  full      : interrupted replies saved as the LLM wrote them
  dropped   : interrupted assistant turns removed

A reply "collapses" if it has < 4 words or doesn't end in sentence punctuation (cut mid-thought).

    uv run --env-file .env python scripts/spiral_check.py --provider groq --runs 5
"""

import argparse
import json
import os
import time
import tomllib
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = (ROOT / "src/bumblebee/prompts/persona.md").read_text()
CFG = tomllib.loads((ROOT / "config/default.toml").read_text())["llm"]
FIX = json.loads((ROOT / "scripts/fixtures/spiral_context.json").read_text())


def history(variant: str) -> list[dict]:
    out = []
    for m in FIX["messages"]:
        if "full" in m:  # an interrupted assistant reply
            if variant == "dropped":
                continue
            key = "full" if variant == "full" else "content"
            out.append({"role": "assistant", "content": m[key]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def ask_openai(provider: str, msgs: list[dict]) -> str:
    c = CFG[provider]
    base = {"groq": "https://api.groq.com/openai/v1", "cerebras": "https://api.cerebras.ai/v1"}
    body = {"model": c["model"], "messages": [{"role": "system", "content": SYSTEM}, *msgs]}
    body |= {k: v for k, v in c.items() if k != "model"}
    hdr = {"Authorization": f"Bearer {os.environ[provider.upper() + '_API_KEY']}"}
    for attempt in range(6):
        r = httpx.post(f"{base[provider]}/chat/completions", json=body, headers=hdr, timeout=30)
        if r.status_code != 429:
            break
        time.sleep(float(r.headers.get("retry-after", 2**attempt)))
    r.raise_for_status()
    return (r.json()["choices"][0]["message"]["content"] or "").strip()


def ask_google(msgs: list[dict]) -> str:
    from google import genai
    from google.genai import types

    c = CFG["google"]
    client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    contents = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in msgs
    ]
    r = client.models.generate_content(
        model=c["model"],
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            max_output_tokens=c.get("max_tokens", 256),
            thinking_config=types.ThinkingConfig(thinking_level="minimal"),
        ),
    )
    return (r.text or "").strip()


def collapsed(reply: str) -> bool:
    return len(reply.split()) < 4 or not reply.rstrip().endswith(("।", "?", ".", "!"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="groq", choices=["groq", "cerebras", "google"])
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    pause = {"groq": 2.0, "cerebras": 12.5, "google": 0.5}[a.provider]
    print(f"{a.provider} · {CFG[a.provider]['model']} · question: {FIX['question']}")
    for variant in ("logged", "full", "dropped"):
        msgs = history(variant) + [{"role": "user", "content": FIX["question"]}]
        bad, replies = 0, []
        for _ in range(a.runs):
            t0 = time.perf_counter()
            reply = ask_google(msgs) if a.provider == "google" else ask_openai(a.provider, msgs)
            ms = (time.perf_counter() - t0) * 1000
            bad += collapsed(reply)
            replies.append(f"{reply!r} ({ms:.0f} ms)")
            time.sleep(pause)
        print(f"\n{variant:8s} collapsed {bad}/{a.runs}")
        for r in replies:
            print("   ", r)


if __name__ == "__main__":
    main()
