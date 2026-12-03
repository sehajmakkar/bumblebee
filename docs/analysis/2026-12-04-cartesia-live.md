# Dec 4 00:36 · Live run with Cartesia TTS (Dev, male)

**2026-12-04 00:36** · 6 turns · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b · TTS cartesia sonic-3.6/dev · vpio

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 185 | 239 | 253 |
| turn detection | 4 | 2165 | 2876 |
| LLM inference | 142 | 580 | 694 |
| sentence aggregation | 36 | 55 | 58 |
| speech synthesis | 81 | 99 | 104 |
| **TOTAL** | **661** | **3006** | 3567 |

Smart Turn fallback stalls: 1/6 · without stalls: p50 658 ms, p95 1192 ms

## Compared with the Sarvam-voice sessions (p50 ms)
| Stage | 00:13 Sarvam v3 Kavya | 00:20 Sarvam v4-flash Rahul | **00:36 Cartesia Dev** |
|---|---|---|---|
| STT final | 174 | 134 | 185 |
| LLM first token | 149 | 178 | 142 |
| First sentence | 14 | 40 | 36 |
| **TTS first byte** | 208 | 221 | **81** |
| **Total** | 840 | 1,063 | **661** |
| Total without stalls | 774 | 865 | **658** |

## Per turn (ms)
| Time | Total | STT | Turn det. | LLM | TTS | Leading silence* | Note |
|---|---|---|---|---|---|---|---|
| 00:36:16 | 1324 | 253 | 29 | **694** | 104 | 147 | first Groq call of the session: cold connection |
| 00:36:22 | 665 | 185 | 3 | 136 | 83 | 129 | |
| 00:36:27 | **518** | 92 | 2 | 123 | 85 | 121 | fastest turn so far, but triggered by a stray "या।" (see 3) |
| 00:36:32 | 658 | 197 | 5 | 148 | 78 | 175 | |
| 00:36:48 | **3567** | 127 | **2876** | 237 | 79 | 150 | `यार but conceptually क्या फर्क है इनमें?`, a question → INCOMPLETE |
| 00:37:08 | 603 | 185 | 3 | 131 | 78 | 107 | |

\*Leading silence = Pipecat TTFA − TTFB from the log. Median **140 ms**.

## Findings
1. **Fastest session yet.** Logged p50 **661 ms** (best 518 ms). **As heard ≈ 658 + 140 (silence) + ~50 (VPIO tap) ≈ 0.85 s** without stalls, vs ≈ 1.06 s with Sarvam v4-flash. The live gain (~140 ms in the TTS stage) matches the offline shootout (~100 ms to first audible).
2. **Smart Turn still misreads Hindi questions:** 1/6 stalls, again on a complete question ending in "?". Same pattern as `कहाँ से हो आप?` at 00:20.
3. **Stray sound → junk turn:** a 1.2 s "या।" cut the bot's reply. The LLM then answered it with `हाँ, मैं त्वरित हो` (meaningless), and you cut in again. Backchannel/noise filter needed (≥ 2 real words or a known backchannel → don't end the bot's turn).
4. **Cold first LLM call: 694 ms.** Later calls 123–237 ms. Pre-warming Groq at startup should remove it.
5. **Confirmed: the bot's *memory* of its replies is truncated, not the audio.** Two assistant entries in the LLM history end on a comma (`Short में, List flexible,`, `List का use case homogenous data store करने का है,`), but the user confirmed the bot **spoke the full sentence**. So Pipecat's assistant aggregator (which records only what was spoken, using Cartesia's word timestamps) is losing the last words. Impact: the LLM thinks it said less than it did, which hurts follow-ups like "conceptually क्या फर्क है?". → **C-008**.
6. **Language quality** (persona v2): odd Hindi (`मैं भी चमका रहा हूँ`, `चलनी,`) and a wrong fact ("list is for homogenous data").

## Decision
Keep **Cartesia sonic-3.6 · Dev** as the default TTS. It's the fastest live, pending the user's verdict on how it sounds.
