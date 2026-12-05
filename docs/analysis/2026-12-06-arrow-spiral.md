# Dec 6 03:18 · Quiz run: replies collapse to "Arrow"

**Run:** `2026-12-06T03:18:29` · 8 turns, ~75 s · Sarvam saaras:v4 · Groq qwen3.8-27b · Cartesia sonic-3.6/dev · VPIO · `BUMBLEBEE_CAPTURE=1` (10 clips).
**Code:** cut-off fix (D-025) and cut-off meter in; the backchannel pause (D-026) was **not** in this run yet (turns still started by `VADUserTurnStartStrategy`).

## Latency
| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 124 | 163 | 171 |
| turn detection | 2 | 736 | 807 |
| LLM inference | 171 | 179 | 180 |
| sentence aggregation | 24 | 54 | 63 |
| speech synthesis | 85 | 87 | 87 |
| **TOTAL** | **626** | **1310** | 1375 |

- p50 626 ms (Dec 6 02:32: 750 ms). The p95 is the new 0.8 s statement grace (D-025) at work: "ए भोसड़ी के।" was ended by the transcript after Smart Turn said INCOMPLETE, so turn detection took 807 ms and V2V 1,375 ms. That's the cost D-025 accepted; 8 turns is too few for a real p95.
- No 429s, no fallback turns.

## Cut-offs
0 resumes within 1.5 s (no `✂️` lines, `logs/cutoffs.jsonl` not written). **Not a verdict:** only one quiz answer in 8 turns. Needs a 20+ turn quiz run.

## What went wrong: the "Arrow" spiral
| # | You | Bot (as saved in history) |
|---|---|---|
| 1 | closures answer, with pauses | long correction, you interrupted → saved "लगभग सही है, लेकिन definition थोड़ी गलत है।" (heard 116 of 285 chars) |
| 2 | "अच्छा ठीक है, और और पूछो।" | "ठीक है, अगला सवाल है।" (a teaser, no question) |
| 3 | "बोलो।" | "Arrow functions और normal functions में कौन सा अइमैनेंट अंतर" (stops mid-sentence) |
| 4 | "क्या कह रहे हो?" | "Arrow" |
| 5 | "क्या?" | "Arrow functions" |
| 6 | "पूरा question बोलो ना…" | "Arrow" |
| 7 | (swore) | "शांत" |

Every short reply finished normally (`TTSStoppedFrame`, no interruption), so the LLM itself ended them.

**Replays (Groq, same persona and params):**
- Turn 3's exact context: 4 of 5 cut short with `finish_reason=stop` ("Tell", "Event Loop", "Tell me"). The same happened with `reasoning_format: raw`, so it isn't Groq hiding a reasoning block. It's the model ending early.
- Turn 2 (where it began), 4 calls each:

| History for the interrupted reply | Cut-short replies |
|---|---|
| A: only the heard sentence (today's C-015 rule) | **2/4** (one ended on Chinese "到底", one before "है?") |
| B: the reply as generated | **0/4** |

**Reading:** a teaser in history ("…थोड़ी गलत है।") invites a teaser or a fragment, and each fragment saved into history invites a shorter one. This is the same copy-your-own-shape behaviour as C-015, now triggered by an *uninterrupted* reply that stopped mid-sentence.

## Fix (7de884d)
A reply that doesn't end in । ? ! . is kept out of history (`drop_unfinished`, logged `🧹`). That leaves two user turns in a row, which `UserTurnMerger` joins ("बोलो। क्या कह रहे हो?"), so the next reply starts fresh instead of continuing "Arrow". It doesn't stop the *first* cut reply from being spoken. It stops the spiral.

**Not done, evidence too thin (n=4):** going back to saving the generated text when the heard part is only a teaser. Revisit if the `🧹` count stays high.

## Next run should show
`🧹` lines (how often qwen stops mid-sentence), no reply shorter than the one before it after a `🧹`, a 20+ turn quiz for cut-offs, and loud "हाँ" tests for D-026.
