# Dec 6 04:03 · Cut-off fix + pause-then-decide live, then Cartesia credits ran out

**Run:** `2026-12-06T04:03:33` · 16 measured turns · Sarvam saaras:v4 · Groq qwen3.8-27b · Cartesia sonic-3.6/dev · VPIO · capture on.
**Code:** D-025 targeted waits, cut-off meter, D-026 pause-then-decide, unfinished-reply guard, markdown filter (after the C-019 fix).
**Ended by:** Cartesia `402 quota_exceeded` from 04:06:57: replies generated, no audio. Turns after that aren't voice turns.

## Latency
| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 118 | 266 | 629 |
| turn detection | 4 | 1103 | 1388 |
| LLM inference | 196 | 289 | 367 |
| sentence aggregation | 32 | 76 | 110 |
| speech synthesis | 85 | 128 | 235 |
| **TOTAL** | **676** | **1857** | 2005 |

**The waits are the p95.** 6 of 16 turns waited in turn detection: 1,388, 1,008 (the 1 s trailing-filler hold), 604, 608, 608 (0.6 s answer hold / 0.8 s "।" grace) and one more. Those 6 turns are 1.2–2.0 s V2V; the other 10 are 580–843 ms. Before the waits (Dec 6 02:32): p50 750 ms, p95 1,016 ms. **p95 1.86 s is over the 1.5 s target.**

## Cut-offs
| | Dec 6 02:32 (before, by hand) | Dec 6 04:03 (meter) |
|---|---|---|
| resumed < 1.5 s after the turn closed | ~10 / 30 | 6 / 16 |
| … after the bot had started talking (audible) | ~4 / 30 (13%) | **1 / 16 (6%)** |

The 5 silent ones resumed 0.09–0.28 s after the turn closed, inside the ~450 ms the pipeline needs before any sound, so the unheard reply was dropped and the halves merged ("…आजकल? AI AI world में क्या चल रहा है?"). The only audible one resumed at 1.09 s.

**Reading:** the silent merge does most of the work, and costs nothing you can hear. The holds bought maybe a few audible cut-offs and cost ~0.6–1.4 s on 6 turns. They're longer than they need to be.

## Barge-in and backchannels (D-026)
- 5 barge-ins, all real (all had words), speaker silent **≤ 0.5 ms after VAD** (the pause is now the silence point). One was decided by `✋ paused 800 ms, then interrupted: still talking`.
- 0 pauses resumed: no loud backchannel was tested this run. **D-026 is still unproven for its main case.**

## Other observations
- An `EmptyReplyGuard` fallback ("हम्म, इसका जवाब नहीं बन पाया") after the bot said "कोई बात नहीं, ये समझा ले।" (a teaser again). The log lines around it were lost to the terminal's scrollback, so the cause is unknown.
- In the Python quiz you said "Code क्यों पढ़ने लग गए हो यार?": the bot read code out loud. The markdown filter removes backticks, not code itself.
- STT p95 266 ms, max 629 ms on one turn (Sarvam), up from ~165 ms. One slow request, not a trend yet.

## Next
1. A TTS that works: Cartesia credits are out (needs a top-up, or switch `[tts] provider = "sarvam"`, measured 351 ms first audible vs 249 ms).
2. Shorten the waits (answer hold 0.6 → 0.3 s, "।" grace 0.8 → 0.5 s) and check that audible cut-offs stay ≤ 1/16 while p95 drops under 1.5 s.
3. Loud "हाँ" while the bot explains, to test D-026.
