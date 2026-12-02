# Decisions

A lightweight ADR log. One entry per real choice. Status values: **Decided**, **Proposed** (waiting for OK), **Open** (decide by measuring), **Superseded**.
Each entry should be retellable in an interview: what we chose, what we didn't, and why.

| ID | Date | Decision | Status |
|---|---|---|---|
| D-001 | 2026-12-02 | Python 3.12 + uv | Decided |
| D-002 | 2026-12-02 | Pipecat for the realtime pipeline | Decided |
| D-003 | 2026-12-02 | Local audio, wired headphones + Mac mic, no AEC in v1 | Decided |
| D-004 | 2026-12-02 | Providers swappable via config | Decided |
| D-005 | 2026-12-02 | Fast LLM chosen by measured TTFT on free/cheap tiers | Open |
| D-006 | 2026-12-02 | Voice-depth phase moved before context/actions | Decided (folded into D-010) |
| D-007 | 2026-12-02 | Phase 3 context in Python (pyobjc) first, Swift later | Decided |
| D-008 | 2026-12-02 | Hinglish reply script (Roman vs Devanagari vs mixed) for TTS | Open |
| D-009 | 2026-12-02 | User voice recordings stay out of the public repo | Decided |
| D-010 | 2026-12-02 | 9-day sprint: ship v1 Dec 10, scope cut | Decided |
| D-011 | 2026-12-02 | No standalone labs: concept + key code, learn by testing the product | Decided |
| D-012 | 2026-12-02 | Echo: Apple VPIO AEC transport; text-level guard as optional backstop | Decided |

---

### D-001 · Python 3.12 + uv
- **Context:** the M4 Mac has Python 3.12, 3.13 and 3.14. The ML deps (onnxruntime, torch for Silero/Smart Turn, PyAudio) need prebuilt wheels.
- **Options:** 3.14 (newest, wheel gaps likely), 3.13, 3.12 (widest wheel coverage).
- **Why:** 3.12 gives the fewest build-from-source surprises. `uv` is fast and its lockfile makes setups reproducible.
- **Revisit when:** all deps ship 3.13+ wheels and there's a reason to upgrade.

### D-002 · Pipecat for the realtime pipeline
- **Options:** Pipecat (frame-based Python pipeline with VAD, turn, interruptions and many providers built in), LiveKit Agents (excellent, but it pushes toward WebRTC rooms and a server), or a fully hand-rolled asyncio pipeline.
- **Why:** Pipecat handles the parts that are hard to get right (interruptions, frame ordering, provider adapters), so effort goes into the parts that make this project stand out: Hinglish endpointing, latency and the benchmark. To make sure the user understands what it does **under the hood**, every core concept first gets a small from-scratch version in `labs/`.
- **Revisit when:** Pipecat hides something we need to control, e.g. custom turn logic or timing hooks.

### D-003 · Local audio transport, wired headphones, no AEC in v1
- **Why:** headphones mean the mic never hears the bot, so echo cancellation isn't needed yet. Wired avoids Bluetooth's 16 kHz HFP mic profile and ~150–250 ms of extra output latency.
- **Revisit when:** P5, when speaker use needs AEC (macOS voice-processing I/O or WebRTC AEC).

### D-004 · Providers swappable via config
- STT: Sarvam, Deepgram (+ Whisper local for the benchmark). TTS: Sarvam Bulbul, Cartesia. LLM: see D-005.
- **Why:** the benchmark needs apples-to-apples swaps, and an A/B in production becomes a config change.

### D-005 · Fast LLM chosen by measured TTFT (Open)
- **Candidates:** Groq, Cerebras (both run fast inference on free tiers), Gemini Flash (key already available).
- **Plan:** Day 3 TTFT shootout: ~20 Hinglish prompts per provider, from the same network, reporting p50/p95 TTFT, tokens/s and Hinglish quality. Pick the best p95 that also gives acceptable Hinglish. Free-tier limits change, so check them on the day.
- **Day 1 data:** Gemini free tier warm TTFT: 3.5-flash-lite 772 ms (in use for now), 3.1-flash-lite 1461 ms, 3.8-flash 3426 ms, 3.6-flash hung. None fits 300 ms, so the Groq key is now a priority.
- **Strong model:** Gemini (vision and agent planning). Decide in P3/P4.

### D-006 · Voice-depth phase moved before context/actions (Decided, see D-010)
- **Original order:** voice loop → context → actions → polish, with the benchmark in polish.
- **Proposed:** voice loop → **voice depth (benchmark, endpointing, barge-in tuning)** → context → actions → polish.
- **Why:** voice is 60% of the goal and the main hiring signal. The benchmark is publishable early ("Sarvam vs Deepgram vs Whisper on 150 Hinglish commands"), it builds an audience sooner, and it locks in the STT/TTS choice before the agent is built on top of it.

### D-007 · Context in Python (pyobjc) first (Decided)
- **Why:** all screen context can be read from Python today through pyobjc (NSWorkspace, AXUIElement, Quartz). That avoids building a Swift app and a websocket protocol in the middle of P3. The Swift app (P5) can take over AX and ScreenCaptureKit later through the same interface.
- **Trade-off:** macOS TCC permissions get granted to the terminal or Python binary for now, which is less clean than a signed app.

### D-008 · Hinglish reply script for TTS (Open)
- **Question:** should the LLM output Romanized Hinglish ("main abhi check karta hoon"), Devanagari for the Hindi words, or mixed script? TTS pronunciation and naturalness vary by provider and script.
- **Plan:** test on Day 4 (quick check) and Day 11 (TTS benchmark).

### D-009 · Voice recordings stay out of the public repo
- `bench/**/audio/` is gitignored. Transcripts, metrics and results get published. The user decides separately whether to publish audio.

### D-010 · 9-day sprint: ship v1 on Dec 10
- **Context:** the original ~35-session plan was too slow for the job hunt. New deadline: Wed Dec 10, with 2 X posts every day.
- **Kept (the hiring signal):** sub-1 s voice loop with a latency breakdown, barge-in, Hinglish endpointing, the STT benchmark, screen context, reliable computer-use tasks with evals.
- **Shrunk:** benchmark 150–200 → **100** commands, TTS bench → TTFB + script check only. Computer-use tasks 10 → **6** at ≥ 8/10. Context tested in 3 apps, not 5.
- **Wake word:** moved from stretch into Day 7 (user call). Porcupine's built-in "bumblebee" keyword makes it ~half a day.
- **Moved to stretch:** vision fallback tier, TTS naturalness A/B, simple memory.
- **Cut to post-ship:** Swift menu-bar pill UI, echo cancellation, full long-term memory.
- **Teaching:** crash lessons instead of full lessons. Standalone labs only for core voice concepts.
- **Rule:** when a day slips, cut stretch scope first. Never cut measurement.

### D-011 · No standalone labs
- **Context:** after the Day 1 audio labs, the user found that labs cost too much time and context for a 9-day sprint.
- **Decision:** each concept = a crash lesson + the 10–30 key lines from the real implementation. The user learns by testing the product. `labs/01_*` stays as-is (the round-trip numbers came from it).
- **Trade-off:** less from-scratch depth on some concepts. This is offset by explaining Pipecat's internals at the point where we use them.

### D-012 · Echo handling: Apple VPIO AEC; the text-level guard is a backstop (Decided)
- **Context:** C-003. The local PyAudio transport has no AEC, and Pipecat itself doesn't implement AEC. It relies on the client side of the transport (browser/mobile WebRTC stacks running AEC3, or OS voice processing). Pipecat's audio filters (Krisp, RNNoise, Koala, ai-coustics) are noise suppression, not echo cancellation.
- **Text-level guard (shipped):** phonetic overlap between the transcript and the bot's reply. It catches most echo, but it's slow (waits for STT, ~0.3–0.6 s) and fundamentally ambiguous: the user's "रुको" vs the bot's "रुके" → same skeleton.
- **Options:** (a) Apple Voice Processing I/O (FaceTime/Siri's AEC) via AVAudioEngine `setVoiceProcessingEnabled`, as a custom Pipecat transport through pyobjc, which later moves into the Swift app. (b) Pipecat SmallWebRTC transport + a browser page (Chrome AEC3). (c) WebRTC AEC3 Python bindings as an input filter, using the bot's output as the reference.
- **Decision:** (a), chosen by the user on Day 1. Built as `src/bumblebee/transports/vpio.py`: one AVAudioEngine, an input tap → 16 kHz resample → Pipecat, Pipecat output → AVAudioPlayerNode paced 60 ms ahead, and `player.stop()` on interruption. Ducking of other audio set to minimum. Known cost: 100 ms tap blocks (C-004).
