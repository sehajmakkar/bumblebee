# Dec 4 00:45 · Cartesia run 2: first session with every turn under 1 s

**2026-12-04 00:45** · 7 turns · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b · TTS cartesia sonic-3.6/dev · vpio

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 154 | 342 | 367 |
| turn detection | 4 | 17 | 21 |
| LLM inference | 195 | 327 | 339 |
| sentence aggregation | 45 | 61 | 65 |
| speech synthesis | 126 | 144 | 145 |
| **TOTAL** | **730** | **943** | 995 |

Smart Turn fallback stalls: 0/7 · without stalls: p50 730 ms, p95 943 ms

## Per turn (ms)
| Time | You said (Sarvam STT) | Total | STT | LLM | TTS | Leading silence* |
|---|---|---|---|---|---|---|
| 00:45:42 | और भाई क्या हाल है? | 820 | 154 | 339 | 79 | 181 |
| 00:45:52 | यार ये PDF जो आ रही है इसको merge कर देगा दोनों को? | 995 | **367** | 300 | 78 | 114 |
| 00:46:03 | पर तू है कौन यार? ये तो बता तू कौन है? … | 685 | 151 | 186 | 126 | 123 |
| 00:46:18 | यार ये JavaScript में event loop क्या होता है? … | 818 | 284 | 132 | 145 | 128 |
| 00:46:32 | संदीप order मतलब? | 672 | 124 | 137 | 142 | 151 |
| 00:46:41 | इसमें micro macro task भी तो कुछ होता है। | 730 | 209 | 204 | 73 | 186 |
| 00:46:54 | चल ठीक है, ठीक है, मैं बाद में बात करता हूँ, okay. | 717 | 127 | 195 | 140 | 115 |

\*TTFA − TTFB from Pipecat's log. Median **128 ms** → **as heard ≈ 730 + 128 + ~50 ≈ 0.91 s p50**.

## Findings
1. **Best session so far:** every turn < 1 s logged (p50 730, p95 943). Meets the Phase 2 latency target (p50 < 1.0 s, p95 < 1.5 s) on logged numbers. As heard, p50 ≈ 0.91 s.
2. **Zero Smart Turn stalls in 7 turns**, including 3 questions ending in "?". Stalls are intermittent (0–30% per session), not gone, so the fix is still needed.
3. **New bug: reasoning text leaked into speech (C-009).** On the last turn Groq qwen streamed a draft answer, then a literal `</think>` tag, then the real answer. Pipecat sent all three to TTS: `achha theek hai, kabhi bhi feel karo…` → `</think>` → `ठीक है भाई, जब चाहो तब बोलना…`. So `reasoning_effort: none` doesn't fully stop qwen from thinking out loud. Fix: Groq `reasoning_format: "hidden"`, plus a stream filter that drops `<think>…</think>` as a backstop.
4. **Barge-in timing, first real data point:** at 00:45:59.863 the interruption fired and `Bot stopped speaking` came **2 ms** later on the pipeline side. Add the VAD start delay (0.2 s) and the tap block (≤ 0.1 s) → ≈ 0.2–0.3 s from your first sound to silence. Not yet measured end to end (Day 3 task).
5. **LLM/persona quality:**
   - Self-description copied from the prompt: `friendly English-speaking Indian engineer assistant`.
   - An invented word `सन्धित order`, which made you ask "संदीप order मतलब?".
   - `बैठका` (non-word).
   - Answers were technically good (event loop, microtasks vs macrotasks).
6. **C-008 (bot's saved reply truncated) not reproduced:** all 7 assistant entries in the history were complete. Cartesia logged `Emitting overflow word 'ठीक'` from its word-timestamp sequencer, so the truncation is probably timing-dependent. Still open.
7. A short noise during the bot's reply produced an **empty** transcript, which (correctly) didn't interrupt.
