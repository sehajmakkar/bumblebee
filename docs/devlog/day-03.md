# Day 3 · 2026-12-04 · Phase 1 closed: 0.64 s p50, barge-in in 5 ms, and a bot that never goes silent

## Plan
- Concepts: measuring latency honestly (clocks, p50/p95), VAD + turn detection, barge-in + cancellation
- Tasks:
  - [x] Metrics observer → `logs/turns.jsonl` + `scripts/latency_report.py` (p50/p95 per stage, per run)
  - [x] Silero VAD + Smart Turn, interruptions on (with VPIO echo cancellation)
  - [x] Barge-in latency measured (VAD start → output silence), live test
  - [x] Endpointing fix for Hindi questions (D-015)
  - [x] Global hotkey ⌃⌥Space
  - [x] Phase 1 exit check
- Midday post hook (`/post`): not drafted (skipped)
- Evening post hook (`/wrap`): barge-in, 5 ms from VAD to silence

## Built
- **TTS on first *audible* sound:** the benchmark now measures leading silence. Cartesia sonic-3.6 voice Dev became the default (D-014).
- **Latency report:** a run id on every row; fallback turns excluded (no LLM answer = not a V2V sample).
- **Never speak reasoning (C-009):** Groq `reasoning_format: hidden` + a `ThinkFilter` stream backstop.
- **LLM warm-up** at startup (connection + prompt cache).
- **Hinglish end of turn (D-015):** Smart Turn v3 + a final transcript ending in `?`/`।`/`.` (not a filler) ends the turn after 0.25 s; Smart Turn fallback 3 s → 1.5 s.
- **Global hotkey ⌃⌥Space:** mute/unmute the mic (no audio reaches STT while muted); muting interrupts the bot.
- **C-010 fix:** Groq-only params go through `extra_body` (`openai_extra()`), with a regression test on the real SDK signature.
- **`EmptyReplyGuard` (C-011, D-016):** every turn speaks. If the LLM returns no speakable text, a fallback line is spoken and saved to history.
- **Groq output cap** `max_completion_tokens = 256` (C-012).
- **Cerebras qwen-3.8-27b as the eval backend** (D-017), `BUMBLEBEE_LLM` override, `persona_check` paced for 5 requests/min.
- **Persona v3 → v4:** never silent, swear requests, "क्या?" = repeat, Hindi always in Devanagari (C-013). `persona_check` gained a `roman_hindi` rule and live-context replay fixtures.
- **`BargeInMeter`:** VAD start → VPIO `player.stop()` flush, on the pipeline clock → `logs/bargein.jsonl` + `scripts/bargein_report.py`.

## Learned
- **Honest latency starts at the user's real end of speech.** Our totals include the 200 ms VAD silence wait; "as heard" adds TTS leading silence (~110–160 ms) and the 100 ms VPIO tap block (~50 ms average).
- **Barge-in has two halves:** detecting the user (VAD `start_secs`, 200 ms by design) and silencing the bot (flushing the player, ~5 ms). The first one is where the time goes.
- **An LLM's own past turns are its strongest prompt.** One Roman first reply makes the rest Roman (6/6). Guard the first reply and eval multi-turn.
- **In voice, no answer is the worst answer.** Enforce "every turn speaks" in code, not in the prompt.
- **Read rate-limit dimensions** (RPM, ITPM, OTPM, TPD). A default you never set (2,048 max output tokens) can trip one.
- **"Builds" ≠ "works":** test the exact call path. And Pipecat's `broadcast_frame()` creates two frame instances, so observers must filter by direction.

## Broke
- `</think>` spoken by TTS → qwen leaks reasoning even with reasoning off → hidden format + ThinkFilter (C-009)
- Every LLM call failed → OpenAI SDK rejected the Groq-only `reasoning_format` → `extra_body` (C-010)
- Bot silent 4 turns in a row after a vulgar line → qwen "refuses" with an empty completion, then the context cascades → EmptyReplyGuard (C-011)
- Groq 429s → no output cap (2,048 > 1,000 OTPM), then the 200k/day cap burned by replay tests → cap 256, evals on Cerebras (C-012)
- Replies stuck in Roman Hinglish → in-context pattern copying → persona v4 (C-013)
- Latency report merged two runs → gap-based grouping → run ids
- Barge-in meter logged a fake empty row before every real one → VAD frames broadcast up + down → count downstream only (C-014)

## Numbers
| Metric | Value | How measured |
|---|---|---|
| V2V p50 / p95, Groq (03:04, 10 turns) | **639 / 844 ms** (≈ 0.82 s heard) | `latency_report.py` |
| V2V p50 / p95, Cerebras (20:20, 13 turns) | 920 / 1,438 ms (LLM p50 404 vs 163 on Groq) | `latency_report.py` |
| TTS first audible sound | Cartesia Dev **249 ms** vs Sarvam Aayan 351 ms | TTS benchmark |
| First-call LLM TTFT | 253 → **155 ms** with warm-up | startup log |
| Stalled Hindi turn (D-015) | 882 ms (Smart Turn said INCOMPLETE; transcript rule ended it) | 03:04 run log |
| Smart Turn stalls | 0/10 (03:04), 0/13 (20:20) | `latency_report.py` |
| Barge-in, VAD → speaker silent | **p50 5 ms, 5/5 ≤ 200 ms** | `bargein_report.py` |
| Barge-in from first sound | ≈ 255 ms (estimate: +200 ms VAD +~50 ms tap) | `bargein_report.py` |
| Interruptions that stopped the bot | 11/11 across Dec 4 runs | run logs |
| C-011 repro (empty completions) | 4/6 on the live context; 0/6 on a cleaned one | replay script, Groq |
| Silent turns with the guard | 0/20 offline, 0 live (2/2 Groq 429s, 2/2 Cerebras empties → fallback) | real-path test + run logs |
| Persona v3 → v4 | 31/42 → **34/42**; Roman on single messages 6/39 → **3/39** | `persona_check.py`, Cerebras |
| Tests | 50 passed, 1 xfailed | `pytest` |

## Next
- Day 4: the Hinglish STT benchmark. 100 commands, recorder CLI, reference transcripts + normalizer, Sarvam vs Deepgram vs Whisper on WER/CER, code-switch errors, latency.
- Day 5 inputs from today: the backchannel filter ("हाँ" interrupts the bot via the transcript, ~1 s late), marking interrupted replies in history, and an LLM comparison for Hindi quality (Roman drift, invented words).
- Groq free tier for live dev (≈ 200 turns/day), Cerebras for evals.
