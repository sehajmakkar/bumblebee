# Dec 4 20:20 · Barge-in live run: 5/5 interruptions silenced in ≤ 5 ms after VAD

**2026-12-04 20:20** · 13 answered turns · STT sarvam saaras:v4 · LLM **cerebras** qwen-3.8-27b (Groq daily cap spent, D-017) · TTS cartesia sonic-3.6/dev · vpio · persona v4 · first run with `BargeInMeter`

## Barge-in (`scripts/bargein_report.py`)
| Metric | Value |
|---|---|
| VAD barge-ins | 5 (0 without words) |
| VAD start → speaker silent | p50 **5 ms**, max 5 ms |
| From your first sound (est. +200 ms VAD start_secs +~50 ms tap) | p50 **≈ 255 ms** |
| ≤ 200 ms from VAD | **5/5** |
| Interruptions that failed to stop the bot | 0 |

What you said over the bot: "मतलब JavaScript में बताना…" 5.0 · "Python में भी same होता है क्या?" 4.7 · "अरे!" 4.7 · "World की party चल रही है।" 4.8 · "क्या चल रहा है…" 2.4 ms.

## Latency (`latency_report.py --md`)
| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 168 | 303 | 356 |
| turn detection | 3 | 6 | 7 |
| LLM inference | 404 | 905 | 1055 |
| sentence aggregation | 8 | 27 | 35 |
| speech synthesis | 85 | 147 | 149 |
| **TOTAL** | **920** | **1438** | 1639 |

0/13 Smart Turn stalls. Same model on Groq (03:04): LLM p50 163 ms, total p50 639 ms. **Cerebras costs ~+240 ms LLM at p50 and has a long tail (1.05 s)**, which confirms D-017: Groq for live, Cerebras for evals.

## Findings
1. **Barge-in is fast on the bot's side.** Flushing VPIO (`player.stop()`) takes 2–5 ms after VAD fires. The whole barge-in budget as you feel it (~255 ms) is the 200 ms VAD `start_secs` wait plus the tap block. The only lever left is `start_secs`, and lowering it buys speed at the cost of more false barge-ins (coughs, "हाँ").
2. **Meter bug found and fixed in the same session.** The first log had a fake "None ms, no words" row before every real one. Root cause: `VADProcessor.broadcast_frame()` sends **two** `VADUserStartedSpeakingFrame` instances (upstream + downstream), and both are `first_push`. The second closed the first as an empty barge-in. Fix: the meter counts downstream frames only (+1 regression test). The 5 artifact rows were dropped from this run's log (backup kept outside the repo).
3. **Backchannels interrupt the bot through a side door.** "हाँ।" (20:22:13) and "धन्यवाद।" (20:22:14) stopped the bot via `TranscriptionUserTurnStartStrategy`: VAD missed the short word, then the transcript arrived ~1 s later and triggered the interruption. The meter doesn't see these (no VAD frame). That's two problems for the Day 5 backchannel filter: a "हाँ" while the bot speaks shouldn't cut it, and when it does, it cuts ~1 s late.
4. **C-011 is a model trait, not a Groq one.** Cerebras qwen returned 2 empty completions in this run's cluttered history (fragments + consecutive user turns). The guard spoke the fallback both times: 0 silent turns.
5. **Interrupted replies poison the history.** Correctly saved only up to what was heard (C-008 behaviour), but that leaves fragments like "मैं", "मैं Bumble", "`asyncio` use hot" and back-to-back user turns. The model then copies them: mid-sentence Roman ("Jab main kaam khatam hota"), backticks read aloud, one-word replies ("हैप्पी" to a garbled transcript "कृष्ण दीपोत्सव"). Day 5 candidate: mark interrupted replies in the context (e.g. append "—") so the model knows they were cut, not finished.

## Changes because of this run
- `BargeInMeter` ignores upstream broadcast copies (`tests/test_bargein_meter.py::test_broadcast_upstream_copy_ignored`).
