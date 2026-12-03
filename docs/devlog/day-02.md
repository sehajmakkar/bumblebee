# Day 2 · 2026-12-03 · Echo cancellation live, then a provider rebuild

## Plan
- Concepts: config-driven provider swaps, Hinglish prompt design (+ unplanned: echo cancellation in production)
- Tasks:
  - [x] TTFT shootout: Groq vs Cerebras vs Gemini → **Groq qwen3.8-27b** (D-005)
  - [x] Sarvam STT + TTS wired in, swappable via config; TTS compared on first *audible* sound
  - [x] Roman vs Devanagari check for TTS (D-008) → **mixed script** *(done in the Dec 4 catch-up)*
  - [x] Persona v2 *(done in the Dec 4 catch-up: rule pass rate 60% → 100%)*
- Midday post hook: LLM TTFT shootout numbers
- Evening post hook: p50 4.7 s → 0.78 s after the provider switch

## Built
- **VPIO fix:** engine start failed with −10875; enabling voice processing before the mixer existed broke the output unit. Create `mainMixerNode` first, plus a self-test with fallback to PyAudio + echo guard (C-005)
- **First live run with Apple echo cancellation:** the bot no longer interrupts itself
- AGC switch (off by default) and `BUMBLEBEE_DUMP_AUDIO=1` recorder to hear exactly what STT hears (C-006)
- `src/bumblebee/providers.py`: STT `sarvam|deepgram`, LLM `groq|cerebras|google`, TTS `sarvam|cartesia`, all 12 combos build
- `scripts/latency_compare.py`: LLM first spoken token, TTS first byte/first audible, STT batch on my own WAV
- **New default stack:** Sarvam saaras:v4 codemix → Groq qwen3.8-27b (reasoning off) → Sarvam bulbul TTS

## Learned
- Echo cancellation only works where playback and capture share one engine: the OS (VPIO) or the browser (WebRTC AEC3). Pipecat itself has none
- "It starts" ≠ "it works": rule out each stage by measuring the signal (rate, pitch, level), not by guessing
- For voice, measure **time to the first spoken token**: reasoning models can spend all their tokens thinking (Cerebras qwen without `none` never spoke)
- Free tiers aren't latency-stable: Gemini flash-lite went 0.77 s → 4.0 s p50 in a day
- A network stage blocking the pipeline stalls local audio too (C-007)

## Broke
- VPIO −10875 on start → init order (C-005)
- Garbled STT on the VPIO path (`حله و کحل نباید`, Telugu) + Smart Turn stalls; ruled out sample rate (48,052 frames/s), resampler (1 kHz tone exact), channel (C-006); AGC turned off
- Wi-Fi/DNS drop froze the input chain; Ctrl+C took 30 s (C-007)
- Cerebras gpt-oss-120b hit its requests-per-minute cap until runs were paced

## Numbers
| Metric | Value | How measured |
|---|---|---|
| LLM first spoken token p50 | **Groq qwen3.8 220 ms** · Cerebras gpt-oss 371 · Cerebras qwen 519–673 · Groq gpt-oss 788 / 957 · Gemini flash-lite **4,045** | `latency_compare.py llm`, warm, 5 prompts |
| STT batch (my Day 1 WAV) | Sarvam codemix 585 ms ✓ · Deepgram 733 ms ✓ · Sarvam transcribe 458 ms (wrote `एरर`) | `latency_compare.py stt` |
| TTS first byte p50 | Cartesia 91 · Sarvam v3 206 · v4-flash 229 ms | `latency_compare.py tts` |
| Session p50 V2V, old stack (20:17) | **4.71 s** (p95 8.54 s; Smart Turn stalls 4/5) | `latency_report.py` |
| Session p50 V2V, new stack (21:02–21:12) | **0.78 s** (p95 ~2.9 s from stalls; 0.77 s without) | `latency_report.py` |
| VPIO tap block | 100 ms (4,800 frames) whatever is requested | tap probe (C-004) |

## Next
- Hear the bot as the user does: TTS leading silence (~140 ms) is hidden in "bot started speaking" (→ Day 3)
- Smart Turn stalls on Hindi questions; barge-in timing; hotkey (→ Day 3)
