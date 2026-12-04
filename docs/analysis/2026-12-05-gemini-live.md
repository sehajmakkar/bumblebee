# Dec 5 01:55 · Gemini 3.5 flash-lite live: no spiral, but 2.7× slower than Groq

**Run:** `BUMBLEBEE_LLM=google uv run bumblebee`, paid key, Pipecat's `thinking_level: minimal` (logged thinking time: 0.000 s every turn).
Stack: Sarvam saaras:v4 · Gemini 3.5 flash-lite · Cartesia sonic-3.6/dev · VPIO. 9 answered turns, 3 barge-ins.
Question: does a stronger model resist the reply spiral (C-015) live, and what does it cost in latency?

## Numbers

**2026-12-05 01:55** · 9 turns · STT sarvam saaras:v4 · LLM google gemini-3.5-flash-lite · TTS cartesia sonic-3.6/dev · vpio

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 133 | 185 | 186 |
| turn detection | 6 | 11 | 13 |
| LLM inference | 1087 | 4445 | 5444 |
| sentence aggregation | 49 | 404 | 545 |
| speech synthesis | 81 | 157 | 165 |
| **TOTAL** | **1699** | **4880** | 5873 |

Barge-in: 3/3 stopped, VAD → silence p50 4 ms.

| | Groq qwen (Dec 4 03:04) | Gemini flash-lite (this run) |
|---|---|---|
| LLM p50 / max | 163 / ~300 ms | 1087 / 5444 ms |
| V2V p50 / p95 | 639 / 844 ms | 1699 / 4880 ms |
| Collapsed replies (< 4 words or cut mid-sentence) | 23:47 run: spiralled to "त" | **0/9** |

Two more requests were cancelled by barge-ins after 6.9 s and 1.1 s with no text (not in the table: no answer = not a V2V sample). Latency is the API's time to first token, not thinking.

## What we saw
- **No spiral.** History held two heard fragments ("…tuple immutable होता है जिसे change", "मैं Bumblebee हूँ, तुम्हारे Mac") and Gemini still answered every later turn in full sentences. This matches the replay (0/15 collapsed).
- **Back-to-back user turns handled.** Interrupted before any audio, three user turns ended up in a row ("ये 2 + 2 बताओ।" + "क्या कर सकता है तू?"). Gemini answered both in one reply.
- **Script slip:** "हाँ भाई, বলো, क्या करना है?" has a Bengali word (বলো) despite the persona rule "only Devanagari and English letters". Also "दो प्लस दो", "कंट्रोल" (English words in Devanagari).
- **Tail latency is the blocker:** 5.4 s and 2.9 s answers; p95 4.9 s is far outside the < 1.5 s target.

## Decision
- Gemini stays an alternate (vision/planning later, P3/P4), not the live voice LLM: the quality win doesn't pay for +1 s p50 and a 5 s tail.
- Keep qwen on Groq and fix the history instead: interrupted replies are now saved as *generated* whole sentences (`reply_history.py`, C-015). Next run: qwen with the fix, barge in 3–4 times, count collapsed replies.
