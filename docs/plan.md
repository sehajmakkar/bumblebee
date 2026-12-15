# Plan

**No fixed ship date any more (D-038, Dec 10).** We build for the better product: an agent on the Mac, one key away, that can do *anything* you ask, not a menu of hand-built features. We publish when the evals pass, not by a date. Measurement is still never cut.

## Roadmap v2 (from Dec 10)

```mermaid
flowchart LR
    m0["M0 · Close v1 loose ends"] --> m1["M1 · General agent lane<br/>do_task(goal)"]
    m1 --> m2["M2 · Visual app<br/>live transcript · agent activity"]
    m1 --> m3["M3 · Computer-use depth<br/>AX · CDP · ask-human"]
    m2 --> m4["M4 · Hands-free<br/>wake word"]
    m3 --> m5["M5 · Memory"]
    m2 --> m6["M6 · Mac app<br/>Bumblebee.app · keys · onboarding"]
    m4 --> m7["M7 · Proof + public launch"]
    m5 --> m7
    m6 --> m7
```

Two lanes, one confirm gate: the **fast lane** (typed tools, < 1 s) stays for the common actions; the **agent lane** (a background coding agent in a sandbox) handles everything else. Consequential steps in either lane go through the same spoken yes/no.

| # | Milestone | What gets built | Done when (the number it produces) |
|---|---|---|---|
| M0 | Close v1 loose ends | live test of `merge_pdfs`; C-035 (vision on "screenshot"); shorter trash file-name lines; tool turns missing from `turns.jsonl`; C-034 decision (Groq paid tier or token diet) | merge works live; tool-turn V2V p50/p95 on Groq only, no Cerebras answers |
| M1 | **General agent lane** 🟡 built, eval 31/32, jobs run in parallel (D-041), live voice re-test pending | crash lesson first; `do_task(goal)` tool; background agent (brain: Gemini `gemini-3.8-flash`, our own loop, D-038); macOS sandbox (writes only to a scratch dir and next to chosen files, originals read-only); permission hook → `ConfirmGate`; kill switch kills the process; every step to `logs/actions.jsonl`; **"anything" eval set** of ~15 goals (compress a PDF, LinkedIn draft into Notes, resize images, convert a file, rename a batch…) run against test files | ≥ 12/15 goals done; 0 unconfirmed consequential steps; kill switch < 1 s; time-to-done p50/p95 per goal |
| M2 | **Visual app** | one **event stream** out of the Python core (Pipecat 1.17 ships the RTVI protocol: `user-transcription`, `bot-output`, `llm-function-call-*`, `ui-job-group`…) over a local WebSocket, plus our own task events. A floating window (top-right, never steals focus): live waveform, **your words as you speak**, the reply text, an **agent activity feed** (each step, the script it wrote, files touched, result), a **confirm card** ("भेज दूँ?" with yes/no as a backup to voice), a stop button. Agent cursor ring on screen for click actions (D-033). Terminal logs stay for debugging | first transcript word on screen ≤ 100 ms after STT emits it; V2V p50/p95 unchanged with the window open; you can watch a whole `do_task` run step by step |
| M3 | Computer-use depth | Tier 2 Accessibility clicking/typing (task 5: circle the error → explain → type the fix); browser CDP (task 6: draft and send only after a spoken yes, test account only); ask the human when stuck; vision click as the last tier | the 6 original tasks each ≥ 8/10 in the eval harness |
| M4 | Hands-free | "bumblebee" wake word (Porcupine, or openWakeWord if the licence doesn't fit distribution), hotkey kept as fallback | false accepts per hour of normal use + miss rate over 20 tries |
| M5 | Memory | preferences, people/contacts, recent files and tasks ("woh PDF" means the one from earlier), session summaries | recall eval: right referent on ≥ 8/10 follow-ups |
| M6 | **Installable app** (D-039) | **A real Mac app, free:** `Bumblebee.app` (Python core + deps bundled, built in GitHub Actions, signed with a free self-signed certificate) in `/Applications`, with a menu-bar icon, the floating window, launch at login, and its own permissions. Two ways to get it: download the zip and click **Open Anyway** once, or paste one install line that puts the app in Applications with no warning. After that, no terminal. Onboarding (permissions, keys, mic check), keys in Keychain. Ship only runtime deps (torch/mlx come from `mlx-whisper`, benchmark-only). **Later, on demand:** Developer ID signing + notarization ($99/yr) removes the one-time warning | fresh Mac → first spoken reply in < 5 min; app size measured; permissions survive an update |
| M7 | Proof + public launch | eval results for both lanes; STT benchmark scored (Sarvam vs Deepgram vs Whisper); latency + barge-in write-up; README with numbers; demo video built around "ask it anything", recorded from the visual app | published when M1 and M3 evals pass and M6 installs clean |
**Kept from the sprint:** the five measured things in CLAUDE.md, learning mode (crash lesson → concept note before each new concept), analysis records, decisions and challenges logs.
**Open choices:** C-034 Groq tier (paid or a token diet).

## How users get it (D-039, proposed)

Users get a **normal Mac app**: `Bumblebee.app` in Applications, a menu-bar icon, the floating window, launch at login. The terminal is only for contributors.

```mermaid
flowchart LR
    ci["GitHub Actions<br/>build + self-signed cert"] --> rel["GitHub Releases<br/>Bumblebee.zip"]
    rel -->|"A · browser download<br/>Open Anyway once"| app["/Applications/Bumblebee.app<br/>menu bar · window · own permissions"]
    rel -->|"B · one install line<br/>no warning"| app
    app --> local["On device<br/>VPIO · VAD · Smart Turn · wake word · AX/AppleScript"]
    app -->|"user's own keys<br/>(Keychain)"| apis["Cloud APIs<br/>Sarvam · Groq · Cartesia · agent brain"]
    rel -.->|"later · $99/yr"| dmg["Notarized DMG<br/>no warning at all"]
```

| Way | What the user does | Warning | Cost |
|---|---|---|---|
| **A · Download the zip** | download from the site / GitHub, drag to Applications, open, System Settings → Privacy & Security → **Open Anyway** (once; macOS 15 removed the right-click → Open shortcut) | once, "unidentified developer" | free |
| **B · One install line** | paste `curl -LsSf https://…/install.sh \| sh` in Terminal once; it downloads the same zip into Applications and opens it. Files fetched by curl aren't quarantined, so Gatekeeper doesn't ask | none | free |
| Run from source | `git clone`, `uv sync`, `uv run bumblebee` | none | free (contributors) |
| Notarized DMG | double-click | none | $99/yr, only on demand |

- **The app is built in CI:** the Python core and its runtime deps are bundled into `Bumblebee.app` (PyInstaller or Briefcase, to be chosen), with a `pyobjc` menu-bar item (`NSStatusItem`) and window (`NSPanel`). No Swift needed.
- **Permissions belong to Bumblebee, not the terminal.** The app is signed with a free **self-signed certificate** kept in CI, so macOS recognises it as the same app after each update and its permissions survive. (An ad-hoc signed app looks new after every update and loses them.)
- **Trust:** both free ways skip Apple's malware scan, so the code being open, the build being reproducible in public CI, and a checksum on each release are what users rely on.
- **Keys and models:** on-device for VAD, turn detection, echo cancellation, wake word and app control; users bring their own API keys (Keychain). Our keys are **never** shipped in the app. A hosted relay (sign-in, metering) and an offline mode with local models come only on demand, offline only after it passes our STT benchmark.
- **Not the Mac App Store:** its sandbox blocks controlling other apps, which is the whole product.

---

# History: 9-day sprint (Dec 2 → Dec 10, 2026)

The original plan, kept as the record of what was built when. Superseded by Roadmap v2 above.

## Status (Day 7, Mon Dec 8, scope updated by D-028)
| Day | Build tasks | Routine (devlog · concept notes · 2 posts) | Notes |
|---|---|---|---|
| 1 · Dec 2 | ✅ 4/4 | ✅ devlog · 📝 notes 01–06 + 19 (your words pending) · ✅ 2 post drafts | voice loop landed a day early |
| 2 · Dec 3 | ✅ 4/4 (D-008 mixed script + persona v2 done in Dec 4 catch-up) | ✅ devlog · ✅ 2 post drafts · notes: 04–06 + 19 already written | most of the day went to unplanned AEC (VPIO) |
| 3 · Dec 4 | ✅ 6/6, Phase 1 exit passed | ✅ devlog · 📝 notes 07–09 (your words pending) · 🟡 evening post only (midday skipped) | **p50 0.64 s** (Groq) · barge-in **5 ms** VAD→silence · 0 silent turns |
| 4 · Dec 5 | ✅ STT bench code (capture, normalizer + metrics, runner, blind review, D-023); history fix (C-015), backchannel filter (D-020), filler hold (D-021), script filter (D-022), rate-limit fallback (D-024). 🟡 10 clips transcribed × 3, review + score pending | ❌ devlog · 📝 notes 10–11 · ❌ posts | **p50 0.68 s / p95 0.76 s** (Groq, 15 turns) |
| 5 · Dec 6 | ✅ targeted endpointing waits (D-025) + retune, pause-then-decide barge-in (D-026), "Arrow" spiral fix (C-018), markdown strip, `_prev` crash fix (C-019), README, waitlist site. **Voice layer declared done** | 🟡 devlog (plan only) · 📝 notes 12, 09 update · 🟡 launch post drafts | **p50 0.68 s** · audible cut-offs **13% → 6%** · loud "हाँ" resumes · p95 after the retune unmeasured |
| 6 · Dec 7 | 🟡 screen context built (D-027: AX snapshot, prefetch, router, `<screen>` block), verified live in Terminal and the Claude app (C-020, C-021) | 📝 note 13 | – |
| 7 · Dec 8 | ✅ vision (D-029: Groq qwen eye, Gemini on 429, conditional filler), window under the pointer + descriptions kept per window (D-030, C-022–C-024). 🟡 pointer gestures built (D-031), live eval pending. ❌ executor, tasks, wake word | 📝 note 14 · ❌ devlog · ❌ posts | text turns **p50 0.80 s / p95 1.29 s** (05:01, Groq 429s); first vision turn **1.46 s** |

**Done beyond plan:** Apple VPIO echo cancellation (D-012), phonetic echo guard, provider factory (3 STT/LLM/TTS swaps), LLM/TTS/STT shootouts, per-session report, analysis records, Mermaid architecture, cut-off meter, waitlist site.
**Debt to clear:** your own words for concept notes 01–13 + 19; Day 4 devlog; Day 5 devlog body.
**Deferred to Day 9 (by choice):** STT review + score, endpointing eval set (30 + 30 clips), p95 check after the retune.

| Day | Date | Theme | Midday post hook | Evening post hook |
|---|---|---|---|---|
| 1 | Tue Dec 2 | Audio basics + first voice loop | measured mic→speaker latency | first spoken Hinglish conversation |
| 2 | Wed Dec 3 | Provider swaps + shootouts | LLM TTFT shootout numbers | Sarvam vs Cartesia TTS TTFB |
| 3 | Thu Dec 4 | Measure + interrupt | per-turn latency breakdown | barge-in demo with ms |
| 4 | Fri Dec 5 | Hinglish STT benchmark | 100-command dataset recorded | Sarvam vs Deepgram vs Whisper table |
| 5 | Sat Dec 6 | Endpointing + latency trims | filler cut-off rate before/after | V2V p50 under 1 s |
| 6 | Sun Dec 7 | Screen context + pointing | "yeh error kya hai?" demo + snapshot cost in ms | circle a function → it explains *that* function |
| 7 | Mon Dec 8 | Actions I + wake word | point at 2 PDFs → "merge karo" → merged.pdf | "Bumblebee" wake → task, hands-free |
| 8 | Tue Dec 9 | Actions II + evals | confirmed send ("bhej doon?" → haan) | eval success table, 6 tasks × 10 runs |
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

## Phase 3 · Context + pointing (Day 6)
**Done when:** a snapshot (app, window title, selection, compact AX tree, on-demand screenshot) is built off the critical path. "yeh error kya hai?" works in Terminal, VS Code and Chrome. Non-vision V2V is still < 1.0 s p50. **Pointing (D-028):** circling or resting the cursor on something while saying "ye / isko / in dono" resolves to the right target ≥ 8/10 in Terminal, Chrome and Finder; text pointing adds ≤ 50 ms p50; every gesture is logged.

- [ ] **Day 6 · Dec 7**: *Concepts:* macOS Accessibility API + TCC (13, written), screenshots + vision models (14), pointer gestures: cursor tracking, circle/dwell detection, AX hit-testing (15)
  - [x] pyobjc context reader, prefetched on speech start, word router, `<screen>` block (D-027)
  - [x] Grant Accessibility, probe 3 apps, live "यह error क्या है?" test, record the analysis (`logs/context.jsonl`) (Terminal + Claude app; VS Code not tried)
  - [x] Vision (D-029/D-030): window under the pointer → Groq qwen, Gemini on 429, only for visual questions or apps with no readable text; filler line "एक सेकंड, देखता हूँ" while it looks
  - [x] Pointer gestures (D-031, built Dec 8; live eval ≥ 8/10 per app pending): cursor tracker (30 Hz, last 10 s, no permission) → gesture reader (circle bbox, dwells ≥ 300 ms, hover) over ~1.5 s before speech to speech end → `AXUIElementCopyElementAtPosition` hit-test → Finder file paths / text lines under the circle / screenshot crop → `pointed:` line in the `<screen>` block; `logs/gestures.jsonl`

## Phase 4 · Actions (Days 7–8)
**Done when:** 6 tasks each succeed ≥ 8/10 eval runs, 100% of consequential actions are verbally confirmed (tested), ask-the-human works, the kill switch works, and every action is logged.

- [ ] **Day 7 · Dec 8**: *Concepts:* tool calling + agent loops (observe → act → verify), risk gating, wake word / keyword spotting (FAR/FRR)
  - [x] Executor (D-033): risk classes, verbal-confirm gate in code (`ConfirmGate`, `is_yes`), kill switch on barge-in, `logs/actions.jsonl`, tools only on command turns. Tools: `open_app`, `open_url`, `web_search`, `trash_files` (dry run). Live test pending
  - [ ] Agent cursor: overlay process, ring around the target as the action preview (D-033)
  - [ ] Tier 1 native/AppleScript tasks 1, 3, 4. Tier 2 AX typing/clicking
  - [ ] File tools (D-028): merge PDFs, zip, move (reversible, no confirm), trash (consequential, confirm). They accept **only files you pointed at or selected**; any other path is refused
  - [ ] Wake word "bumblebee" (built-in Porcupine keyword, a few hours): always-on listener → starts a session. Hotkey stays as a fallback. Measure false accepts over 1 hour of normal use and the miss rate over 20 tries
- [ ] **Day 8 · Dec 9**: *Concepts:* CDP/Playwright, evals (success rate, flakiness)
  - [ ] Task 5 (circle → explain → type the fix), task 6 (confirmed send via CDP), ask-human-when-stuck
  - [ ] Eval harness (YAML tasks + success checks, 10 runs each, dry-run / test data), then harden

**The 6 tasks** (D-028: pointing replaces media/volume and sharpens task 5):
1. Open or switch app: "VS Code kholo" (T1)
2. **Point at 2+ PDFs in Finder → "in dono ko merge karo"** → `merged.pdf` next to them, originals untouched (pointing + file tool)
3. Reminder from a Hinglish date: "kal shaam 5 baje yaad dilana" (T1)
4. Web search / open a site in Chrome (T1)
5. **Circle the error or code → "ye kya hai?" → explain, then type the fix command** into the terminal (pointing + context + T2)
6. Draft a Slack/Gmail message, **send only after verbal confirm** (T2/T3, consequential)

## Ship (Day 9 · Dec 10)
- [ ] STT review + score → Sarvam vs Deepgram vs Whisper table; p95 check after the endpointing retune
- [ ] Benchmark + latency write-up (blog/X thread) with real tables
- [ ] README: architecture, numbers, how to run
- [ ] 2–3 min demo video built around "circle it and ask": Hinglish chat, interrupt, filler pause, circle → explain, point → merge, confirmed send, wake word
- [ ] Revise concept notes as interview prep

## Stretch (only if a day finishes early)
- Draw-to-explain (D-033): a `show` tool; the model names on-screen things by text, OCR finds them, the overlay rings them and draws arrows ("ये code file explain करो")
- Vision click tier (screenshot → grounding → click)
- TTS naturalness blind A/B
- Simple long-term memory (session summaries in SQLite)

## Cut from v1 (post-ship backlog)
Swift menu-bar pill UI, echo cancellation for speaker mode, full long-term memory, 10-task eval suite.
