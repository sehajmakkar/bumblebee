# Dec 5 03:00 · Live run: last 3 replies took 5–7 s

**Stack:** Sarvam saaras:v4 · Groq qwen3.8-27b (free tier) · Cartesia sonic-3.6 Dev · VPIO. First live run with the backchannel filter (D-020), filler hold (D-021) and script filter (D-022).

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 127 | 370 | 672 |
| turn detection | 4 | 2359 | 2377 |
| LLM inference | 235 | 5383 | 7358 |
| sentence aggregation | 36 | 110 | 116 |
| speech synthesis | 78 | 153 | 167 |
| **TOTAL** | **842** | **5869** | 7804 |

21 turns · Smart Turn fallback stalls 3/21 · 10 barge-ins, all 2–6 ms VAD→silence (~255 ms from speech onset).

## Why the last turns were slow: rate limit, not context length
Turns 1–18: LLM 154–389 ms. Turns 19–21: **5,378 · 7,358 · 5,383 ms**. The two 5.3 s values match to the millisecond, so this is a fixed wait, not slow generation.

Probe (`ratelimit_probe.py`, one Groq call each, same persona, this run's history):

| history pairs | prompt tokens | time | tokens/min budget left |
|---|---|---|---|
| 0 | 815 | 357 ms | 7,151 / 8,000 |
| 6 | 1,157 | 207 ms | 6,004 / 8,000 |
| 21 (end of this run) | 1,880 | 313 ms | 4,140 / 8,000 |

- With budget available, the **full 1,880-token context answers in 313 ms**. Long history adds tens of ms, not seconds.
- The free tier allows **8,000 tokens/min**. Each request costs ~1,900 prompt tokens plus room for up to 400 output tokens, about 2,300 each. Turns 18–21 plus barge-in-cancelled requests landed within one minute: 4 × 2,300 > 8,000. Groq answers 429 with a retry-after; the OpenAI client inside Pipecat waits and retries silently, which shows up as a 5–7 s "TTFB".
- So history size matters **indirectly**: it grows every request's token cost, and the minute's budget runs out sooner the longer you talk. This is C-012 again (minute limit, not daily).

## Other findings
- **Backchannels still cut the bot off via VAD.** "हम्म।" and "अच्छा।" were VAD barge-ins (2 of 10), and the second one killed the event-loop explanation ("हाँ, बाकी कुछ पूछना है?"). D-020 filters only transcript-started turns; these were loud enough for VAD. The trade-off named in D-020 is the one that bit.
- **Filler hold:** "…Chrome खोलोगे। और" and "…अगर सोचें कि जैसे" waited ~2.7 s, then answered; not a cut-off.
- **Persona slips:** one full-English reply ("Yes, I know about X…"); "who made you" answered with the same line 3 times; spelling slips ("बेस्स", "काहानी", "appel").

## What next
1. History window (last ~8 exchanges) so each request stays ~1,100 tokens, plus fail fast on 429 (no silent 5 s retry) with a fallback. Measure LLM p95 over a 25-turn run before and after.
2. Backchannels on the VAD path: pause output on VAD start and resume if the transcript is a backchannel, instead of flushing (a "false interruption" resume).
3. Persona: creator line, never reply fully in English unless asked.
