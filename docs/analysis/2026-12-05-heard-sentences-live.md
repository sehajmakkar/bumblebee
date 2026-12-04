# Dec 5 02:25 · "Heard sentences" history rule live: no spiral, no Roman, but answers feel one-line

**Run:** `uv run bumblebee` (Groq qwen3.8-27b) with the C-015 rule "keep the whole sentences you heard". 15 answered turns, 4 VAD barge-ins.
Stack: Sarvam saaras:v4 · Groq qwen3.8-27b · Cartesia sonic-3.6/dev · VPIO. The terminal kept only the end of the log, so just one `📝` line survives; the rest is read from the final context.

## Numbers

**2026-12-05 02:25** · 15 turns · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b · TTS cartesia sonic-3.6/dev · vpio

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 140 | 191 | 210 |
| turn detection | 3 | 4 | 4 |
| LLM inference | 201 | 268 | 270 |
| sentence aggregation | 27 | 89 | 117 |
| speech synthesis | 80 | 158 | 161 |
| **TOTAL** | **678** | **758** | 785 |

Best p95 so far (no Groq tail this time). Barge-in: 4/4 stopped, p50 4 ms.

## What we saw
- **History rule works:** e.g. `saved as first: heard 25 chars, generated 48, saved 48`: you cut in mid-sentence and history got that one whole sentence. No fragment in the final context.
- **No spiral and no Roman:** 0/15 replies collapsed, **0/15 Roman** (02:10 run: 7 Roman in a row).
- **But you had to push for content:** "और" twice, then "अरे एक-एक line क्यों बोल रहे हो? पूरा बोलो", then "ऐसे रुक क्यों जाते हो तुम बीच-बीच में?". Most replies were one sentence, some vague ("Python में scheduling थोड़ी अलग है।"). After the explicit "पूरा बोलो" it gave three sentences.

## Is the history making replies short?
Replay on Groq, 5 calls each, counting sentences:

| Prompt | Sentences (median) | Words (median) |
|---|---|---|
| "event loop क्या होता है?", no history | 2 | 26 |
| "detail में बताओ", this run's history | 2 | 29 |
| "detail में बताओ", no history | 2 | 32 |

**No.** It's ~2 sentences / ~30 words with or without the history. That's the persona: "One short sentence by default, two at most, under 25 words. Go longer only if the user asks for detail". qwen mostly ignores the "detail" exception. The persona cap is right for small talk and commands but too tight for explain-type questions.

Also in the replay: a Korean word ("우선") in a Devanagari reply, the same kind of script slip as Gemini's Bengali "বলো".

## Decision
- Keep the heard-sentences rule (C-015 resolved pending more runs).
- Persona: answer explain/what-is/how questions in 2–3 sentences, and "detail"/"समझाओ" in 4–6; keep one line for chit-chat and confirmations. Re-check the 256-token cap (Devanagari ≈ 50–80 words) before allowing 4–6 sentences. Measure with a length check in `persona_check`.
- "और" on its own as a full user turn = "go on". Feeds the Day 5 endpointing/filler work.

## Follow-up: persona v5 length rules (Dec 5)
Persona now matches length to the question: one line for small talk, 2–3 short sentences (< 50 words) for explain questions, 4–5 (< 90 words) for "detail"/"समझाओ", and "और" = continue with new points. Groq, single message, 4–5 calls each (`scratchpad/len_check.py`):

| Question | Old persona | v5, cap 256 | v5 (< 90 words), cap 400 |
|---|---|---|---|
| small talk | 1 sentence | 1 sentence, 5 words | 1–2 sentences, 11 words |
| "event loop क्या होता है?" | 2 sentences, 26 words | 3–4 sentences, 59 words | 3–6 sentences, 69 words |
| "detail में समझाओ" | 2 sentences, 32 words | **3/3 cut at 256 tokens** (finish = length) | 4/4 complete, 98 words, max 244 tokens |

- The 256-token cap would have cut "detail" answers mid-sentence (spoken cut-off, C-015-shaped). Caps raised to 400 on Groq, Cerebras and Gemini, still under Groq's 1,000 output tokens/min.
- qwen overshoots the word limits a bit (explain median 69 vs "< 50"). Acceptable for now; check live.
- Other scripts keep leaking: Cyrillic "приоритет" (1/5) and Korean "우선" in replays, Bengali "বলো" on Gemini. Candidate: a stream filter that drops or flags non-Devanagari/Latin words (Day 5).
- The test burst hit Groq's free-tier limits (ITPM 7,000, OTPM 1,000); run long replays on Cerebras.
