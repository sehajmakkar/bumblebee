# Day 1 · 2026-12-02 · Audio basics + first voice loop

## Plan
- Concepts: 01 audio basics, 02 asyncio, 03 websockets + streaming STT, 04 LLM streaming, 05 TTS, 06 Pipecat frames
- Tasks:
  - [x] T1 Scaffold + key check *(done when: `uv run python scripts/check_keys.py` prints PASS/FAIL per provider)*
  - [x] T2 `labs/01_pcm.py` + `labs/01_roundtrip.py` *(PCM math, dBFS, round-trip latency measured)*
  - [ ] T3 Lessons 02–03: asyncio, websockets + streaming STT *(concept + key code)*
  - [ ] T4 Lessons 04–06 → first Pipecat voice loop *(done when: you talk Hinglish, it replies out loud)*
- Midday post hook (`/post`): measured mic→speaker round-trip latency
- Evening post hook (`/wrap`): first spoken Hinglish conversation

## Built
- uv project (Python 3.12), `scripts/check_keys.py`: Deepgram, Sarvam, Cartesia, Gemini PASS
- **Bumblebee v0** (`uv run bumblebee`): Pipecat 1.17, mic → Deepgram nova-3 multi → Gemini 3.5 flash-lite → Cartesia sonic-3.6 (Hindi voice) → speaker. Silero VAD + Smart Turn v3, interruptions, per-turn latency breakdown → `logs/turns.jsonl`

## Learned
- PCM byte math checks out: 3 s × 16 kHz × 2 B = 96,000 B. WAV adds exactly a 44-byte header (96,044)
- A freshly opened mic gives ~11 ms of *exact* zeros (real silence is never exactly 0), so keep the mic stream always open
- Real round trip is ~2.6× what the driver reports. Buffer size alone costs ~55 ms
- Natural pauses inside one Hinglish sentence reach 120–180 ms, so naive silence endpointing is risky

## Broke
- Pipecat install: our loguru/numpy floors conflicted with Pipecat, then PyAudio needed `brew install portaudio`
- First live run: bot heard itself through the earphones → interrupted itself → answered its own echo in a loop. Echo guard added (C-003)
- `gemini-3.6-flash` never responded (15 s timeout); free-tier Gemini TTFT is 2.5× our 300 ms budget (C-002)
- Round-trip lab gave −49 / 662 ms: false peaks from a weak echo + handling noise → normalized cross-correlation (C-001)

## Numbers
| Metric | Value | How measured |
|---|---|---|
| Mic stream startup (exact-zero samples) | 173 samples = 10.8 ms | `labs/01_pcm.py` WAV, first non-zero sample index |
| Headset mic noise floor / speech level | −54.6 / −25 to −32 dBFS (peak −0.2) | 20 ms RMS chunks, 10th pct = floor |
| Longest pause inside one spoken sentence | 180 ms (9 × 20 ms chunks) | chunks below −45 dBFS between speech |
| Round trip, headset, low buffers | 18.1 ms (PortAudio claims 7.0) | chirp + normalized cross-correlation, 6/6 chirps, saved WAV |
| Round trip, headset, high buffers | 72.2 ms (PortAudio claims 25.6) | same, 6/6 chirps |
| Deepgram nova-3 multi on my Hinglish WAV | `हां, तो मतलब क्या error है यह?` (correct, mixed script) | batch HTTP, 2.3 s cold |
| Gemini warm TTFT (median of 4) | 3.5-flash-lite 772 ms · 3.1-flash-lite 1461 ms · 3.8-flash 3426 ms · 3.6-flash no response | raw SSE stream, kept-alive connection, free tier |
| Cartesia sonic-3.6 TTFB (Hindi) | cold 352 ms → warm 86–124 ms | `/tts/bytes` stream, kept-alive connection |
| First live turns, V2V to audio handed to the speaker | 1.116 s, 1.027 s | `UserBotLatencyObserver` breakdown: 200 VAD wait + ~220 STT + ~450 LLM + 70–140 sentence aggregation + ~80 TTS |
| Cold HTTPS request (key check) | 558–1236 ms | `httpx` `elapsed`, one request per provider, new connection each (DNS+TCP+TLS+server) |

## Next
-
