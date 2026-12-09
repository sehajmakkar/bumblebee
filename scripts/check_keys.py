"""Check every provider key in .env with one cheap authenticated request.

Prints PASS / FAIL / MISSING per provider. Never prints a key.
Run: uv run python scripts/check_keys.py
"""

import os

import httpx
from dotenv import load_dotenv

load_dotenv()

# provider -> (env var, method, url, headers builder, json body or None)
# Each one hits a read-only or near-free endpoint. All that matters is whether auth is accepted.
CHECKS = {
    "Deepgram": (
        "DEEPGRAM_API_KEY",
        "GET",
        "https://api.deepgram.com/v1/projects",
        lambda k: {"Authorization": f"Token {k}"},
        None,
    ),
    "Sarvam": (
        "SARVAM_API_KEY",
        "POST",
        "https://api.sarvam.ai/text-lid",
        lambda k: {"api-subscription-key": k},
        {"input": "kya haal hai"},
    ),
    "Cartesia": (
        "CARTESIA_API_KEY",
        "GET",
        "https://api.cartesia.ai/voices",
        lambda k: {"X-API-Key": k, "Cartesia-Version": "2025-04-16"},
        None,
    ),
    "Gemini": (
        "GOOGLE_API_KEY",
        "GET",
        "https://generativelanguage.googleapis.com/v1beta/models",
        lambda k: {"x-goog-api-key": k},
        None,
    ),
    "Groq": (
        "GROQ_API_KEY",
        "GET",
        "https://api.groq.com/openai/v1/models",
        lambda k: {"Authorization": f"Bearer {k}"},
        None,
    ),
    "Tavily": (
        "TAVILY_API_KEY",
        "GET",
        "https://api.tavily.com/usage",
        lambda k: {"Authorization": f"Bearer {k}"},
        None,
    ),
    "Cerebras": (
        "CEREBRAS_API_KEY",
        "GET",
        "https://api.cerebras.ai/v1/models",
        lambda k: {"Authorization": f"Bearer {k}"},
        None,
    ),
}


def check(name: str, env: str, method: str, url: str, headers, body) -> str:
    key = os.getenv(env, "").strip()
    if not key:
        return f"MISSING  {name:<9} ({env} not set)"
    try:
        r = httpx.request(method, url, headers=headers(key), json=body, timeout=10)
    except httpx.HTTPError as e:
        return f"ERROR    {name:<9} network: {type(e).__name__}"
    if r.is_success:
        return f"PASS     {name:<9} ({r.status_code}, {r.elapsed.total_seconds() * 1000:.0f} ms)"
    if r.status_code in (401, 403):
        return f"FAIL     {name:<9} key rejected ({r.status_code})"
    # Any other status means auth got through but the request shape was off. Worth a look.
    return f"CHECK    {name:<9} unexpected status {r.status_code}"


if __name__ == "__main__":
    for name, spec in CHECKS.items():
        print(check(name, *spec))
    print("Picovoice: checked on Day 7 when Porcupine loads.")
