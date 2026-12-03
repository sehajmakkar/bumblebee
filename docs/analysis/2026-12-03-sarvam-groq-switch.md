# Dec 3 21:02–21:12 · Switch to Sarvam STT/TTS + Groq qwen

**Setup:** Sarvam saaras:v4 `codemix` · Groq qwen3.8-27b (reasoning off) · Sarvam bulbul:v3 (Kavya) · VPIO, AGC off.

## Provider shootout behind the switch (`scripts/latency_compare.py`)
| Stage | Candidate | p50 |
|---|---|---|
| LLM first spoken token | **Groq qwen3.8-27b** | **220 ms** |
| | Cerebras gpt-oss-120b (reasoning low) | 371 ms |
| | Cerebras qwen-3.8-27b | 519–673 ms |
| | Groq gpt-oss-120b / 20b | 788 / 957 ms |
| | Gemini 3.5 flash-lite | 4,045 ms |
| TTS first audio byte | Cartesia sonic-3.6 | 91 ms |
| | Sarvam bulbul:v3 | 206 ms |
| | Sarvam bulbul:v4-flash | 229 ms |
| STT (batch, Day 1 WAV) | **Sarvam saaras:v4 codemix** | 585 ms, `हाँ तो मतलब क्या error है ये?` ✅ |
| | Deepgram nova-3 multi | 733 ms ✅ |

## Live numbers
**2026-12-03 21:02** · 7 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 164 | 221 | 230 |
| turn detection | 3 | 2053 | 2831 |
| LLM inference | 133 | 284 | 324 |
| sentence aggregation | 43 | 55 | 55 |
| speech synthesis | 235 | 299 | 318 |
| **TOTAL** | **781** | **2931** | 3639 |

Smart Turn fallback stalls: 1/7 · without stalls: p50 778 ms, p95 1170 ms

**2026-12-03 21:07** · 1 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 126 | 126 | 126 |
| turn detection | 2 | 2 | 2 |
| LLM inference | 120 | 120 | 120 |
| sentence aggregation | 24 | 24 | 24 |
| speech synthesis | 253 | 253 | 253 |
| **TOTAL** | **727** | **727** | 727 |

Smart Turn fallback stalls: 0/1 · without stalls: p50 727 ms, p95 727 ms

**2026-12-03 21:12** · 6 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 155 | 227 | 241 |
| turn detection | 3 | 2128 | 2827 |
| LLM inference | 152 | 229 | 234 |
| sentence aggregation | 16 | 95 | 117 |
| speech synthesis | 229 | 300 | 322 |
| **TOTAL** | **857** | **2900** | 3550 |

Smart Turn fallback stalls: 1/6 · without stalls: p50 766 ms, p95 949 ms

## What happened
- **p50 total 4.7 s → ~0.78 s.** STT (~160 ms) and LLM (~135 ms) are now inside budget.
- **TTS leading silence:** Sarvam starts each reply with 118–292 ms of silence that the breakdown counts as "speaking". **Perceived p50 ≈ 0.78 + 0.20 (silence) + 0.05 (VPIO 100 ms tap) ≈ 1.03 s.**
- **Endpointing in both directions:** a lone `Hello.` stalled 3 s (INCOMPLETE). While counting, Smart Turn said COMPLETE mid-count, so the bot talked over the user.
- Barge-ins were **real user speech** (speech onset before bot start), not echo.
- Every barge-in makes Sarvam TTS reconnect its websocket (~180–240 ms).
