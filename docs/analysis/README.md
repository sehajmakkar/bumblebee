# Analysis log

Every test session gets a record here: measured numbers (from `scripts/latency_report.py --md`), what we saw, and what we changed because of it.
Totals are **V2V to the first audio byte handed to the speaker**. Perceived latency adds TTS leading silence (~125–200 ms) and the VPIO tap delay (~50 ms) until those are logged directly.

Regenerate any table: `uv run python scripts/latency_report.py --md` (or `--last 1` for the latest run).

| Date | Session | Stack | p50 total | Headline |
|---|---|---|---|---|
| Dec 2 | [First voice loop](2026-12-02-first-loop.md) | Deepgram · Gemini · Cartesia · PyAudio | 0.94–1.48 s | Bot heard itself → echo guard → AEC |
| Dec 3 20:17 | [VPIO + Gemini collapse](2026-12-03-vpio-gemini-collapse.md) | Deepgram · Gemini · Cartesia · VPIO | 4.71 s | Echo solved; Gemini 1.2 s TTFT; Smart Turn stalls 4/5 |
| Dec 3 21:02–21:12 | [Switch to Sarvam + Groq](2026-12-03-sarvam-groq-switch.md) | Sarvam · Groq qwen · Sarvam v3 · VPIO | **0.78 s** | 6× faster; TTS leading silence hidden in totals |
| Dec 4 00:13 / 00:20 | [Voice tests](2026-12-04-voice-tests.md) | Sarvam · Groq qwen · bulbul v3 Kavya / v4-flash Rahul | 0.84 / 1.06 s | Smart Turn stalls 30% on Hindi; persona leaks ("मैं Qwen हूँ") |
| Dec 4 (offline) | [TTS first audible sound](2026-12-04-tts-first-audible.md) | Cartesia Dev/Siya vs Sarvam Aayan/Kavya | 249 vs 351 ms (TTS only) | Cartesia ~100 ms faster to audible; all TTS have ~140 ms leading silence |
| Dec 4 00:36 | [Cartesia live](2026-12-04-cartesia-live.md) | Sarvam STT · Groq qwen · **Cartesia Dev** · VPIO | **0.66 s** (≈0.85 s heard) | Fastest yet; Hindi questions still stall Smart Turn; stray "या" made a junk turn |
| Dec 4 00:45 | [Cartesia run 2](2026-12-04-cartesia-run2.md) | Sarvam STT · Groq qwen · Cartesia Dev · VPIO | **0.73 s** (p95 0.94 s, ≈0.91 s heard) | All 7 turns < 1 s, 0 stalls; qwen leaked `</think>` into speech (C-009) |
| Dec 4 (offline) | [TTS script check (D-008)](2026-12-04-tts-script-check.md) | Cartesia Dev / Sarvam Aayan × roman / mixed / deva | — | Mixed script best or tied (98%); "मक" was an LLM spelling error |
| Dec 4 (offline) | [Persona v2](2026-12-04-persona-v2.md) | Groq qwen3.8, 10 real messages × 3 | — | Rule pass rate 60% → **100%**; v1 said "मैं Qwen hoon, Alibaba…" |
| Dec 4 03:04 | [Hotkey live run](2026-12-04-hotkey-live.md) | Sarvam STT · Groq qwen · Cartesia Dev · VPIO · hotkey | **0.64 s** (p95 0.84 s, ≈0.82 s heard) | Fastest yet, D-015 saved ~1.2 s on a stalled turn; qwen went silent 4 turns after a vulgar line (C-011) |
| Dec 4 03:52 | [Guard live check](2026-12-04-guard-live.md) | Sarvam STT · Groq qwen · Cartesia Dev · VPIO · persona v3 | **0.66 s** (4 answered) | Guard spoke the fallback on 2/2 Groq 429s (0 silent); daily cap hit after 4 turns; replies went Roman Hinglish 4/4 |
| Dec 4 20:20 | [Barge-in live run](2026-12-04-bargein-live.md) | Sarvam STT · **Cerebras** qwen · Cartesia Dev · VPIO · persona v4 | 0.92 s (Cerebras LLM +240 ms) | Barge-in **5/5, 2–5 ms** VAD→silence (≈255 ms from first sound); meter double-count fixed; "हाँ" interrupts via transcript |
| Dec 4 23:07 | [Empty reply vs guard bug](2026-12-04-empty-reply-2308.md) | Sarvam STT · **Cerebras** qwen · Cartesia Dev · VPIO · persona v4 | 0.92 s (Cerebras) | Fallback 1: qwen emitted 0 text tokens (2/6 replays empty, 4/6 one word); fallback 2: guard fired on a barge-in (End before Interruption) → 50 ms grace fix |
| Dec 4 23:20 | [Mid-word replies](2026-12-04-midword-2320.md) | Sarvam STT · **Cerebras** qwen · Cartesia Dev · VPIO | — | "Fort" was the LLM's whole reply (stream ended 2 ms after the first token); replay: logged history 2/4 mid-word, no history 0/4 |
| Dec 4 23:47 / 23:49 | [Reply spiral](2026-12-04-reply-spiral.md) | Sarvam · Groq / Cerebras qwen · Cartesia · VPIO | — | Replies shrink to "मैं B" → "त" after barge-in fragments. Replay: qwen logged **5/5** collapsed, full text 0/5; Gemini flash-lite 0/15 |
| Dec 5 01:55 | [Gemini flash-lite live](2026-12-05-gemini-live.md) | Sarvam · Gemini 3.5 flash-lite · Cartesia · VPIO | 1.70 s | 0/9 collapsed despite fragments, but LLM p50 1.09 s, max 5.4 s → stay on qwen + fix history |
| Dec 5 02:10 | [History fix live (qwen)](2026-12-05-history-fix-live.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.65 s | 6/6 interruptions saved whole, no spiral; but the unheard Roman tail → 7 Roman replies. Replay: heard whole sentences 0/6 collapsed, 0/6 Roman |
| Dec 5 02:25 | [Heard-sentences rule live](2026-12-05-heard-sentences-live.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.68 s (p95 0.76) | 0/15 collapsed, 0/15 Roman; one-line answers come from the persona cap, not history (replay: 2 sentences either way) |
| Dec 5 03:00 | [Last turns slow: rate limit](2026-12-05-late-turns-slow.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.84 s (p95 5.87 s) | Free-tier 8k tokens/min, not context length; backchannels still barge in via VAD |
| Dec 6 02:32 | [Rate-limit fix live](2026-12-06-rate-limit-fix-live.md) | Sarvam · Groq qwen + Cerebras fallback · Cartesia · VPIO | **0.75 s (p95 1.02 s)** | p95 5.87 → 1.02 s; 4 ITPM 429s handled; ~10 cut-offs while thinking aloud |
| Dec 6 03:18 | [Quiz run: "Arrow" spiral](2026-12-06-arrow-spiral.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.63 s (p95 1.31 s, n=8) | qwen stopped mid-sentence and copied it: "Arrow" ×3. Replay 4/5 cut; heard-only history 2/4 vs generated 0/4 → unfinished replies kept out of history. 0 cut-offs (too few quiz turns) |
| Dec 6 04:03 | [Cut-off fix live](2026-12-06-cutoff-fix-live.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.68 s (**p95 1.86 s**) | Audible cut-offs 13% → 6% (1/16), 5 more merged silently; the holds cost 0.6–1.4 s on 6/16 turns → p95 over target. Barge-in ≤ 0.5 ms. Cartesia credits ran out mid-run |
| Dec 7 (probe) | [Screen context probe](2026-12-07-context-probe.md) | – (snapshot only) | – | First system-wide AX query per process fails (-25204) → pid fallback + startup warm-up. Warm snapshots 11–15 ms; Terminal 1,455 chars, Chrome 950 |
| Dec 7 02:08 | [Screen context live](2026-12-07-context-live.md) | Sarvam · Groq qwen · Cartesia · VPIO | 0.73 s (p95 1.46 s, n=11) | Terminal grounded answers from 1.4k chars of scrollback, **0 ms critical-path wait 14/14**; empty Claude-app read → invented answer (C-021) → depth-first walk (0 → 1.5k chars) + "nothing readable" line |
| Dec 8 (probe) | [Vision probe](2026-12-08-vision-probe.md) | – (snapshot + Groq vision) | – | Claude app 0 → 1.49k chars (C-021 verified); capture in an 82 ms warm snapshot; Groq qwen vision **622–718 ms**, accurate |
| Dec 8 04:43 (probe) | [Vision probe, run 2](2026-12-08-vision-probe.md#run-2-0443-chrome-and-groqs-image-budget) | – (snapshot + vision) | – | Chrome hover bubble captured (10 KB) → window size filter; Groq reserves more than an image's real cost: ~1–2 images/min on free tier → Gemini 4.2–5.1 s → timeout 4 → 6 s |
