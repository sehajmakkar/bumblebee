# Dec 3 20:17 · VPIO live, Gemini collapses, Smart Turn stalls

**Setup:** Deepgram nova-3 `multi` · Gemini 3.5 flash-lite · Cartesia sonic-3.6 · **VPIO (AEC on, AGC on)**.

## Numbers
**2026-12-03 20:17** · 5 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 324 | 378 | 380 |
| turn detection | 2641 | 2747 | 2763 |
| LLM inference | 1248 | 5134 | 5956 |
| sentence aggregation | 134 | 1401 | 1706 |
| speech synthesis | 78 | 137 | 148 |
| **TOTAL** | **4710** | **8544** | 9361 |

Smart Turn fallback stalls: 4/5 · without stalls: p50 3445 ms, p95 3445 ms

## What happened
- **Echo: solved.** No self-interruption in any reply.
- **Garbled STT:** Hindi was transcribed as `حله و کحل نباید` (Persian) and `మరి మనం పేరు మీ` (Telugu). Ruled out by measurement: sample rate (48,052 frames/s vs 48 k declared), resampler (1 kHz tone in/out), channel choice. Lead suspect: VPIO AGC → **C-006**.
- **Smart Turn fallback in 4/5 turns** (INCOMPLETE until its 3 s timer).
- **Gemini free tier: 1.2 s p50, 5.9 s max TTFT**, 3–4× slower than the day before.
- Session end: Wi-Fi/DNS drop stalled the whole input chain → **C-007**.

## Actions taken
AGC off by default, input recorder (`BUMBLEBEE_DUMP_AUDIO`), provider latency shootout → switch providers (next file).
