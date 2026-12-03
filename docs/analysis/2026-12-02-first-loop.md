# Dec 2 · First voice loop (Deepgram → Gemini → Cartesia, PyAudio)

**Setup:** Deepgram nova-3 `multi` · Gemini 3.5 flash-lite · Cartesia sonic-3.6 (Siya) · PyAudio (no AEC) · Silero VAD 0.2 s + Smart Turn v3.

## Numbers
**2026-12-02 04:12** · 8 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 227 | 645 | 710 |
| turn detection | 8 | 2734 | 2865 |
| LLM inference | 454 | 987 | 989 |
| sentence aggregation | 86 | 166 | 179 |
| speech synthesis | 90 | 154 | 174 |
| **TOTAL** | **1481** | **3889** | 3960 |

Smart Turn fallback stalls: 2/8 · without stalls: p50 1256 ms, p95 1910 ms

**2026-12-02 04:18** · 4 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 133 | 174 | 180 |
| turn detection | 12 | 28 | 30 |
| LLM inference | 413 | 502 | 512 |
| sentence aggregation | 93 | 105 | 105 |
| speech synthesis | 84 | 108 | 112 |
| **TOTAL** | **936** | **1101** | 1122 |

Smart Turn fallback stalls: 0/4 · without stalls: p50 936 ms, p95 1101 ms

## What happened
- **Run 1 (04:12): self-interruption loop.** The bot's voice leaked from the earphones into the inline mic → VAD said "user speaking" → interruption → Deepgram transcribed the bot's own `'अरे यार'` → the LLM answered itself, again and again. → **C-003**.
- **Run 2 (04:18):** the text-level echo guard held reply 1, but from reply 2 on, 6 of 8 "barge-ins" were echo. Gemini drifted to Roman Hinglish (`bilkul sahi`) while Deepgram transcribed the echo in Devanagari (`बिल्कुल सही`), so word overlap read 0%. → phonetic skeleton matching.
- Clean turns were already **0.94 s p50**, and Gemini TTFT (~0.45 s) was the biggest stage.

## Actions taken
Echo guard (text) → phonetic matching → then **signal-level AEC via Apple VPIO** (D-012).
