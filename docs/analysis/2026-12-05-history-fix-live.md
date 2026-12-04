# Dec 5 02:10 · History fix live on qwen: spiral gone, Roman drift carried in by unheard text

**Run:** `uv run bumblebee` (Groq qwen3.8-27b) with `reply_history.py` (C-015) on. 16 answered turns, 6 interrupted replies.
Stack: Sarvam saaras:v4 · Groq qwen3.8-27b · Cartesia sonic-3.6/dev · VPIO.

## Numbers

**2026-12-05 02:10** · 16 turns · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b · TTS cartesia sonic-3.6/dev · vpio

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 130 | 155 | 160 |
| turn detection | 4 | 260 | 260 |
| LLM inference | 193 | 1357 | 4559 |
| sentence aggregation | 23 | 103 | 121 |
| speech synthesis | 83 | 93 | 95 |
| **TOTAL** | **647** | **2039** | 5225 |

Barge-in (VAD): 5/5 stopped, p50 5 ms. Three more interruptions came from transcripts ("अच्छा।", "जी।", a side remark), ~1 s after the words.

| Interrupted reply | Heard | Saved | Case |
|---|---|---|---|
| Event loop… (2 sentences) | 56 chars | 153 | full |
| Asal mein, JS ek thread… | 55 | 159 | full |
| Bhai, code ruka nahi… | 47 | 52 | full |
| ठीक है भाई, कुछ और पूछना… | 3 | 36 | full |
| मैं आपकी Mac पर बने… (2 sentences) | 25 | 118 | full |
| हाँ, 100% Paka Hoon Bumblebee. | 9 | 30 | full |

## What we saw
- **The fix works mechanically.** 6/6 interrupted replies were saved whole; no fragment reached history. Back-to-back user turns were merged twice ("100%. 100% ना कौन हो आप?").
- **No length spiral.** After 6 interruptions, replies were still full sentences ("मैं Bumblebee हूँ, आपकी Mac का voice assistant।"). The short ones fit their question ("हाँ, पक्का।" to "पक्का पक्का ना?").
- **New problem: Roman drift (C-013) came back, and the fix carried it.** Reply 2 drifted Roman *mid-reply*: "…callback queue पर नजर रखता है, और जयब तक stack खाली है, callbacks wahan push karta hai." You heard only the Devanagari start (56 of 153 chars), but history saved the Roman tail too. The next **7 replies were Roman** ("Matlab, jeeda block hata…", "Badiya.") until the bot recovered on its own at "हाँ, हमारे बीच की बातचीत…".
- **Persona slip, turn 1:** "मैं OLLAMA के साथ चल रहा हूँ" names a (wrong) model, against the identity rule.
- **Groq tail:** from 02:11:33 the first-token time jumped to 3.8 s, 4.4 s, 1.4 s+ and 5.9 s+ (two of those were cancelled). Earlier turns with the same history were ~0.1 s. All responses were 200, so it's provider-side slowness, not a quota block. Cause unknown.
- **False endpoint:** "ठीक है, ठीक है, ठीक है, okay." ended the turn by transcript (Smart Turn said INCOMPLETE). You kept talking 0.3 s into the reply → it was cut after 3 heard chars. Data for the Day 5 endpointing eval.

## Replay: which version of reply 2 should history keep?
Context up to "non-blocking मतलब?", reply 2 saved three ways, 6 Groq calls each (`scratchpad/roman_replay.py`):

| Saved as | Collapsed (fragment / < 4 words) | Roman Hindi |
|---|---|---|
| heard fragment (old) "…बनाता है। Main thread call" | **6/6** ("मतलब JS", "Non-blocking") | 1/6 |
| full generated (current fix) | 0/6 | **4/6** |
| whole sentences you heard: "Event loop JS को non-blocking बनाता है।" | **0/6** | **0/6** |

## Decision
Saving *all* generated text fixes the spiral but also saves text you never heard, including the model's own mistakes. Better rule: **keep the whole sentences you heard**; if you heard no complete sentence, keep the first generated sentence; if there is none, drop. It matches the current fix on the original spiral context (heard "अभी नहीं कर सकता भाई," → first sentence = the full reply, 0/5) and beat both here. Roman drift at the source (a model trait, C-013) stays a Day 5 item.
