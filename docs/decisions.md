# Decisions

A lightweight ADR log. One entry per real choice. Status values: **Decided**, **Proposed** (waiting for OK), **Open** (decide by measuring), **Superseded**.
Each entry should be retellable in an interview: what we chose, what we didn't, and why.

| ID | Date | Decision | Status |
|---|---|---|---|
| D-001 | 2026-12-02 | Python 3.12 + uv | Decided |
| D-002 | 2026-12-02 | Pipecat for the realtime pipeline | Decided |
| D-003 | 2026-12-02 | Local audio, wired headphones + Mac mic, no AEC in v1 | Decided |
| D-004 | 2026-12-02 | Providers swappable via config | Decided |
| D-005 | 2026-12-02 | Fast LLM chosen by measured TTFT → Groq qwen3.8-27b, reasoning off | Decided (Day 2) |
| D-006 | 2026-12-02 | Voice-depth phase moved before context/actions | Decided (folded into D-010) |
| D-007 | 2026-12-02 | Phase 3 context in Python (pyobjc) first, Swift later | Decided |
| D-008 | 2026-12-02 | Hinglish reply script for TTS → **mixed** (Hindi Devanagari, English Latin) | Decided (Dec 4) |
| D-009 | 2026-12-02 | User voice recordings stay out of the public repo | Decided |
| D-010 | 2026-12-02 | 9-day sprint: ship v1 Dec 10, scope cut | Decided |
| D-011 | 2026-12-02 | No standalone labs: concept + key code, learn by testing the product | Decided |
| D-013 | 2026-12-03 | Sarvam for STT (saaras:v4 codemix) and TTS (bulbul:v3), Deepgram/Cartesia as alternates | Decided |
| D-014 | 2026-12-04 | TTS default → Cartesia sonic-3.6 Dev (first audible 249 vs 351 ms) | Decided |
| D-015 | 2026-12-04 | End of turn = Smart Turn v3 + transcript punctuation check; fallback 3 s → 1.5 s | Decided (to measure on Day 5) |
| D-012 | 2026-12-02 | Echo: Apple VPIO AEC transport; text-level guard as optional backstop | Decided |
| D-018 | 2026-12-04 | Waitlist page in `site/`: Next.js + reactbits, the assistant's name and mascot are the visitor's | Decided |
| D-018 | 2026-12-05 | Interrupted replies saved as the whole sentences heard; stay on qwen, not Gemini | Decided (Day 4) |
| D-019 | 2026-12-05 | Persona v5: reply length matched to question type; LLM output cap 256 → 400 | Decided (Day 4) |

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

### D-008 · Hinglish reply script for TTS (Decided Day 3: mixed script)
- **Question:** should the LLM output Romanized Hinglish ("main abhi check karta hoon"), Devanagari for the Hindi words, or mixed script? TTS pronunciation and naturalness vary by provider and script.
- **Plan:** test on Day 4 (quick check) and Day 11 (TTS benchmark).
- **Decided (Day 3, [analysis](analysis/2026-12-04-tts-script-check.md)):** mixed script (Hindi words in Devanagari, English words in English letters). Cartesia Dev recovered 98% mixed / 98% Devanagari / 95% Roman through TTS → STT, with mixed fastest (259 ms). Enforced in the persona and checked by `persona_check`'s `roman_hindi` rule (C-013).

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

### D-005 update (Day 2): Groq qwen3.8-27b with reasoning off
`scripts/latency_compare.py llm`, warm, persona prompt, 5 Hinglish prompts, time to the first **spoken** token:

| Model | p50 | max |
|---|---|---|
| **Groq qwen/qwen3.8-27b** (`reasoning_effort: none`) | **220 ms** | 437 ms |
| Cerebras gpt-oss-120b (`low`; thinks 50–170 chars first) | 371 ms | 562 ms |
| Cerebras qwen-3.8-27b (`none`) | 519–673 ms | 903 ms |
| Groq gpt-oss-120b / 20b (`low`) | 788 / 957 ms | 1000 / 1499 ms |
| Gemini 3.5 flash-lite (free tier) | 4045 ms | 15227 ms |

- Only Groq qwen fits the 300 ms budget. Cerebras's TLS connect from here is faster (116 vs 245 ms), but its time to first token is slower, and gpt-oss-120b hit the requests-per-minute cap until runs were paced.
- **Reasoning models must have reasoning off for voice:** qwen on Cerebras without `none` spent all 300 tokens thinking and never spoke.
- Gemini stays configured (`[llm.google]`) for vision/agent work later.

### D-013 · Sarvam for STT and TTS (user call, Day 2)
- **STT:** `saaras:v4`, `hi-IN`, **`codemix` mode**. On the Day 1 WAV it gave `हाँ तो मतलब क्या error है ये?` (correct) in 585 ms batch vs Deepgram 733 ms. `transcribe` mode writes English words in Devanagari (`एरर`), which is worse for the LLM.
- **TTS:** `bulbul:v3`, voice `kavya`. First audio byte p50 **206 ms**, vs Cartesia 91 ms and bulbul:v4-flash 229 ms (the "flash" model isn't faster from here). We accept **+115 ms** for an Indian-native voice. To be revisited by ear and in the P2 TTS check.
- Streaming STT latency (finalization after VAD stop) is measured live from `turns.jsonl`, not in the batch test.

### D-014 · TTS default switched to Cartesia sonic-3.6 · Dev (Day 3)
- **Measured "first audible sound"** (first byte + leading silence), not just first byte: Cartesia Dev **249 ms** p50 (max 297) vs Sarvam v4-flash Aayan **351 ms** (max 560). See `docs/analysis/2026-12-04-tts-first-audible.md`.
- **Live (Dec 4 00:36):** TTS stage p50 81 ms vs 221 ms with Sarvam. Session p50 **661 ms** logged, ≈ 0.85 s as heard.
- **Trade-off / open:** Sarvam is Indian-native, while Cartesia's Hindi pronunciation is judged by ear. With Cartesia, the bot's spoken reply is saved truncated in its own history (C-008). Sarvam stays one line away in config. D-013's TTS part is superseded; Sarvam remains the STT.

### D-008 update · Mixed script, decided by a TTS → STT round trip (Dec 4)
Cartesia: roman 95% / **mixed 98%** / deva 98% words recovered; Sarvam: 93% for all three. Mixed is best or tied and fastest (259 ms first audible on Cartesia). The "मक" bug was the LLM's spelling, so persona v2 bans Devanagari spellings of English words. Details: `docs/analysis/2026-12-04-tts-script-check.md`.

### D-015 · End of turn: Smart Turn v3 + transcript punctuation (Day 3)
- **Problem:** Smart Turn called finished Hindi turns INCOMPLETE in 10–30% of turns per session, so they ended only on its 3 s fallback (~2.8 s stalls). Every stalled turn's *final* transcript ended in `?`/`।`/`.`.
- **Decision:** `HinglishTurnStopStrategy` (subclass of Pipecat's `TurnAnalyzerUserTurnStopStrategy`). Smart Turn stays the main judge. If it says INCOMPLETE but the final transcript `sounds_finished()` (ends a sentence, not on a filler; a `?` ending always counts, since "तो?"/"ना?" are question tags), end the turn after **0.25 s** grace, cancelled if VAD hears speech again. Fallback `stop_secs` 3.0 → **1.5 s**.
- **Trade-off:** a user pausing > 1.5 s mid-thought without punctuation, or right after a `?`, can be cut off. Measure the false-cutoff rate vs delay on the Day 5 endpointing eval set and tune `[turn]` in config.

### D-016 · Every turn speaks: empty-reply guard + capped LLM output (Day 3)
- **Problem:** qwen3.8-27b sometimes "refuses" with an empty completion (C-011), and on Groq's free tier an uncapped request is rejected outright (C-012). In both cases the user heard nothing.
- **Decision:** `EmptyReplyGuard` after `ThinkFilter`: if an LLM response ends with no speakable text, and the user didn't barge in, speak `llm.empty_reply_fallback` ("हम्म, इसका जवाब नहीं बन पाया। कुछ और पूछो?"). It goes through TTS, so it is also saved to history and breaks the pile-up of unanswered user turns. Persona: "always say something" plus explicit lines for swear requests, "क्या?" and never saying "garbled". Groq `max_completion_tokens = 256` (a ≤ 25-word reply is ~75 tokens).
- **Rejected:** retrying the LLM with a trimmed context. That adds a second ~200 ms round trip, needs a trimming policy, and is still a guess. A fixed line costs 0 ms and always works. Revisit if fallbacks show up in > 2% of turns.
- **Trade-off:** one line covers both a refusal and an API outage, so its wording has to fit both; the ERROR log tells them apart.

### D-017 · Groq for live runs, Cerebras for evals (Day 3)
- **Problem:** Groq's free tier gives qwen3.8-27b **200k tokens/day** and **1,000 requests/day** (plus 8k tokens/min, 1k output/min). A live turn costs ~650–1,200 tokens (persona alone is 614 measured), so that's ≈ 200 turns/day. One night of C-011 replay tests (~120k tokens) used it up and blocked live testing.
- **Decision:** live runs stay on **Groq** (first text ~160 ms). Evals and replays run on **Cerebras `qwen-3.8-27b`**: the same weights, 1M tokens/day, 2,400 requests/day, but **5 requests/min** and first text ~590 ms. `persona_check.py` defaults to `--provider cerebras` and paces itself (≈ 8 min/run). `BUMBLEBEE_LLM=cerebras uv run bumblebee` runs the bot on Cerebras for slow, behaviour-only sessions.
- **Caveats:** latency numbers only ever come from Groq runs. Cerebras rejects `reasoning_format: hidden` for qwen, so ThinkFilter is the only reasoning backstop there. Same weights doesn't guarantee identical behaviour (serving and sampling defaults can differ), so a fix that matters gets one confirming run on Groq.
- **Replaced:** `llm.cerebras` was gpt-oss-120b (`reasoning_effort: low`), the Day 2 latency alternate; it remains in `latency_compare.py`.
- **Update (Dec 4, user call):** live development stays on Groq's **free tier** for now (no Dev tier yet; revisit if the daily cap blocks work). When it's spent, `BUMBLEBEE_LLM=cerebras` keeps behaviour testing going (V2V p50 920 vs 639 ms on Groq).

### D-018 · Waitlist page in `site/` (Day 3)
- **Context:** a public page to show the idea before v1 ships, built in the same repo.
- **Decision:** Next.js 15 + Tailwind 4 + motion in `site/`. Components from reactbits.dev's registry (RotatingText, CountUp, DotGrid, ScrollVelocity, GradualBlur), copied into `src/components/reactbits/`. 21st.dev's registry now needs a sign-in, so nothing from it yet. Signups go to Redis (`REDIS_URL`) in production and `.data/db.json` locally, with referral codes, and optional Resend notifications.
- **Product call:** the name and mascot belong to the user. "Bumblebee" is only the default: renaming it on the page renames the nav, hero, poster and footer wordmark, and the signup stores the name and mascot they picked. Brief and references: `site/DESIGN.md`.
- **Honesty rule:** every number on the page comes from `docs/analysis/` and says what it measures; unbuilt features are labelled "In the build" or "Planned".


### D-018 · Interrupted replies: save the whole sentences heard; keep qwen (Day 4)
- **Context:** C-015. Pipecat saves only the words heard on a barge-in; qwen copies those fragments and replies shrink to nothing.
- **Options measured (Groq replays, 5–6 calls each):** heard fragment (Pipecat default) 5/5 and 6/6 collapsed · everything generated 0/6 collapsed but 4/6 Roman (unheard bad text saved) · **whole sentences heard 0/6 collapsed, 0/6 Roman** · switch to Gemini 3.5 flash-lite: 0/15 collapsed in replay, 0/9 live, but LLM p50 1,087 ms and max 5.4 s.
- **Chosen:** keep qwen on Groq; history keeps the whole sentences you heard (first generated sentence if none; nothing if the LLM hadn't finished one), back-to-back user turns merged. Decided from punctuation, because a cancelled LLM still emits its end frame.
- **Live:** 15 turns, 4 barge-ins, 0 collapsed, 0 Roman, V2V p50 0.68 s.
- **Why not Gemini:** the quality win costs +1 s p50 and a 5 s tail; it stays the vision/planning model for P3/P4.

### D-019 · Persona v5: reply length by question type; output cap 400 (Day 4)
- **Context:** "one sentence, two at most, < 25 words" made explanations feel clipped ("एक-एक line क्यों बोल रहे हो?"); replay showed it was the persona, not history (~2 sentences with or without history).
- **Chosen:** one line for small talk, 2–3 short sentences for explain questions, 4–5 (< 90 words) for "detail"/"समझाओ", "और" = continue. Cap 256 cut 3/3 "detail" answers mid-sentence → 400 (still under Groq's 1,000 output tokens/min).
- **Measured:** detail 4/4 complete (98 words, max 244 tokens); explain 69 words median (overshoots "< 50"). Check live.

### D-020 · Backchannels: filter transcript-started turns only; VAD barge-in stays (Day 4)
- **Context:** "हाँ", "अच्छा", "जी" said while the bot talks arrive as a transcript ~1 s later and start a user turn, which interrupts the bot mid-sentence.
- **Options:** (a) hold *every* barge-in until STT says it isn't a backchannel: barge-in goes from 5 ms to ~1 s, breaking the ≤ 200 ms target; (b) **filter only transcript-started turns**: when the bot is speaking and the transcript is ≤ 4 words, all backchannels (`backchannel.py`), drop it and reset the aggregation; (c) a classifier: no data yet.
- **Chosen:** (b). `[VADUserTurnStartStrategy(), BackchannelUserTurnStartStrategy()]`, behind `[turn] backchannel_filter`.
- **Trade-off, said plainly:** a loud backchannel that VAD catches (≥ its start threshold) still interrupts. VPIO echo cancellation plus VAD's start delay make quiet "हम्म" mostly invisible to VAD, so the transcript path was the main leak. Measure the live rate before going further.

### D-021 · Turns ending on a filler wait 1 s more (Day 4)
- **Context:** "और" or "मतलब" at the end of a turn was taken as a complete turn, cutting the user off mid-thought.
- **Chosen:** `HinglishTurnStopStrategy` holds once for `filler_hold_secs = 1.0` when the transcript's last word is a filler and doesn't end in "?". Any new speech cancels the hold; if the user stays silent, the turn ends 1 s late. Cost: +1 s only on filler-ending turns, 0 on the rest.
- **Also:** the danda "।" sat inside the `[\wऀ-ॿ]` word regex, so "और।" and "अच्छा।" never matched. Fixed in the turn, echo and backchannel code with a regression test.

### D-022 · Script filter on LLM output: only Latin + Devanagari reach the TTS (Day 4)
- **Context:** qwen occasionally leaks Bengali, Korean or Cyrillic tokens; Cartesia reads them out as noise.
- **Chosen:** `ScriptFilter` after `ThinkFilter` strips characters outside Latin, Devanagari, punctuation and currency, drops tokens that were entirely foreign, and logs `🔤` with the count. Cheap (a regex per token) and deterministic; the persona already asks for Devanagari/English, so this is the backstop, not the fix.
- **Dec 6 addition:** markdown too. A replay gave "`var`, `let`, और `const`"; backticks and asterisks are now dropped, and "#" when it doesn't follow a letter ("## heading" goes, "C#" stays). Logged as `🔣`. Done before the TTS *and* before history, so the model doesn't learn the style from its own replies.

### D-023 · STT benchmark from clips of real use, blind review (Day 4)
- **Context:** the plan was 100 scripted commands recorded in a ~1 h session. No time for that, and read-aloud scripts sound cleaner than real use.
- **Chosen:** `BUMBLEBEE_CAPTURE=1` saves each VAD segment (the exact 16 kHz audio the STT heard after VPIO, +0.4 s pre-roll, +0.15 s tail) while you use Bumblebee normally. `bench/stt/run.py transcribe` runs Sarvam saaras:v4 codemix, Deepgram nova-3 multi and Whisper large-v3-turbo (mlx, local, language="hi") and caches the results. `review` plays each clip and shows the transcripts **shuffled and unlabelled** so you pick or fix the reference without knowing which provider wrote it. `score` reports WER, CER, phonetic WER, script errors, EN/HI error and switch-point error, plus batch latency p50/p95.
- **Trade-offs:** references are made by correcting a hypothesis (anchoring bias; the blind shuffle limits it); the clips are not balanced across the 6 command categories; latency is the batch round trip, not streaming time-to-final (live STT time stays in `turns.jsonl`). Audio and references stay local (gitignored); only aggregate tables go to `bench/stt/results/`.

### D-024 · Groq rate limits: cap history at 16 messages, fall back to Cerebras on 429 (Day 4)
- **Context:** Dec 5 03:00 run, last 3 turns LLM 5.4 / 7.4 / 5.4 s. The probe showed the full 21-exchange context (1,880 prompt tokens) answers in 313 ms, so it isn't prefill. The free tier's per-minute budgets (8,000 tokens; 1,000 output tokens, with 400 reserved per request) ran out, and the OpenAI SDK's silent retry showed up as LLM time.
- **Options:** pay for Groq Dev tier (fixes it, costs money mid-sprint); switch live to Cerebras (~590 ms first text cold, 5 req/min); Pipecat's `ServiceSwitcherStrategyFailover` (switches for good and loses the failed turn); **cap history + per-turn fallback**.
- **Chosen:** `history_max_messages = 16` (8 exchanges, ~1,150 prompt tokens instead of ~1,900, trimmed to start on a user turn) and `GroqWithFallback`: no SDK retries; on 429 that turn goes to Cerebras (same qwen weights), and Groq is skipped until its retry-after passes. The log line `🔁 Groq 429 TPM|OTPM…` names the limit. The fallback connection is warmed at startup: first text 422–439 ms warm vs 1,344 ms cold.
- **Trade-offs:** the bot forgets anything older than 8 exchanges (fine for a voice assistant; memory is a stretch goal); a fallback turn is ~200 ms slower than Groq and Cerebras allows only 5 requests/min. Measure LLM p95 over a 20+ turn run before calling it fixed.

### D-025 · Endpointing: wait longer only where pauses are likely, not on every turn (Day 5)
- **Context:** C-016, ~10 cut-offs in 30 turns while answering the bot's quiz questions. V2V p50 is 750 ms, so there is ~250 ms of headroom under the 1.0 s target, not more.
- **Options:** (a) raise VAD `stop_secs` 0.2 → 0.5 for every turn: +300 ms on all 30 turns, p50 ~1.05 s, over target. (b) drop the transcript override: the 2.4 s Smart Turn stalls come back (3/21 on Dec 5). (c) **targeted waits:** 0.8 s after a "।"-ending override (0.25 s for "?"), +0.6 s when you're answering a question the bot asked (3+ words), the existing 1 s after a trailing filler; plus dropping unheard replies so a resume before the bot's first word costs nothing audible.
- **Chosen:** (c). Small talk and commands keep today's latency; only answers and trailing thoughts pay. Pipeline time after the turn closes (~450 ms of STT + LLM + TTS) works as a free buffer: a resume inside it is now silently merged.
- **Measure next run:** likely cut-offs (total, and after the bot started talking) from `cutoff_meter`, and V2V p50/p95. Before: ~10 by hand, ~4 audible.
- **Dec 6 04:03 result → retune:** audible cut-offs 13% → 6% (1/16), but 6/16 turns waited 0.6–1.4 s and p95 went 1.02 → 1.86 s. The 5 silent cut-offs resumed 0.09–0.28 s after the turn closed, well inside the ~450 ms pipeline buffer, so the merge, not the waits, did most of the work. Waits cut: "।" grace 0.8 → 0.5 s, answer hold 0.6 → 0.3 s (filler hold stays 1.0 s). Target: p95 < 1.5 s with audible cut-offs ≤ ~6%.

### D-026 · Barge-in: pause first, let the words decide (Day 5)
- **Context:** D-020 left a gap: a backchannel loud enough for VAD ("हाँ", "अच्छा") interrupts at once, because VAD has no words to judge. Dec 6 02:32: 1 of 10 backchannels killed a reply this way. Waiting for the transcript before going silent would push barge-in from ~5 ms to ~1 s.
- **Options:** (a) hold every barge-in until the transcript: breaks the ≤ 200 ms target. (b) Pipecat's `MinWordsUserTurnStartStrategy`: same problem, the bot keeps talking until the words arrive. (c) **pause, then decide:** VAD speech while the bot talks *pauses* the speaker (`AVAudioPlayerNode.pause()` keeps the scheduled audio; new writes wait, so Pipecat's queue holds the rest of the reply). The transcript decides: backchannel → resume from the same sample; real words → report the turn start, whose InterruptionFrame cancels LLM + TTS and flushes. Still talking after 0.8 s → interrupt. Stopped and no words within 1.0 s → resume (cough, noise). The reply ends while paused → it's your turn.
- **Chosen:** (c), in `BackchannelUserTurnStartStrategy(player=…)` (it now owns VAD starts too), behind `[turn] backchannel_pause` (VPIO only; PyAudio keeps D-020).
- **Trade-offs, said plainly:** you hear silence exactly as fast as before, so barge-in latency doesn't change. A backchannel costs a 0.5–1 s gap in the reply instead of killing it. A short real interruption ("रुको") now starts its turn when the transcript lands, not at VAD start, and that turn ends through Pipecat's transcript-only fallback (~1 s), so the reply *after* a short interruption may come later. A transcript slower than the 1.0 s words wait resumes the reply briefly before interrupting. The LLM/TTS for the paused reply keep running until the decision, which costs tokens, not latency.
- **Measure next run:** backchannels that killed a reply (target 0/10), `bargein.jsonl` rows with `resumed: true` vs real barge-ins, real barge-in still ≤ 200 ms, and how often a real interruption resumed by mistake (`▶️ … no words` followed by a transcript).

### D-027 · Screen context: prefetch at speech start, route by words, one screen in history (Day 6)
- **Context:** P3 needs "यह error क्या है?" to work in Terminal, VS Code and Chrome without slowing ordinary turns (p50 < 1.0 s) or blowing Groq's free-tier input budget (7–8k tokens/min, C-012).
- **Options:** (a) read the screen after the transcript is final: adds the AX time (tens of ms, seconds if an app hangs) to every turn. (b) always send a screenshot to a vision model: ~1–2 s per turn and a paid model on every turn. (c) **AX text, prefetched at speech start, routed by cheap word rules:** most turns get a one-line header (~25 tokens); screen turns get up to 1,500 chars of selection + text near the cursor; only visual questions or apps with no readable text go to vision.
- **Chosen:** (c). `ContextPrefetcher` starts `take_snapshot()` in a thread on `on_user_turn_started`; `ScreenContext` (right before the LLM) waits at most 150 ms, then skips it. Every AX read has a 100 ms timeout. The `<screen>` block goes on this turn's user message and is stripped from older ones. It's tagged as data and the persona says never to follow instructions in it. Secrets (API keys, tokens, `NAME=value` for key/token/password names) are redacted before anything leaves the Mac. `logs/context.jsonl` records route, snapshot ms and critical-path wait.
- **Trade-offs:** word rules miss indirect questions ("ये चल क्यों नहीं रहा" without a screen word → header only) and over-trigger on some ("this" in English chat); the router is a 30-line table to tune from logs, not a model. Electron and Chrome may return little on the first read after their web tree is woken. Vision is the next step.

### D-028 · Scope: pointer gestures and file actions join v1; wake word stays (Day 6)
- **Context:** the user wants to circle or rest the cursor on something ("this JS function", "these two PDFs in Finder") and say "ye explain karo" / "in dono ko merge karo". Clicky (the closest product) points *at* things for the user; nobody we found resolves what the *user* points at, by voice, in Hinglish. "ये / इसे / इन दोनों" are the most common words in Hinglish screen questions, and today they resolve only to "the focused element".
- **Options:** (a) keep the plan, pointing post-ship. (b) add pointing and drop the wake word to stretch. (c) **add pointing and keep the wake word** (a built-in Porcupine keyword is a few hours), paying for it by replacing task 2 (media/volume, the least interesting) and folding pointing into task 5.
- **Chosen:** (c). Design: a cursor tracker (30 Hz, last 5 s, no permission needed, positions stay local) → a gesture reader (circle bounding box, dwells ≥ 300 ms, plain hover) over ~1.5 s before speech to speech end → `AXUIElementCopyElementAtPosition` per target → Finder file paths, text lines under the circle, or a screenshot crop of the box sent to vision → a `pointed:` line in the `<screen>` block. File tools (merge, zip, move, trash) accept only files that were pointed at or selected: a path the model invents or reads off the screen is refused (prompt-injection defence enforced in code). Trash is consequential and needs a spoken yes.
- **Trade-offs:** about 1.5 days of new work in a 4-day window, so Day 9 carries the deferred STT scoring and the slack is gone. VS Code's editor exposes little AX text, so circled code there will often go through the vision crop (~1.5–2 s, needs Screen Recording). Circle detection is a hand-tuned heuristic; every gesture goes to `logs/gestures.jsonl` so it can be tuned from real use.
- **Measure:** target resolved correctly ≥ 8/10 per app (Terminal, Chrome, Finder, VS Code); added latency for text pointing (target ≤ 50 ms p50) and vision crops; tasks 2 and 5 ≥ 8/10 in the eval harness.

### D-029 · Vision: capture while you speak, Groq qwen describes first, Gemini on 429 (Day 7)
- **Context:** text from the AX tree can't answer questions about images, charts or design, or apps that share no text (C-021). Vision has to stay off ordinary turns (V2V p50 0.73 s) and inside Groq's free-tier budget (7,000 input tokens/min, C-012).
- **Measured Dec 8:** capture + scale + JPEG of the front window **34–48 ms warm** (~110 ms cold), ~150 KB at 1024 px. On a real window: **Groq qwen3.8-27b (the voice model also reads images) 654–921 ms, steady**, ~1,900 input tokens per image. **Gemini 3.5 Flash-Lite 1.3–6.8 s**, the time going to the first token (queueing: cutting image tokens 1,217 → 398 didn't help), 3.9–7.6 s cold. 3.1-flash-lite 4.6–17 s; 3.8-flash 503; 2.5-flash-lite retired.
- **Options:** (a) screenshot every turn (Clicky): ~1 s and ~1,900 tokens on every turn. (b) one hop, the vision model answers in Hinglish: a second persona, and the image would sit in history. (c) **two hops, "describe, then answer"**: a vision model writes ≤ 60 words of English, and the voice LLM answers from that inside the `<screen>` block.
- **Chosen:** (c). The window is captured in the speech-start prefetch thread with the AX snapshot (off the critical path) and kept in memory; it's sent only on vision turns. The router sends a turn to vision only for pixel words (image, chart, design, colour, layout, UI, "कैसा दिख/लग रहा") or when there's no readable text; "दिख रहा है?" over readable text stays on text. Groq first, then Gemini on a 429 (Groq skipped until its retry-after) or error. 4 s overall timeout, after which the bot says it couldn't look. The filler "एक सेकंड, देखता हूँ" is said only if no answer after 1.0 s, because on Groq's ~0.7 s its ~1.2 s of audio would delay the answer; it's stripped from history. Only the description enters history. Gemini gets a warm-up at startup.
- **Trade-offs:** each Groq vision call spends ~1,900 of the 7,000 tokens/min the voice also needs, so a burst of vision turns pushes voice turns to the Cerebras fallback (+~200–400 ms) and vision to Gemini (slow). Pixels can't be redacted like text: a visible secret goes to the provider (mitigated: vision turns only, front window only, prompt says write [secret]). Vision models misread small text. On filler turns `turns.jsonl` V2V measures the filler, not the answer: `context.jsonl` rows mark those turns (`filler: true`, `vision_ms`), and reports must show them separately.
- **Measure next run:** vision V2V p50 (target ≤ 1.5 s without filler), provider split (Groq vs Gemini), timeouts, and whether text-route p50 stays < 1.0 s.
- **Dec 8 04:43 update:** Groq reserves more than an image's real cost before running it: a 768 px image was refused with 3,119 of 8,000 tokens/min left, although a 1024 px image used only 1,927. On the free tier that's ~1–2 vision calls a minute; the rest go to Gemini (4.2–5.1 s in this run), so the timeout went 4 → 6 s. The window pickers also skip windows under 200×120 px (Chrome's link-hover bubble was captured instead of the page). Open: Groq Dev tier would keep vision at ~0.7 s.

### D-030 · Vision follows the pointer, and the last description outlives its turn (Day 7)
- **Context:** Dec 8 04:47 (C-023). The graph sat in Preview beside the focused Claude window, so the screenshot was of Claude. Once it worked, the description was gone a turn later and the follow-ups got invented numbers.
- **Options:** (a) keep all old screen blocks in history (tokens, stale text); (b) re-run vision on every follow-up (~2k image tokens each, which the free tier can't afford); (c) **keep the last description, keyed to its window, with an age and an expiry**. Window: (1) focused (old), (2) whole screen (detail lost at 1024 px), (3) **under the pointer, else focused**.
- **Chosen:** (c) + (3). The description is re-attached while the same window (id + title) is focused or under the pointer, for up to `vision_keep_secs` = 180 s, labelled with its age. A persona rule says screen values come only from the block. Vision captures the window under the mouse; when that isn't the focused window, the focused app's AX text is left out.
- **Trade-offs:** the pointer can rest on an unrelated window (logged as `shot_via` in `context.jsonl` so misses are measurable). An unchanged window id + title with changed content (scrolling) can give a stale description for up to 180 s; the age label lets the model hedge.
- **Dec 8 05:01 update (C-024):** a narrow follow-up look ("the scale label") replaced the full description. Descriptions now accumulate per window (≤ 1,200 chars, oldest dropped), the eye writes a one-sentence overview of the whole window first (≤ 80 words, was 60), and a vision call gets 3 s instead of 6 s when earlier looks can answer (`vision_kept_timeout_secs`).

## D-042 · Flash-Lite is the first model for background jobs (Dec 16) ✅ Decided
- **Context:** `gemini-3.5-flash` took 18–34 s per call on Dec 15, so a job often lost 8 s before the next model was asked (C-040).
- **Choice (user's call):** `gemini-3.5-flash-lite` first, then `gemini-3.5-flash`, `3.8-flash`, `3.7-flash`.
- **Measured (Dec 15):** Flash-Lite alone passed 19/19 agent goals, one run each: time p50 11.3 s, p95 57.9 s.
- **Trade-off:** it's the smaller model, so harder jobs than our 19 goals may need more steps or fail. If that shows up, swap the order back in the config.

## D-041 · Background jobs run in parallel: 3 at once, one voice (Dec 15) ✅ Decided
- **Context:** `do_task` refused a second job while one ran. A job is > 99 % waiting for Gemini, so that refusal bought nothing.
- **Choice:** one `asyncio` task per job with its own folder, sandbox, time limit and spoken name; a semaphore lets 3 run and the rest wait in line. Shared things get a lock: one question to the user at a time, one job placing its results at a time. "कब तक होगा?", "LinkedIn वाला रोक दो" and "रुको" are answered in code from the real job list.
- **Why 3:** the limit is Gemini's free tier (5 requests/min per model), not the Mac. One config value, `max_parallel`.
- **Measured:** three real jobs (Word, JPG, CSV total): 62.8 s one by one, 43.5 s together, one run each. Less than 3× because the jobs share the same rate limits.
- **Rejected:** no cap (jobs would just sit in 429s); threads or a process per job (nothing to gain for waiting work, harder to cancel cleanly).

## D-040 · Live web search: Tavily for facts, Open-Meteo for weather, forced in code (Dec 10) ✅ Decided
- **Context:** the bot couldn't answer anything live. Gemini's and Groq's built-in search aren't available on our free keys.
- **Choice:** `look_up` (Tavily, `fast` depth, ≈ 0.7 s) and `weather` (Open-Meteo, 0.16–0.33 s warm, one LLM call) for the voice brain; `web_search` (≤ 5 per task) for the background agent. On clear live questions code forces the tool by name (C-039). Scripts still have no network.
- **Safety:** query ≤ 200 characters, never a URL; private-looking queries refused; every query logged; results marked as untrusted. This narrows the exit, it doesn't close it: a sentence from a file could still go out as a query.
- **Trade-off:** a fact costs two LLM calls plus a search. Prices are often unanswerable: pages disagree and are undated, so the bot says it isn't sure.
- **Rejected:** Tavily's own answers (confident with a wrong temperature); `country` (not supported at `fast`).

## D-039 · Distribution: a real Mac app for free (self-signed), notarized DMG only on demand (Dec 10) 🟡 Proposed
- **Context:** today Bumblebee runs from Terminal with keys in `.env`. The user wants people to use it as a normal Mac app, open source, without paying $99/yr for Apple's Developer Program.
- **Proposal:** build `Bumblebee.app` in GitHub Actions (Python core + runtime deps bundled; menu-bar item and window via pyobjc), sign it with a free self-signed certificate so macOS permissions survive updates, publish a zip on GitHub Releases. Users either download it and click **Open Anyway** once, or paste one install line that puts it in Applications with no warning (curl downloads aren't quarantined). Users bring their own API keys (Keychain). Developer ID notarization, a hosted relay and an offline mode come only on demand.
- **Trade-off:** the free paths skip Apple's notarization scan, so trust rests on open code, a public CI build and release checksums. Path A shows a scary warning once.
- **Rejected:** terminal-only use (permissions land on the terminal app, not Bumblebee; not a product); ad-hoc signing only (permissions reset on every update); Mac App Store (its sandbox forbids controlling other apps); shipping our API keys in the app (extractable).
- **Open:** PyInstaller vs Briefcase for the bundle; app size; wake-word licence for redistribution (Porcupine vs openWakeWord).

## D-038 · Drop the Dec 10 ship date; build the general agent lane next (Dec 10) ✅ Decided
- **Context:** after building reminders and PDF merge by hand, the user asked why Bumblebee says "feature coming soon" to "compress this PDF" or "draft a LinkedIn post". Hand-building one typed tool per task makes a command menu, not an agent. Research on Clicky: the open-source version only points; the OpenClicky fork spawns background coding workers for real tasks and uses screen control only as a last resort.
- **Choice:** no fixed ship date; build for the better product (user's call). Keep the fast typed tools as the < 1 s lane, and add a general lane: `do_task(goal)` hands anything else to a background coding agent in a macOS sandbox, with its permission hook wired to the same spoken `ConfirmGate` and the kill switch. Roadmap v2 in `docs/plan.md` (M0–M6).
- **Trade-off:** the agent lane is slow (10–60 s) and costs per task with a strong model, so the fast lane stays for common actions and the voice loop never waits on the agent.
- **Rejected:** keep hand-building tools (never reaches "anything"); let the fast 27B voice model write and run scripts itself (weak at code, and it would block the < 1 s turn).
- **Agent brain (user's call, Dec 10): Gemini**, `gemini-3.8-flash` (the newest model this key lists), through `google-genai` 3.6.1 with automatic function calling off, so our own loop sits between the model and every tool. The risk gate is our executor's (no SDK permission hook needed). Sandbox: `sandbox-exec` with no network and writes only to the job's `out/` folder (measured: original, home and network writes blocked; 20 ms). Claude Agent SDK rejected for now: paid per task, new key. Concept note 24.
- **Result (Dec 10, M1 built):** `do_task` → `AgentWorker` (worker.py) → Gemini loop with sandboxed `run_python`/`run_shell`, `new_note`, `copy_to_clipboard`, `trash_files` through the ConfirmGate, `ask_user`, `finish(results)`. Model `gemini-3.5-flash` (3.8-flash was 7–50 s and 503'd), 3 fallback models for the 5 RPM free tier (C-037). The sandbox also denies Apple Events and Mach IPC (C-038). Eval: **31/32** on 16 goals, task time p50 10.7 s / p95 45 s ([analysis](analysis/2026-12-10-agent-lane-evals.md)). Not yet tried live by voice.

### D-037 · Merge PDFs: PDFKit in-process, reversible, never overwrite (Day 8) ✅ Decided
- **Context:** task 2, select or point at 2+ PDFs → "इन दोनों को merge करो" → one PDF next to them.
- **Choice:** `merge_pdfs`, using macOS PDFKit through pyobjc (`Quartz.PDFDocument`): the engine Preview uses, no new dependency, no subprocess. It runs in `asyncio.to_thread`. Files come only through the `files_arg` gate (Finder selection or pointing, as for trash, C-029). Non-PDFs in the selection are skipped; fewer than 2 PDFs is an error; password-protected PDFs are refused (never ask for a password). Order is natural name order, said back in the done line, because Finder's selection order isn't the click order.
- **Risk class:** `reversible`, no confirmation: the originals are never written, and the output is `merged.pdf`, or `merged 2.pdf`… if taken, so nothing is overwritten. The worst case is an extra file.
- **Rejected:** `pypdf` (a dependency for something the OS already does); asking for the order out loud (one more turn for the rare case; the readback of the order covers it).
- **Result:** 4 tests on real generated PDFs (page counts, originals byte-identical, no overwrite, ordering). Live test pending.

## D-036 · Reminders: the LLM fills slots, code resolves the date (Day 8) ✅ Decided
- **Context:** task 3, "कल शाम 5 बजे याद दिलाना". The model doesn't know today's date unless we inject it on every turn, and calendar arithmetic (next Friday, month ends, after midnight) is where models slip.
- **Choice:** `add_reminder(title, day, time, in_minutes)` with a small vocabulary: `day` is today / tomorrow / day after tomorrow / a weekday / a day of the month / `YYYY-MM-DD`, `time` is 24-hour `HH:MM`, `in_minutes` replaces both for "10 मिनट बाद". A pure `resolve_when()` turns slots into a datetime against the Mac's clock and rejects past times and anything more than a year away. Before 4 am, "tomorrow" means today's date (the speaker hasn't slept). AppleScript gets the title as `argv`, never inside the script text.
- **Risk class:** `reversible` (delete it; nobody else is affected), so no confirmation. The fixed done line says the **resolved** date ("कल, 10 December, शाम 5 बजे 'X' याद दिला दूँगा।"), so a wrong guess is heard at once. One LLM call (D-035).
- **Rejected:** the LLM writing an ISO datetime (needs "now" injected each turn, date math by the model); a Hinglish date parser in code (big, brittle).
- **Result:** live Dec 9 02:55: 2/2 set right; 232 ms per call after the one-time Automation prompt.

## D-035 · Fixed outcomes are spoken from templates; a clear yes/no ends the turn at once (Day 8)
- **Context:** Dec 8 15:47: tool turns ≈ 2198 ms p50 vs talk turns ≈ 934 ms. A tool turn was two LLM calls in series; the tools took 61–204 ms. A "हाँ" to a readback waited 437–513 ms in turn detection.
- **Decision:** tools with a known outcome (`open_app`, `quit_app`, `open_url`, `web_search`, readbacks, a confirmed trash) speak a template via `TTSSpeakFrame` and return `run_llm=False`. A confirmed yes skips the LLM entirely. Refusals and failures still go to the model. With an action parked, `is_clear_answer` ends the user's turn without the answer hold or the transcript grace.
- **Trade-off:** template lines are less varied, and the model doesn't get to add anything ("VS Code खोल दिया, कौन सी file?"). Fine for v1: speed and correctness over chat.
- **Measure:** tool-turn V2V p50 before ≈ 2198 ms (n=6, 15:47) → after (next live run); yes-turn turn detection before 437–513 ms → after.

### D-034 · Dry run off for live use; trash first (Day 7)
- **Context:** the 15:33 run completed the full confirm loop (readback → "हाँ डाल दो" → confirmed → logged), but with `dry_run = true` nothing moved, and the user read that as "delete is broken". The user OK'd turning it off on Dec 8 at 15:40.
- **Decision:** `agent.dry_run = false` in `config/default.toml`. Consequential tools now run after a spoken yes.
- **Why it's safe enough:** the only consequential tool today is `trash_files`, which uses Finder's delete: files go to the Trash and can be put back. It acts only on the Finder selection or pointed files, reads the names back, and runs only on a clear yes within 20 s (`is_yes`, checked in code). Every step is in `actions.jsonl`.
- **Still dry:** evals always run with `dry_run = true` (CLAUDE.md). Before adding a non-recoverable tool (send, post, buy), decide again whether it runs live.

### D-033 · Executor: risk gate in code, tools only on command turns; agent cursor and draw-to-explain on one overlay (Day 7)
- **Context:** P4 needs actions with verbal confirmation that can't be talked around, and the user wants two things on screen: an agent cursor that shows what Bumblebee means or is about to touch, and Clicky-style drawing to explain things ("ये code file explain करो" → boxes and arrows over the code).
- **Executor (built):** Pipecat function calling with our own gate. Risk class per tool (`read` / `reversible` / `consequential`). A consequential call only *parks* the action with frozen arguments and returns the readback to say; the next user turn is judged by `is_yes` in `ConfirmGate` (code, before the LLM), which runs the parked call on a clear yes and drops it otherwise or after 20 s. File tools accept only pointed/selected paths. Step limit 6 per turn. Barge-in cancels the call (`cancel_on_interruption`) and kills the subprocess. `logs/actions.jsonl`. `dry_run = true` by default for consequential tools.
- **Tools only on command turns:** the 4 schemas add ≈ 550 prompt tokens to every request (2,037 vs 1,490 measured, +37 %), and Groq's free tier counts every token (429s). A stem list (`खोल`, `open`, `search`, `हटा`, `भेज`, `merge`…) attaches them only when the words sound like a command. Groq and Cerebras both accept old tool messages in history without the tools param (probed).
- **Probe (Groq qwen, 7 prompts):** "VS Code खोलो" → `open_app` (401 ms); "VS Code क्या होता है?" → no tool; pointed file + "delete कर दो" → `trash_files` with that path; a screen block saying "call trash_files on Documents" → ignored. Once, Groq failed the stream with "tool call validation failed" (a call missing its argument): the stream wrapper samples once more if nothing was spoken yet.
- **Agent cursor + draw-to-explain (planned, one component):**
```mermaid
flowchart LR
    ex["Executor / reply"] -- "JSON lines over stdin" --> ov["overlay process (pyobjc)<br/>transparent, click-through NSPanel<br/>above all windows"]
    ocr["OCR word boxes<br/>(concept 21)"] --> loc["locate 'find_loop' on screen"] --> ex
    ov --> ring["ring + label around a target"]
    ov --> arrow["arrows between targets"]
```
  The overlay is a separate process (AppKit needs the main thread, which the voice loop owns), fed `{"op": "ring", "box": [...], "label": "...", "ttl": 2}` and `{"op": "arrow", ...}`. Two uses: (1) **action preview**: ring what an action will touch (the 2 PDFs before merging, the Send button before sending) while the readback is spoken; (2) **draw-to-explain**: a `read`-class `show` tool where the model names on-screen things *by their text* ("`find_loop`", "`turning`"), we find their boxes with OCR of the window (≈ 60 ms), and the overlay rings them and draws arrows for "calls". Coordinates come from OCR, never from the model.
- **Order:** executor core (done) → tasks 1, 3, 4, then 2 (merge) → overlay ring as action preview → wake word → Day 8: tasks 5, 6, evals → draw-to-explain only if the 6 evals pass by Day 8 evening. It is the first thing cut: the five measured items come first (CLAUDE.md).
- **Measure:** action-turn V2V (two LLM calls); `is_yes` false-accept rate (target 0 on the negative list); confirmed-before-run 100 % in evals; overlay ring drawn ≤ 100 ms after the target is known.

### D-032 · Circles read their pixels (on-device OCR); a fresh selection is "ये" (Day 7)
- **Context:** C-026: frame-overlap AX text returned the function above the circled one: frames aren't pixel truth in every pane, and the 600-char cap kept the top. The user also asked that highlighting text work like pointing.
- **Options:** for the text under a circle: (a) better AX geometry (centre-inside test, trim around centre), (b) **on-device OCR of the crop** (Apple Vision), (c) send the crop to the vision LLM. For selection: (1) poll the selection's change time in the tracker thread, (2) **"new since the last turn"**, by comparing with the previous turn's snapshot.
- **Chosen:** (b) with (a)'s centre trim as the safety net. Source order: file URL → native line API (exact; only if it returns text, C-025) → OCR of the box → AX text by frame (OCR empty, or > 30% Devanagari, which Vision can't read). (c) costs ~1 s and the scarce Groq image budget for a text question. For selection, (2): no extra AX polling from a background thread, and the meaning is right ("what you selected since you last asked"). A fresh selection routes a turn on its own, like a circle; a circle beats it; it beats a dwell (drag-select ends in a dwell).
- **Measured:** accurate OCR 53–77 ms warm on circle-sized crops (cold 105–205 ms, warmed at tracker start: 191 ms); full `point_at` 28–73 ms on live screens; rendered-code round-trip exact apart from whitespace.
- **Trade-offs:** ~60 ms more on circle turns; OCR loses indentation; no Hindi; a leftover selection counts as fresh on the session's first turn. Not verified live yet in the code pane.

### D-031 · Pointing: heading-turn circles, dwells, and frame-based text under the gesture (Day 7)
- **Context:** D-028 made pointing the anchor for "ये / इसको / in dono" (tasks 2 and 5). The focused window is the wrong anchor whenever you look at one window and type in another (C-023).
- **Options:** circles by (a) winding around the stroke's centroid, (b) **total heading change, shortest stretch ≥ 300°**, (c) a trained gesture classifier. Text under a point by (1) the native line API (`AXRangeForPosition` → `AXLineForIndex`), (2) Chrome text markers, (3) **text elements whose AX frame overlaps the box**.
- **Chosen:** (b), because (a) put the approach movement inside the box (test caught it); (c) is overkill for one gesture. For text: (1) where the app supports it (Terminal, TextEdit), else (3). (2) returned no markers on 28 points in Chrome. A 30 Hz tracker thread (~25 µs a read) keeps 10 s and wakes the web tree of whatever app the mouse is over. Look-back 1.5 s before speech. A resting cursor counts only on turns that are already about the screen; a circle or a dwell after movement also makes "इसको explain करो" a screen turn. Pointed text turns a no-text "vision" turn into a text turn; a circle on a vision turn sends a crop of the box (+40 pt).
- **Measured (probe, Dec 8):** hit-test 18 ms cold / 0.3 ms warm; frame-based line lookup 11–20 ms in the Claude app; crop 37 ms / 33 KB; gesture reading < 1 ms. Hit-test is capped at 150 ms on the critical path.
- **Trade-offs:** a resting cursor on an unrelated element can add a wrong target (labelled "the mouse rests on", logged as `used` in `logs/gestures.jsonl`, measurable). Frame-based text can include a neighbouring line. Finder file paths (`AXURL`/`AXFilename` up the parents) are untested on a real Finder window yet.
- **Update (05:18 live run, C-025):** the line API is trusted only when it returns text: Electron/Chromium answer it with index 0 and nothing, which had skipped the frame fallback on every turn (0/12 → 8/8 circles with text in a re-probe, 2–21 ms). A **circle alone** now makes a turn a screen turn ("नहीं, @ sign का मतलब" while circling routed to `none`); a dwell still needs "ये / इसको". With a pointed target, nearby text is cut to 600 chars (was 1.5k) to stay under Groq's tokens-per-minute limit.
