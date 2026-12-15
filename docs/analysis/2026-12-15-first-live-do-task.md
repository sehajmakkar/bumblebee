# Dec 15 22:43: first live `do_task`, and the fallback model talking to itself

First live voice run of the agent lane, live search and PDF merge. Stack: Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 · VPIO · agent on Gemini 3.5-flash. About 5 minutes.

Two complaints from the user: the Word file never came, and the bot started reading its own thoughts aloud.

## Latency

`latency_report.py --md --last 1` (25 turns; 4 without an LLM answer excluded):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 148 | 221 | 251 |
| turn detection | 5 | 282 | 570 |
| LLM inference | 615 | 1134 | 2569 |
| sentence aggregation | 9 | 68 | 108 |
| speech synthesis | 83 | 117 | 202 |
| **TOTAL** | **1262** | **2665** | 3116 |

Target is p50 < 1000, p95 < 1500: missed. Smart Turn stalls 0/25. Likely cut-offs 6/25 (1 after the bot spoke). Barge-in ≤ 0.2 ms VAD → silence, except one 809 ms.

**Groq answered 5 of 36 LLM requests, Cerebras 31.** 13 × 429 ITPM; each one sends that request and everything in the next 7–32 s to Cerebras. Worked out from the 429 times and their retry-after, because the fallback logs nothing while it is cooling down. V2V p50: Groq turns 895 ms (n=4), Cerebras turns 1265 ms (n=21).

## What worked

| Asked | Result |
|---|---|
| Merge 2 selected PDFs, later 5 | ✅ both, 25–32 ms each |
| Delete the merged file | ✅ readback → yes → in the Trash |
| Latest OpenAI news, then a named launch | ✅ `look_up` ran both times; the second answer matched its sources, but came out in Roman and English |
| Open Notes | ✅ 2.85 s (Cerebras) |
| PDF → Word | ❌ timed out, no file |
| LinkedIn draft into Notes | ❌ right tool, refused: one job at a time |
| PNG → JPG | ❌ never started |

## Problem 1: the Word file (C-040)

The job ran for the full 180 s and was stopped. Scripts took 0.5 s of that; Gemini took the rest.

| Step | Gemini | Script | What it did |
|---|---|---|---|
| 1 | 21.3 s | 0.17 s | read the PDF text (worked) |
| 2 | 32.8 s | 0.05 s | printed `textutil` help |
| 3 | 18.1 s | 0.12 s | checked whether `textutil` reads PDFs (no) |
| 4 | 17.8 s | 0.20 s | read the same PDF again |
| 5 | 503, then > 88 s on 3.8-flash | – | no answer before the limit |

`out/` was empty: no file was lost, none was made.

**Replay, same goal on a made-up PDF: 0/3 finished**, all timed out. Gemini took 14–65 s per call. In run 2 a correct `.docx` was in `out/` and checked, but the limit hit before `finish`, so it was thrown away. Run 3 got two 503s, then one call hung until the limit.

Direct timing, one short request each, two rounds (23:05):

| Model | Round 1 | Round 2 |
|---|---|---|
| gemini-3.5-flash (ours) | 33.5 s | 34.3 s |
| gemini-3.5-flash-lite (last fallback) | 2.6 s | 6.4 s |
| gemini-3.8-flash | 503 | 503 |
| gemini-3.7-flash | 503 | 503 |

On Dec 10, 3.5-flash answered in 1.1–3.9 s, so this is Gemini being slow today, and nothing in our code reacts to slow: only to errors.

The stop was announced at 22:48:48 ("काम बहुत लंबा चल गया, रोक दिया।"), 20 s after the JPG request and without naming the job, so it sounded like the JPG had been stopped. Asked for progress at 22:47:03, the bot said it can't check: the voice brain has no view of the job.

## Problem 2: thoughts read aloud (C-041)

| Time | What went to the voice | Model |
|---|---|---|
| 22:48:10 | 959 characters, mostly English planning ("Need concise Hinglish", "No tool. Good."); ≈ 12 s heard | Cerebras |
| 22:48:32 | `[attempt failed]` → Cartesia 400, silence until the user asked "क्या हुआ?" | Cerebras |
| 22:48:39 | "[The user wants to convert PNG to JPG. I should use do_task.] … [tool: do_task]" | Cerebras |

It was the voice model's planning, not the agent's output. It arrived as normal reply text with no `<think>` tags, and ThinkFilter only knows tags. Tools were offered on all three turns; the model wrote the tool's name instead of calling it, so the JPG job never started.

The first leak was then saved to history, and the next replies copied it. Replay with neutral file names:

| Turn | Cerebras: called the tool | Groq: called the tool |
|---|---|---|
| JPG request, leaked text in history | **2/5** (others: `[tool do_task]`, `[toolCall]`, `<three_dots/>…`) | 1/2 (other: `tool_use_failed`) |
| JPG request, no history | **5/5** | 2/2 |

The first English monologue did not come back in 5 tries on Cerebras (or 2 on Groq), so it is rare and its exact trigger is unknown. "No history" also drops the other broken replies, so the replay shows that bad history does it, not that the leaked line alone does.

## Also seen

- The closing explanation ("image path या size में … टांटा") was made up from a Cartesia error visible in the terminal on screen.
- Cerebras Hindi is broken on most turns ("हो गयै", "फोडर मीं", "नहईं").
- "Sky Dive का क्या है?", a follow-up to the OpenAI news, was not searched and got a skydiving definition.
- The vision look timed out once (> 6 s) after a Groq vision 429.

## Not fixed yet

No code changed. Proposed: a per-call limit in the agent that moves to the next model, flash-lite earlier in the list (needs the 18-goal eval first), delivering a finished file at the limit, naming the job in the stop line, a job status the voice brain can read; a filter that stops planning text and tool names before the voice and history; fewer tokens per request so Groq answers (C-034).
