# Dec 4 23:47 (Groq) + 23:49 (Cerebras) · Replies shrink as the chat goes on: barge-in fragments, not length or quota

## What you saw
"The longer the conversation, the less the bot says." Both runs, reply by reply (TTS input = the LLM's whole output):

**Groq qwen3.8-27b (23:47)**
| # | You | Bot | |
|---|---|---|---|
| 1–5 | greeting, STT questions | full sentences | ok |
| 6 | screen पे English… | "अभी नहीं कर सकता भाई, स्क्रीन देखना जल्द आ रहा है।" | **you barged in** → saved "अभी नहीं कर सकता भाई," |
| 7 | तू है कौन | "मैं Bumblebee हूँ, तुम्हारे Mac पर चलने वालا voice assistant।" | **barged in** → saved "…चलने वालا" |
| 8 | किसने बनाया | "मैं सिर्फ Bumblebee" | collapsed (not interrupted) |
| 9 | तू है कौन | "मैं B" | collapsed |
| 10 | मेरा नाम | "तुमने" | collapsed |
| 11 | क्या कह रहा | "त" | collapsed |

**Cerebras qwen-3.8-27b (23:49)**: 3/3 full replies, then one barge-in ("PipeCat एक framework है जो दो-sided audio streams join"), then "HTTP", "ST", empty (fallback), "Sorry", "हम": **5/5 collapsed**.

All requests returned 200 in ~100–470 ms: no 429, so **not the Groq daily cap**. The context was ~1.5k tokens, far from any limit, so **not length** either. The collapse starts right after the first interrupted reply is saved.

## Replay (`scripts/spiral_check.py`, Groq run turn 8, 5 calls per cell)
| History | Groq qwen3.8-27b collapsed | Gemini 3.5 flash-lite collapsed |
|---|---|---|
| **logged** (interrupted replies saved as heard) | **5/5** ("मैं बस Bumblebee ह", "", "मैं", "", "मैं Bumblebee हूँ") | 0/5 |
| **full** (interrupted replies saved as the LLM wrote them) | **0/5** | 0/5 |
| **dropped** (interrupted assistant turns removed) | 3/5 (3 empty; one leaked `<think>`) | 0/5 |

Collapsed = < 4 words or no sentence-ending punctuation.

## Why
qwen3.8-27b with reasoning off follows the *shape* of its own earlier turns more than the system prompt (same mechanism as C-011 empty replies and C-013 Roman drift). Pipecat saves an interrupted reply as only what was spoken, so the history gains assistant turns that stop mid-sentence. The model copies that: its next reply stops early, that reply is saved too, and each turn teaches the next to be shorter. Hence "मैं सिर्फ Bumblebee" → "मैं B" → "त". Dropping the fragments isn't enough (it leaves back-to-back user turns, the C-011 trigger). Saving the full text fixes it 5/5.

Gemini 3.5 flash-lite didn't collapse in any variant (0/15): a stronger model ignores the fragments. Its latency in this script was 1.0–9.8 s **total per non-streamed call, with a new connection each time**, so that's not a TTFT number. A live run (`BUMBLEBEE_LLM=google`) will measure real first-token latency. Groq times above 4 s in this script include 429 back-off (8k tokens/min), not model speed.

## Answers
- **Groq or Cerebras?** Neither: same weights, same spiral. Cerebras broke after 1 fragment, Groq after 2, which is too few runs to call a difference.
- **Quota?** No. Every request succeeded; a cap shows up as 429 + the fallback line.
- **Local model?** Free, but this is the model's behaviour, not hosting. A local qwen would spiral the same way, and the smaller sizes that fit an M4 Air follow instructions worse. Latency on the Air is unmeasured.
- **Paid plan?** Groq's paid tier only lifts limits; same model, same spiral. Paying for a stronger model (Gemini) fixes the collapse in replay, if its live latency is acceptable.

## Fix options (for the Day 5 LLM work, or sooner)
1. Save the full LLM text for interrupted replies (0/5 collapse on Groq). Trade-off: history then contains words the user didn't hear. For 1–2 sentence replies that's a small cost.
2. Switch the live LLM to a stronger model if its measured V2V stays < 1 s.
