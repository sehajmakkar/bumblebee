# Plan: 9-day sprint (Dec 2 → Dec 10, 2026)

**Ship date: Wed Dec 10.** Full-day sessions, with **2 X posts every day** (midday `/post`, evening `/wrap`).
Rule: each day ends with something you can **demo or measure**. When a day slips, cut a stretch item first and never cut measurement. Scope cuts are listed in D-010.

## Status (Day 4, Fri Dec 5, in progress)
| Day | Build tasks | Routine (devlog · concept notes · 2 posts) | Notes |
|---|---|---|---|
| 1 · Dec 2 | ✅ 4/4 | ✅ devlog · 📝 notes 01–06 + 19 (your words pending) · ✅ 2 post drafts | voice loop landed a day early |
| 2 · Dec 3 | ✅ 4/4 (D-008 mixed script + persona v2 done in Dec 4 catch-up) | ✅ devlog · ✅ 2 post drafts · notes: 04–06 + 19 already written | most of the day went to unplanned AEC (VPIO) |
| 3 · Dec 4 | ✅ 6/6, Phase 1 exit passed | ✅ devlog · 📝 notes 07–09 (your words pending) · 🟡 evening post only (midday skipped) | **p50 0.64 s** (Groq) · barge-in **5 ms** VAD→silence · 0 silent turns |
| 4 · Dec 5 | 🟡 STT bench code ✅ (capture, normalizer + metrics, runner, blind review; clips + refs pending, D-023); pulled forward from Day 5: history fix (C-015 ✅), persona v5, backchannel filter (D-020), filler hold (D-021), script filter (D-022). **Needs a live test** | – | **p50 0.68 s / p95 0.76 s** (Groq, 15 turns) · 0/15 collapsed or Roman after the fix |

**Done beyond plan:** Apple VPIO echo cancellation (D-012), phonetic echo guard, provider factory (3 STT/LLM/TTS swaps), LLM/TTS/STT shootouts, per-session report, analysis records, Mermaid architecture.
**Debt to clear:** your own words for concept notes 01–09 + 19.
**Open from live runs (for Day 5):** ~~backchannels interrupt via the transcript~~ built (D-020), ~~"और" alone ends a turn~~ built (D-021), ~~other scripts leak into replies~~ built (D-022): all three untested live; a transcript-ended turn cut in while the user kept talking (02:10); occasional Groq TTFT spikes (3–5 s); Groq free-tier limits (C-012). ~~Interrupted-reply fragments pollute the history~~ fixed Day 4 (C-015).

| Day | Date | Theme | Midday post hook | Evening post hook |
|---|---|---|---|---|
| 1 | Tue Dec 2 | Audio basics + first voice loop | measured mic→speaker latency | first spoken Hinglish conversation |
| 2 | Wed Dec 3 | Provider swaps + shootouts | LLM TTFT shootout numbers | Sarvam vs Cartesia TTS TTFB |
| 3 | Thu Dec 4 | Measure + interrupt | per-turn latency breakdown | barge-in demo with ms |
| 4 | Fri Dec 5 | Hinglish STT benchmark | 100-command dataset recorded | Sarvam vs Deepgram vs Whisper table |
| 5 | Sat Dec 6 | Endpointing + latency trims | filler cut-off rate before/after | V2V p50 under 1 s |
| 6 | Sun Dec 7 | Screen context | "yeh error kya hai?" demo | context snapshot cost in ms |
| 7 | Mon Dec 8 | Actions I + wake word | first verbal-confirm action | "Bumblebee" wake → task, hands-free |
| 8 | Tue Dec 9 | Actions II + evals | browser task via CDP | eval success table |
| 9 | Wed Dec 10 | Ship | benchmark write-up | demo video + final numbers |

---

## Phase 1 · Voice loop (Days 1–3)
**Done when:** hotkey → Hinglish talk → Hinglish reply, streaming end to end. Every turn is logged with its stage breakdown. p50 V2V ≤ 1.2 s over ≥ 20 turns. Barge-in works 10/10.

- [x] **Day 1 · Dec 2**: *Concepts:* audio basics, asyncio, websockets + streaming STT (partial/final)
  - [x] Scaffold: `uv` project, Python 3.12, portaudio, deps, `scripts/check_keys.py` (pass/fail only)
  - [x] Audio labs (`labs/01_*`): PCM byte math, mic startup cost, measured round trip (18 ms low / 72 ms high buffers)
  - [x] Lessons: asyncio, websockets + streaming STT (concept + key code, no labs, D-011)
  - [x] Lessons: LLM streaming, TTS, Pipecat frames → **first Pipecat voice loop** (Deepgram → Gemini Flash → Cartesia), talking Hinglish
- [x] **Day 2 · Dec 3**: *Concepts:* config-driven provider swaps, Hinglish prompt design
  - [x] TTFT shootout: Groq vs Cerebras vs Gemini Flash → **Groq qwen3.8-27b, 220 ms** (D-005)
  - [x] Sarvam STT + Bulbul TTS wired in, swappable via config. TTS shootout on first audible sound → **Cartesia Dev default** (D-014)
  - [x] Roman vs Devanagari check for TTS input (D-008) → **mixed script** (TTS → STT round trip: 98%)
  - [x] Hinglish persona prompt v2 + `scripts/persona_check.py`: rule pass rate **60% → 100%**
- [x] **Day 3 · Dec 4**: *Concepts:* measuring latency honestly (p50/p95), VAD + turn detection, barge-in + cancellation
  - [x] Metrics observer → `logs/turns.jsonl` (+ providers per turn), `scripts/latency_report.py` (p50/p95 per stage, per session)
  - [x] Silero VAD + Smart Turn, interruptions on (with echo cancellation)
  - [x] Barge-in latency measured (VAD start → output silence): **5/5 at 2–5 ms**, ≈255 ms from first sound; 11/11 interruptions across Dec 4 runs stopped the bot
  - [x] Endpointing fix: Smart Turn fallback 3 s → 1.5 s + end turn on a final transcript ending in `?`/`।`/`.` (not a filler) after 0.25 s (D-015)
  - [x] Persona v2 (done in Day 2 catch-up)
  - [x] Warm up Groq at startup (first-call TTFT 253 → 155 ms) · [x] fix C-009 (`</think>` spoken) · [x] C-008 (saved reply truncated): not reproduced in the later Dec 4 runs, watching
  - [x] Global hotkey ⌃⌥Space: mic mute/unmute (no audio to STT while muted), interrupts the bot on mute, chime, starts muted, falls back to always-on without Input Monitoring
  - [x] Phase 1 exit check: 27 answered turns on Dec 4, p50 0.64 s (Groq) / 0.92 s (Cerebras), all ≤ 1.2 s · barge-in 11/11 · every turn logged ([analysis](analysis/2026-12-04-bargein-live.md))

## Phase 2 · Voice depth (Days 4–5): the differentiator
**Done when:** 100 Hinglish commands × 3 STT benchmarked (WER, CER, code-switch errors, latency). Filler false-cutoff ≤ 5% on the eval set. Backchannels ("haan", "hmm") don't interrupt. Barge-in p50 ≤ 200 ms. **V2V p50 < 1.0 s, p95 < 1.5 s.**

- [ ] **Day 4 · Dec 5**: *Concepts:* WER/CER + Hinglish normalization + code-switch errors, how Whisper works, and why code-switching is hard
  - [x] ~~100-command set + recorder~~ replaced by capture during normal use (D-023); clips pending
  - [x] Normalizer + metrics (`stt_metrics.py`); references via blind review (`run.py review`)
  - [x] STT bench runner: Sarvam, Deepgram, Whisper (mlx, local) → results table (numbers pending clips)
- [ ] **Day 5 · Dec 6**: *Concept:* endpointing (silence vs semantic vs prosody), and the latency/cut-off trade-off
  - [ ] Endpointing eval set: 30 filler-pause clips + 30 complete turns, with a false-cutoff vs delay curve
  - [x] Hinglish filler-aware turn logic + backchannel filter (built Day 4, D-020/D-021; live test pending)
  - [ ] Latency trims (pre-warmed connections, first-clause chunking), re-measure V2V. Phase 2 exit

## Phase 3 · Context (Day 6)
**Done when:** a snapshot (app, window title, selection, compact AX tree, on-demand screenshot) is built off the critical path. "yeh error kya hai?" works in Terminal, VS Code and Chrome. Non-vision V2V is still < 1.0 s p50.

- [ ] **Day 6 · Dec 7**: *Concepts:* macOS Accessibility API + TCC, screenshots + vision models
  - [ ] pyobjc context reader + screenshot, prefetched on speech start
  - [ ] Route to the vision model only when the question needs the screen. 3-app test

## Phase 4 · Actions (Days 7–8)
**Done when:** 6 tasks each succeed ≥ 8/10 eval runs, 100% of consequential actions are verbally confirmed (tested), ask-the-human works, the kill switch works, and every action is logged.

- [ ] **Day 7 · Dec 8**: *Concepts:* tool calling + agent loops (observe → act → verify), risk gating, wake word / keyword spotting (FAR/FRR)
  - [ ] Executor: risk classes, verbal-confirm gate, kill switch, `logs/actions.jsonl`
  - [ ] Tier 1 native/AppleScript tasks 1–4. Tier 2 AX typing/clicking
  - [ ] Wake word "bumblebee" (built-in Porcupine keyword, ~half a day): always-on listener → starts a session. Hotkey stays as a fallback. Measure false accepts over 1 hour of normal use and the miss rate over 20 tries
- [ ] **Day 8 · Dec 9**: *Concepts:* CDP/Playwright, evals (success rate, flakiness)
  - [ ] Tier 3 browser (task 6), ask-human-when-stuck
  - [ ] Eval harness (YAML tasks + success checks, 10 runs each), then harden

**The 6 tasks:**
1. Open or switch app: "VS Code kholo" (T1)
2. Media + volume control (T1)
3. Reminder from a Hinglish date: "kal shaam 5 baje yaad dilana" (T1)
4. Web search / open a site in Chrome (T1)
5. Explain the on-screen error and type the fix command into the terminal (context + T2)
6. Draft a Slack/Gmail message, **send only after verbal confirm** (T2/T3, consequential)

## Ship (Day 9 · Dec 10)
- [ ] Benchmark + latency write-up (blog/X thread) with real tables
- [ ] README: architecture, numbers, how to run
- [ ] 2–3 min demo video: Hinglish chat, interrupt, filler pause, screen explain, confirmed action
- [ ] Revise concept notes as interview prep

## Stretch (only if a day finishes early)
- Vision fallback tier (screenshot → grounding → click)
- TTS naturalness blind A/B
- Simple long-term memory (session summaries in SQLite)

## Cut from v1 (post-ship backlog)
Swift menu-bar pill UI, echo cancellation for speaker mode, full long-term memory, 10-task eval suite.
