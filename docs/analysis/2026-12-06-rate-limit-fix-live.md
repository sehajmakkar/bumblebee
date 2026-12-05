# Dec 6 02:32 · Live run after the rate-limit fix (D-024): tail gone, cut-offs exposed

**Stack:** Sarvam saaras:v4 · Groq qwen3.8-27b (free tier) + Cerebras fallback · Cartesia sonic-3.6 Dev · VPIO. 5 min, 30 logged turns: small talk, RAG vs fine-tuning, event loop, then a mock JS interview (you answering out loud). `BUMBLEBEE_CAPTURE` was off, so no benchmark clips.

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 134 | 221 | 282 |
| turn detection | 3 | 258 | 266 |
| LLM inference | 207 | 494 | 904 |
| sentence aggregation | 34 | 112 | 188 |
| speech synthesis | 95 | 147 | 190 |
| **TOTAL** | **750** | **1016** | 1309 |

## Before vs after D-024
| | Dec 5 03:00 (before) | Dec 6 02:32 (after) |
|---|---|---|
| turns | 21 | 30 |
| V2V p50 | 842 ms | **750 ms** |
| V2V p95 | 5,869 ms | **1,016 ms** |
| V2V max | 7,804 ms | 1,309 ms |
| LLM p95 | 5,383 ms | 494 ms |
| Smart Turn stalls | 3/21 | 0/30 |
| Groq 429s | 3, hidden as 5–7 s waits | 4, all **ITPM**, answered by Cerebras in 426–904 ms |

- The open question from Dec 5 is settled: the limit is **input tokens per minute (ITPM)**, not output. All 4 hit during rapid-fire turns 3–4 s apart ("और Claude की", "और GPT की", "और किसकी?"). Retry-after was 1–5 s.
- Phase 2 latency targets are now met on this run: **p50 750 ms < 1.0 s, p95 1,016 ms < 1.5 s**, barge-in 4.7–5.4 ms (10 events).

## New problem: it cuts you off while you think (≈10 times)
Counted by hand from the log: you started talking again within 0.1–0.9 s of the turn being closed.

| # | Turn closed on | How | You continued with |
|---|---|---|---|
| 1 | "ऐसा करो… interview question पूछो और मैं उसका जवाब दूँगा।" | Smart Turn COMPLETE | "और फिर तुम बताना मैंने सही से दिया।" (+0.4 s) |
| 2 | "और फिर तुम बताना मैंने सही से दिया।" | COMPLETE | "या नहीं?" (+0.25 s) |
| 3 | "नहीं, पूछो मेरे से एक interview question." | COMPLETE | "और मैं फिर जवाब दूँगा…" (+0.2 s) |
| 4 | "जितना मुझे याद है, war जो होता है।" | **transcript override** (Smart Turn said INCOMPLETE) | "वो। block scoped होता है var…" (+0.9 s) |
| 5 | "…const हम तब use करते हैं जब value change नहीं होनी चाहिए।" | COMPLETE | "और let हम तब use करते हैं…" (+0.1 s) |
| 6 | "Call apply और bind में।" | **transcript override** | "आमा" (+0.1 s) |
| 7 | "आमा" | COMPLETE | "Call तो तब use होता है।" (+0.4 s) |
| 8 | "…Call तो तब use होता है।" | COMPLETE | "जब… नहीं नहीं रुको मैं बता रहा हूँ" (+0.9 s) |
| 9 | "जब नहीं नहीं रुको मैं बता रहा हूँ" | COMPLETE | an 11 s answer (+0.9 s) |
| 10 | "Bind." | **transcript override** | "bind का बताओ।" (+0.03 s) |

- 9 of 10 happened in the 2-minute mock interview, where you think out loud with mid-sentence pauses. Normal Q&A had almost none.
- **7 of 10 are Smart Turn saying COMPLETE after only 200 ms of silence** (`stop_secs = 0.2`). 3 of 10 are our own transcript override: Sarvam ends almost every final with "।", so "ends in punctuation" isn't evidence of a finished thought. The override was added to kill the 2.4 s Smart Turn stalls (0/30 now), so removing it naively brings those back.
- Cost to you: the bot starts a reply, you talk over it, it stops (barge-in), and the two halves get merged. It sounds jumpy ("हो, बिलकुल।", "ये बताओ").
- This is the Day 5 endpointing task, now with a real failure set. We have ~250 ms of V2V headroom (750 ms p50 vs the 1.0 s target) to spend on waiting longer.

## Backchannels
- ✅ `👂` fired once: "हाँ।" said while the bot spoke was ignored, and the bot kept going.
- ❌ One VAD barge-in on "हाँ।" (02:33:54) still killed the RAG answer, then "हाँ" became its own turn. Same D-020 gap as Dec 5 (1 of 10 barge-ins this run, 2 of 10 before).

## Reply quality
- **Fallback replies are worse.** One of 3 Cerebras replies came out with broken vowel signs: "हर AI कइ अपन खास कमज़ोरी ओर ताक़त हई।". Same model weights as Groq, but different serving. Another wrote English in Devanagari ("मल्टीमोडल क्वेरीज").
- **Roman Hinglish came back once** on Groq ("Agar aapke paas latest data hai…", C-013).
- **Backticks** in replies (`var`, `let`, `call()`): markdown the persona forbids; the script filter lets it through.
- **STT errors on English terms:** "RAG" → "rack" (the bot then explained network racks), "Claude" → "Clod", "var" → "war". Good examples for the benchmark.
- English words in Devanagari again: "स्लॉट्स", "मॉड्यूल्स", "स्क्रीन".

## Measurement note
The barge-in meter marked 02:35:48 as "no words: likely false barge-in", but it was an 11 s answer whose transcript arrived 12 s later. The meter's word window is shorter than a long utterance, so that label can't be trusted for long turns.

## What next
1. Endpointing: measure the cut-off rate against `stop_secs` 0.2 / 0.4 / 0.6 and against a stricter transcript override. Keep p50 under 1.0 s.
2. Pause and resume on VAD barge-in for backchannels (D-020 gap).
3. Strip backticks/markdown in the script filter; note fallback quality in D-024.
