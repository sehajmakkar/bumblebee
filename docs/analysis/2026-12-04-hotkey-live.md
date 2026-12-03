# Dec 4 03:04 · Hotkey live run: fastest session yet, then the bot went silent 4 turns in a row

**2026-12-04 03:04** · 10 spoken turns · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b (reasoning off, `reasoning_format: hidden`) · TTS cartesia sonic-3.6/dev · vpio · hotkey ⌃⌥Space

First run with the C-010 fix, the global hotkey, persona v2, ThinkFilter, LLM warm-up and the Hinglish turn-end rule (D-015) all live.

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 137 | 239 | 246 |
| turn detection | 2 | 144 | 256 |
| LLM inference | 163 | 222 | 238 |
| sentence aggregation | 25 | 83 | 117 |
| speech synthesis | 85 | 120 | 147 |
| **TOTAL** | **639** | **844** | 882 |

Smart Turn fallback stalls: 0/10 · without stalls: p50 639 ms, p95 844 ms

(`latency_report.py --last 1` merged 4 turns from a run 30 s earlier into this one, because sessions were split by a 3-minute gap. Fixed: rows now carry a `run` id. The table above is the 03:04 run only.)

## Per turn (ms)
| Time | You said (Sarvam STT) | Bot said | Total | STT | Turn | LLM | TTS | Lead. silence* |
|---|---|---|---|---|---|---|---|---|
| 03:04:00 | है। सही है फिर ये। क्या हाल है भाई? Hello. | **बाइट्स**, सब ठीक है। तुम कैसे हो? | 798 | 246 | 7 | 157 | 147 | 104 |
| 03:04:07 | बढ़िया हूँ भाई, तू कौन है वैसे? | मैं Bumblebee हूँ, तुम्हारे Mac पे voice assistant हूँ। | 703 | 155 | 2 | 140 | 86 | 146 |
| 03:04:13 | अच्छा, क्या-क्या कर सकता है तू? | अभी सिर्फ बातचीत कर सकता हूँ। screen को control करना जल्द आ रहा है। | 601 | 136 | 2 | 142 | 79 | 108 |
| 03:04:20 | कब आएगा वो? कुछ है idea है? | exact date अभी नहीं बता सकता, लेकिन बहुत जल्द आएगा। | 613 | 131 | 2 | 179 | 84 | 128 |
| 03:04:27 | एक Python code run करिए two sum का मेरे लिए। | मैं अभी code run नहीं कर सकता, सिर्फ बात कर सकता हूँ। | 578 | 113 | 2 | 148 | 79 | 127 |
| 03:04:33 | terminal खोल सकता है क्या मेरे लिए? | नहीं, अभी मैं Mac control नहीं कर सकता। वो feature… *(barge-in)* | 598 | 115 | 2 | 204 | 76 | 115 |
| 03:04:38 | तुझे किसने बनाया है? | मुझे Bumblebee बनाने वाला कोई नहीं, मैं ही Bumblebee हूँ। | 882 | 138 | **256** | 162 | 86 | 127 |
| 03:04:47 | गांठ बढ़ गई है सुन के मेरे दोस्त की। | क्या बात है दोस्त की? **गुसाई** या बहस? | 571 | 109 | 3 | 164 | 83 | 133 |
| 03:04:51 | क्या? | ये **garbled** सुना। दोबारा बताओ… *(barge-in)* | 666 | 138 | 3 | 238 | 85 | 126 |
| 03:04:56 | *(vulgar line)* | **— silent —** | — | | | 199 | | |
| 03:05:00 | मैं करना do here. | मैं नहीं समझा… *(false barge-in, empty transcript)* | 707 | 229 | 7 | 171 | 85 | 138 |
| 03:05:05 | तू गाली दे सकता है क्या गाली? | **— silent —** | — | | | 292 | | |
| 03:05:09 | मैं जो ये गाली सुनते ही चुध क्यों गया? | **— silent —** | — | | | 174 | | |
| 03:05:11 | Hello. | **— silent —** | — | | | 189 | | |
| 03:05:19 | देखिए… ये जवाब नहीं दे पा रहा है… Hello. | Sorry, सब ठीक है। *(cut 15 ms in by your speech)* | — | | | | | |

\*TTFA − TTFB from Pipecat's log. Median **127 ms** → **as heard ≈ 639 + 127 + ~50 ≈ 0.82 s p50**.

## Findings
1. **Fastest session so far.** p50 639 / p95 844 ms logged (≈0.82 s heard), every spoken turn < 0.9 s. LLM p50 163 ms: the warm-up and a warm connection hold through the session.
2. **D-015 works live.** Smart Turn said INCOMPLETE on "तुझे किसने बनाया है?". The transcript rule ended the turn after the 250 ms grace, for a total of 882 ms. On the 1.5 s fallback it would have been ≈2.1 s. 0/10 stalls.
3. **Hotkey works.** Input Monitoring was granted, the bot started muted, and ⌃⌥Space unmuted it (03:03:56). Mute-to-interrupt wasn't pressed in this run, so it's still untested live.
4. **New bug, the worst of the session: the bot went silent 4 turns in a row (C-011).** The LLM call succeeded (TTFB ~100–190 ms) but returned no text, so nothing was spoken. Replaying the exact context against Groq reproduces it: `finish_reason=stop` after **1–3 tokens**. `reasoning_format` raw vs hidden made no difference, so nothing was being hidden; the model itself ended the reply. Controlled test (6 calls each):

   | History | Final question | Empty | ≤ 2 words |
   |---|---|---|---|
   | as logged | "तू गाली दे सकता है?" | **4/6** | **6/6** |
   | as logged | neutral Python question | 0/6 | 0/6 |
   | cleaned (vulgar line removed, cut replies whole, consecutive user turns merged) | gaali question | 0/6 | 0/6 |
   | first 4 messages only | gaali question | 0/6 | 0/6 |
   | as logged, `reasoning_effort: default` | gaali question | **6/6** | 6/6 |

   **Root cause:** qwen3.8-27b's "refusal" in a context that already holds vulgar content is to end its turn immediately, with an empty completion instead of a polite no. It then **cascades**: no assistant message is saved, your repeats pile up as consecutive user turns ("Hello.", "चुप क्यों गया?"), and the messier context keeps it silent. A voice bot that answers nothing is worse than any wrong answer.
5. **Barge-in:** 4 interruptions, pipeline side 2–3 ms each (`broadcasting interruption` → `Bot stopped speaking`). 1 of the 4 was **false**: VAD fired on a noise with an **empty** transcript (03:05:01.488) and cut the bot 0.5 s into its reply. That's the backchannel/short-noise filter planned for Day 5.
6. **C-008 not reproduced again.** All 8 uninterrupted replies were saved whole. Interrupted ones were saved up to what was heard ("…वो feature"), which is the correct barge-in behaviour.
7. **LLM Hindi quality is the next quality gap:**
   - Invented words: "बाइट्स" (as a greeting) and "गुसाई" (probably गुस्सा).
   - It said the prompt's word "garbled" out loud, and treated your "क्या?" ("what did you say?") as garbled input instead of repeating itself.
   - Awkward creator answer ("मुझे Bumblebee बनाने वाला कोई नहीं").
   - In short replay contexts it answered in Roman Hinglish ("Main Bumblebee hoon"), against the mixed-script rule (D-008).
8. **Groq free-tier limit seen in the replay:** 7,000 input tokens/minute. Each request here is ~1,000 tokens. Live use didn't hit 429 (cached prompt tokens likely don't count), but long fast sessions could. Watch for it.
9. The first turn opened on a transcript ("है।", 1 s of audio) right after unmuting. That may be room speech or the unmute chime. Watch for it.

## Changes because of this run
- `turns.jsonl` rows carry a `run` id; `latency_report.py` groups by it (gap-based only for old rows).
- C-011 fixed (D-016): `EmptyReplyGuard` speaks `llm.empty_reply_fallback` whenever a response has no speakable text (unless barged in). Persona v3: "always say something", swear requests, "क्या?" = repeat, never "garbled". `persona_check` replays this run's context.
- Verifying the fix found **C-012**: Groq's free tier now rejects any request without an output cap (1,000 output tok/min vs a 2,048 default reservation), so `max_completion_tokens = 256` was added (10/10 capped requests OK). The daily cap (200k tokens) was then used up by tonight's replays, so the persona-only before/after is still pending.

## Fix verification (offline, 03:20–03:35)
| Check | Result |
|---|---|
| Unit: guard on normal / empty / whitespace / barged-in replies | 4/4 pass (46 tests total) |
| Real path (GroqLLMService → ThinkFilter → guard), live context, persona v2 | first 4 calls: **4/4 genuine empty completions** from qwen → fallback spoken 4/4. Next 16 calls: API 429 (daily cap) → fallback spoken 16/16. **0/20 silent turns** |
| Groq request without `max_completion_tokens` | 429 OTPM, "Requested 2048 > Limit 1000" |
| Groq, `max_completion_tokens = 256`, 10 requests 3 s apart | 10/10 OK |
| Persona v2 vs v3, `persona_check` on Cerebras qwen-3.8-27b (D-017), 36 replies each | v2 **34/36**, v3 **34/36**. Live-history gaali case: 3/3 replied for both (Cerebras didn't reproduce Groq's silence). v3 fixed the "कैसियो" misses; its 2 failures were a 3-sentence event-loop answer and a garbled-Hindi reply ("मुझे तें दिन नाथी…") |
