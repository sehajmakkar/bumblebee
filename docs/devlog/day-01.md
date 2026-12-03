# Day 1 · 2026-12-02 · Audio basics + first voice loop

## Plan
- Concepts: 01 audio basics, 02 asyncio, 03 websockets + streaming STT, 04 LLM streaming, 05 TTS, 06 Pipecat frames
- Tasks:
  - [x] T1 Scaffold + key check *(done when: `uv run python scripts/check_keys.py` prints PASS/FAIL per provider)*
  - [x] T2 `labs/01_pcm.py` + `labs/01_roundtrip.py` *(PCM math, dBFS, round-trip latency measured)*
  - [x] T3 Lessons 02–03: asyncio, websockets + streaming STT *(concept + key code)*
  - [x] T4 Lessons 04–06 → first Pipecat voice loop *(done when: you talk Hinglish, it replies out loud)*
- Midday post hook (`/post`): measured mic→speaker round-trip latency
- Evening post hook (`/wrap`): first spoken Hinglish conversation

## Built
- uv project (Python 3.12), `scripts/check_keys.py`: Deepgram, Sarvam, Cartesia, Gemini PASS
- **Bumblebee v0** (`uv run bumblebee`): Pipecat 1.17, mic → Deepgram nova-3 multi → Gemini 3.5 flash-lite → Cartesia sonic-3.6 (Hindi voice) → speaker. Silero VAD + Smart Turn v3, interruptions, per-turn latency breakdown → `logs/turns.jsonl`
- **Echo defence, three rounds in one night:** (1) text-level echo guard (bot's own words can't start a turn), (2) phonetic consonant-skeleton matching so Roman `bilkul` = Devanagari `बिल्कुल`, (3) **Apple VPIO transport**: one AVAudioEngine owns mic and speaker so macOS cancels the echo (built at the end of Day 1, first ran Day 2)
- Repo public on GitHub, 5 logical commits pushed; `docs/` (plan, decisions D-001…D-012, challenges C-001…C-004)

## Learned
- PCM byte math checks out: 3 s × 16 kHz × 2 B = 96,000 B. WAV adds exactly a 44-byte header (96,044)
- A freshly opened mic gives ~11 ms of *exact* zeros (real silence is never exactly 0), so keep the mic stream always open
- Real round trip is ~2.6× what the driver reports. Buffer size alone costs ~55 ms
- Natural pauses inside one Hinglish sentence reach 120–180 ms, so naive silence endpointing is risky
- Streaming beats batch because the work happens *while* you talk: at speech end only ~100–300 ms of finalisation is left
- Echo is solved at the **signal level (AEC with the playback reference)**, not with text tricks. WebRTC "has AEC" only because the browser's audio engine owns both playback and capture
- Pipecat's assistant aggregator stores only what was *actually spoken*, so after a barge-in the LLM doesn't "remember" words you never heard

## Broke
- Pipecat install: our loguru/numpy floors conflicted with Pipecat, then PyAudio needed `brew install portaudio`
- First live run: bot heard itself through the earphones → interrupted itself → answered its own echo in a loop. Echo guard added (C-003)
- Echo guard round 2: 6 of 8 barge-ins were still echo. The LLM wrote Roman Hinglish but STT heard the echo in Devanagari, so text overlap read 0% → phonetic matching (still can't tell `रुको` from `रुके` → real AEC)
- AVAudioEngine taps deliver 100 ms blocks whatever you ask for, and `AVAudioSinkNode` segfaults in pyobjc (C-004)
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
| First clean session (04:18, 4 turns) | p50 **0.94 s**, p95 1.10 s | `scripts/latency_report.py` (re-run later from `turns.jsonl`) |
| Cold HTTPS request (key check) | 558–1236 ms | `httpx` `elapsed`, one request per provider, new connection each (DNS+TCP+TLS+server) |

## Next
- Run the VPIO transport live and check echo is gone (→ Day 2: it worked, after an init-order fix, C-005)
- Gemini is the slowest stage (~0.45 s, and its free tier is unreliable) → LLM speed comparison (→ Day 2: Groq qwen, 220 ms)
- Swap in Sarvam STT/TTS behind config (→ Day 2)
