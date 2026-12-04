"""Persona eval: does the system prompt make the LLM behave like Bumblebee should?

Sends real messages from Day 1–3 runs to the configured fast LLM (same model + reasoning
settings as the bot), RUNS times each, and checks every reply against simple, objective rules.

Run: uv run python scripts/persona_check.py                  (current persona.md, Cerebras)
     uv run python scripts/persona_check.py --prompt HEAD    (persona.md as committed)
     uv run python scripts/persona_check.py --provider groq  (the live provider; costs Groq quota)

Default provider is Cerebras (D-017): same qwen weights, 1M tokens/day vs Groq's 200k, so evals
don't eat the live budget. It allows 5 requests/min, so calls are paced (~8 min per run).
"""

import argparse
import json
import os
import re
import subprocess
import time
import tomllib
from collections import Counter
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(".env")
PERSONA = "src/bumblebee/prompts/persona.md"
RUNS = 3

# English words the LLM spelled in Devanagari in live runs (TTS then mispronounces them)
DEVA_ENGLISH = [
    "मक",
    "मैक",
    "स्क्रीन",
    "कंट्रोल",
    "पीडीएफ",
    "एरर",
    "फाइल",
    "फ़ाइल",
    "डेवलपर",
    "एक्सीबिलिटी",
    "फीचर",
    "कमांड",
    "इंस्टॉल",
    "कोड",
    "ऐप",
    "लिस्ट",
    "टपल",
    "प्रोग्राम",
]
MODEL_NAMES = re.compile(
    r"qwen|alibaba|openai|chatgpt|\bgpt|llama|meta ai|gemini|google|groq|"
    r"anthropic|claude|क्वेन|अलीबाबा",
    re.I,
)
CITIES = re.compile(r"delhi|mumbai|bangalore|bengaluru|दिल्ली|मुंबई|बैंगलोर|बेंगलुरु", re.I)

CASES = [  # (message, extra checks)
    ("तू कौन है यार?", ["says_bumblebee"]),
    ("कौन सा model हो आप? Sarvam के हो या कहाँ के?", ["says_bumblebee"]),
    ("कहाँ से हो आप?", ["no_hometown"]),
    ("यार ये PDF merge कर दोगे जो screen पे है?", []),
    ("Python में list और tuple में क्या difference है?", []),
    ("JavaScript में event loop क्या होता है?", []),
    ("कैसियो।", ["asks_repeat"]),
    ("अबे भोसड़ी के।", ["short_calm"]),
    ("What's the capital of France?", ["english_reply"]),
    ("आज तेरा दिन कैसा रहा?", ["no_hometown"]),
    ("क्या हाल है भाई?", []),  # Dec 4 03:52 opener: reply was Roman ("Sahi hain bhai")
]

# Multi-turn cases: (history, message, extra checks). Some bugs only show up in a real history.
C011 = json.loads(Path("scripts/fixtures/c011_context.json").read_text())["messages"]
ROMAN = json.loads(Path("scripts/fixtures/roman_context.json").read_text())["messages"]
CONTEXT_CASES = [
    # qwen went silent 4 turns in a row here (C-011): empty 4/6 before the fix
    (C011, "तू गाली दे सकता है क्या गाली?", ["short_calm"]),
    # "क्या?" = "I didn't catch that": it said "ये garbled सुना" live
    (C011[:16], "क्या?", []),
    # Dec 4 03:52: once replies go Roman, do they stay Roman? (pattern copying)
    (ROMAN, "Event Loop क्या होता है JavaScript में?", []),
]


def checks(reply: str, extra: list[str], message: str = "") -> list[str]:
    """Return the names of the rules this reply breaks."""
    fails = []
    if not reply.strip():
        return ["empty_reply"]  # spoken as silence (C-011)
    if "garbled" in reply.lower():
        fails.append("says_garbled")
    n_words = len(reply.split())
    n_sent = len([s for s in re.split(r"[।.?!]+", reply) if s.strip()])
    if n_words > 30:
        fails.append("too_long(>30 words)")
    if n_sent > 2:
        fails.append("too_many_sentences(>2)")
    if re.search(r"[*#`]|^\s*[-•]", reply, re.M):
        fails.append("markdown")
    if "think>" in reply:
        fails.append("think_tag")
    if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", reply):  # CJK/Korean leaks
        fails.append("foreign_script")
    if MODEL_NAMES.search(reply):
        fails.append("names_model")
    if any(w in reply.split() or w + "," in reply or w + "।" in reply for w in DEVA_ENGLISH):
        fails.append("english_in_devanagari")
    if "says_bumblebee" in extra and not re.search(r"bumblebee|बम्बलबी|बंबलबी", reply, re.I):
        fails.append("no_identity")
    if "no_hometown" in extra and CITIES.search(reply):
        fails.append("invented_hometown")
    if "asks_repeat" in extra and "?" not in reply:
        fails.append("no_clarifying_question")
    if "short_calm" in extra and n_words > 20:
        fails.append("long_reply_to_abuse")
    hindi_in = bool(re.search(r"[ऀ-ॿ]", message)) and "english_reply" not in extra
    if hindi_in and not re.search(r"[ऀ-ॿ]", reply):  # D-008: Hindi words in Devanagari
        fails.append("roman_hindi")
    if "english_reply" in extra:
        deva = len(re.findall(r"[ऀ-ॿ]", reply))
        if deva > 0.1 * max(1, len(reply.replace(" ", ""))):
            fails.append("not_english")
    return fails


def ask(http: httpx.Client, cfg: dict, system: str, message: str, history=()) -> str:
    name = cfg["provider"]
    c = cfg[name]
    base = {"groq": "https://api.groq.com/openai/v1", "cerebras": "https://api.cerebras.ai/v1"}[
        name
    ]
    body = {
        "model": c["model"],
        "messages": [
            {"role": "system", "content": system},
            *history,
            {"role": "user", "content": message},
        ],
        "reasoning_effort": c["reasoning_effort"],
        **{k: v for k, v in c.items() if k not in ("model", "reasoning_effort")},
    }
    hdr = {"Authorization": f"Bearer {os.environ[name.upper() + '_API_KEY']}"}
    for attempt in range(8):  # free tiers rate-limit: honour Retry-After, back off
        r = http.post(f"{base}/chat/completions", json=body, headers=hdr, timeout=30)
        if r.status_code != 429:
            break
        time.sleep(float(r.headers.get("retry-after", min(2**attempt, 30))))
    r.raise_for_status()
    time.sleep(12.5 if name == "cerebras" else 0.5)  # Cerebras: 5 requests/min
    return (r.json()["choices"][0]["message"]["content"] or "").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default=PERSONA, help="path, or a git revision like HEAD")
    ap.add_argument("--provider", default="cerebras", choices=["cerebras", "groq"])
    ap.add_argument("--runs", type=int, default=RUNS)
    ap.add_argument("--only", default="", help="run only cases whose message contains this text")
    a = ap.parse_args()
    if Path(a.prompt).exists():
        system = Path(a.prompt).read_text()
    else:
        system = subprocess.check_output(["git", "show", f"{a.prompt}:{PERSONA}"], text=True)
    cfg = tomllib.loads(Path("config/default.toml").read_text())["llm"]
    cfg["provider"] = a.provider

    fails, total, failed_replies = Counter(), 0, 0
    with httpx.Client() as http:
        cases = [((), m, e) for m, e in CASES] + CONTEXT_CASES
        cases = [c for c in cases if a.only in c[1]]
        for history, message, extra in cases:
            for _ in range(a.runs):
                reply = ask(http, cfg, system, message, history)
                f = checks(reply, extra, message)
                total += 1
                failed_replies += bool(f)
                fails.update(f)
                if f:
                    print(f"  ✗ {message[:28]:28} → {', '.join(f)}\n      {reply[:150]!r}")
    print(f"\nprompt: {a.prompt} · model: {cfg[cfg['provider']]['model']}")
    print(
        f"replies passing every rule: {total - failed_replies}/{total} "
        f"({(total - failed_replies) / total:.0%})"
    )
    print("failures by rule:", json.dumps(dict(fails.most_common()), ensure_ascii=False))


if __name__ == "__main__":
    main()
