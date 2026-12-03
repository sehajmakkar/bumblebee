"""D-008: which script should the LLM write Hinglish in for TTS?

Each reply is written 3 ways and synthesized by each TTS:
  roman  : "haan bhai, yeh error isliye aa raha hai…"
  mixed  : Hindi in Devanagari, English words in Latin ("हाँ भाई, यह error …")
  deva   : everything in Devanagari ("… एरर …")
Then Sarvam STT transcribes the audio back. If the words come back, the TTS said them clearly.
Score = share of reference words recovered, compared by phonetic skeleton (script-independent).
Audio saved to logs/script_check/ to listen.

Run: uv run python scripts/tts_script_check.py
"""

import asyncio
import os
import statistics
import sys
import time
import wave
from collections import Counter
from pathlib import Path

import httpx
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
from latency_compare import _cartesia, _lead_ms, _sarvam  # noqa: E402

from bumblebee.pipeline.echo_guard import skeleton, words  # noqa: E402

load_dotenv(".env")
OUT = Path("logs/script_check")

SENTENCES = [
    {
        "roman": "Haan bhai, yeh error isliye aa raha hai kyunki numpy install nahi hai.",
        "mixed": "हाँ भाई, यह error इसलिए आ रहा है क्योंकि numpy install नहीं है।",
        "deva": "हाँ भाई, यह एरर इसलिए आ रहा है क्योंकि नम्पाई इंस्टॉल नहीं है।",
    },
    {
        "roman": "Mac ki screen par jo PDF khuli hai, use merge kar doon?",
        "mixed": "Mac की screen पर जो PDF खुली है, उसे merge कर दूँ?",
        "deva": "मैक की स्क्रीन पर जो पीडीएफ खुली है, उसे मर्ज कर दूँ?",
    },
    {
        "roman": "List mutable hoti hai, tuple immutable hota hai, clear hai?",
        "mixed": "List mutable होती है, tuple immutable होता है, clear है?",
        "deva": "लिस्ट म्यूटेबल होती है, टपल इम्यूटेबल होता है, क्लियर है?",
    },
    {
        "roman": "Kal subah saat baje ka reminder laga diya, aur kuch?",
        "mixed": "कल सुबह सात बजे का reminder लगा दिया, और कुछ?",
        "deva": "कल सुबह सात बजे का रिमाइंडर लगा दिया, और कुछ?",
    },
]
VARIANTS = ["roman", "mixed", "deva"]


def recovered(reference: str, heard: str) -> float:
    """Share of reference words whose phonetic skeleton appears in what STT heard."""
    ref = Counter(k for k in map(skeleton, words(reference)) if k)
    hyp = Counter(k for k in map(skeleton, words(heard)) if k)
    return sum((ref & hyp).values()) / max(1, sum(ref.values()))


def transcribe(http: httpx.Client, pcm: bytes) -> str:
    wav = OUT / "_tmp.wav"
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(24000)
        f.writeframes(pcm)
    r = http.post(
        "https://api.sarvam.ai/speech-to-text",
        headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        files={"file": ("a.wav", wav.read_bytes(), "audio/wav")},
        data={"model": "saaras:v4", "language_code": "hi-IN", "mode": "codemix"},
        timeout=30,
    )
    return r.json().get("transcript", "")


def save(name: str, pcm: bytes):
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(24000)
        f.writeframes(pcm)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    texts = {v: [s[v] for s in SENTENCES] for v in VARIANTS}
    audio: dict[tuple[str, str], list[tuple[float, bytes]]] = {}
    with httpx.Client(timeout=30) as http:
        _cartesia(http, "910fb75e-1d20-4840-ac63-ac6b26a71bdc", "warmup")
        for v in VARIANTS:
            audio[("cartesia dev", v)] = [
                _cartesia(http, "910fb75e-1d20-4840-ac63-ac6b26a71bdc", t) for t in texts[v]
            ]
    for v in VARIANTS:
        audio[("sarvam aayan", v)] = asyncio.run(
            _sarvam("bulbul:v4-flash", "aayan_hi_conversational", ["warmup", *texts[v]])
        )[1:]

    print(f"\n{'TTS':14} {'script':6} {'words recovered':>16} {'first audible':>14}")
    with httpx.Client() as http:
        for (tts, v), rs in audio.items():
            scores, audible = [], []
            for i, (first_byte, pcm) in enumerate(rs):
                heard = transcribe(http, pcm)
                scores.append(recovered(SENTENCES[i]["mixed"], heard))
                audible.append(first_byte + _lead_ms(pcm))
                save(f"{tts.split()[0]}_{v}_{i + 1}", pcm)
                if scores[-1] < 0.8:
                    print(f"    ↳ {tts}/{v} #{i + 1} heard: {heard!r}")
                time.sleep(0.2)
            print(
                f"{tts:14} {v:6} {statistics.mean(scores) * 100:15.0f}%"
                f" {statistics.median(audible):12.0f} ms"
            )
    (OUT / "_tmp.wav").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
