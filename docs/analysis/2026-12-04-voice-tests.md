# Dec 4 00:13 & 00:20 · Voice tests (v3 Kavya → v4-flash Rahul)

## Run A · 00:13 · bulbul:v3, Kavya (female)
**2026-12-04 00:13** · 6 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 174 | 231 | 231 |
| turn detection | 4 | 2188 | 2907 |
| LLM inference | 149 | 285 | 306 |
| sentence aggregation | 14 | 25 | 26 |
| speech synthesis | 208 | 229 | 232 |
| **TOTAL** | **840** | **2919** | 3571 |

Smart Turn fallback stalls: 1/6 · without stalls: p50 774 ms, p95 952 ms

- 7 of 8 turns at 0.67–0.96 s. STT transcripts were accurate (`ये 2 PDF merge कर दोगे आप?`, `रुको रुको रुको रुको…`).
- `ठीक है, bye bye.` → INCOMPLETE → 3 s stall.
- **Backchannel barge-in:** a "हाँ।" while the bot was speaking cut the reply (transcription-triggered start). → backchannel filter (Day 5).
- Leading silence median **~178 ms** (234, 38, 267, 147, 136, 219, 57, 290).

## Run B · 00:20 · bulbul:v4-flash, Rahul (male)
**2026-12-04 00:20** · 10 turns

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 134 | 194 | 200 |
| turn detection | 3 | 2864 | 2895 |
| LLM inference | 178 | 718 | 999 |
| sentence aggregation | 40 | 166 | 187 |
| speech synthesis | 221 | 294 | 317 |
| **TOTAL** | **1063** | **3813** | 3971 |

Smart Turn fallback stalls: 3/10 · without stalls: p50 865 ms, p95 1424 ms

### Per turn (ms)
| Time | Total | STT | Turn det. | LLM | 1st sentence | TTS | Note |
|---|---|---|---|---|---|---|---|
| 00:20:44 | 1099 | 179 | 23 | 350 | 77 | 267 | first turn: cold-ish LLM |
| 00:20:52 | **3971** | 187 | **2827** | 375 | 141 | 240 | `कहाँ से हो आप?`, a complete question → INCOMPLETE |
| 00:21:04 | 764 | 135 | 2 | 138 | 84 | 202 | |
| 00:21:11 | 1026 | 123 | 2 | 270 | 187 | 242 | long first sentence |
| 00:21:20 | 865 | 134 | 3 | 181 | 30 | 317 | |
| 00:21:30 | 703 | 132 | 3 | 143 | 26 | 198 | best turn |
| 00:21:46 | **3620** | 200 | **2803** | 162 | 14 | 240 | 8 s multi-clause utterance → INCOMPLETE |
| 00:21:53 | 1563 | 114 | 3 | **999** | 50 | 196 | Groq tail spike |
| 00:22:01 | **3603** | 121 | **2895** | 157 | 28 | 199 | short exclamation → INCOMPLETE |
| 00:22:09 | 709 | 135 | 4 | 175 | — | 194 | |

### Findings
1. **Smart Turn stalls: 3/10 (30%), the worst rate on the new stack.** All three were complete turns, one of them a question ending in "?". Smart Turn v3 misreads Hindi intonation. The transcript already knows: Sarvam returns `?`/`।`/`.` on finals.
2. **Without stalls: p50 865 ms, p95 1,424 ms.** Perceived ≈ 865 + ~125 ms leading silence (v4-flash median: 149, 125, 133, 116, 119, 124, 139, 18, 156, 115) + ~50 ms tap ≈ **1.04 s**. ~~v4-flash has less leading silence than v3 (~125 vs ~178 ms)~~. **Corrected** by the controlled test in [2026-12-04-tts-first-audible.md](2026-12-04-tts-first-audible.md): both are ~147 ms.
3. **LLM tail:** p50 178 ms but one 999 ms spike, so Groq p95 is ~0.7 s.
4. **Replies too long → user cut in 4 times.** Replies ran 2–3 sentences (7–10 s of audio).
5. **Persona/LLM quality problems:**
   - Identity leak: `मैं Qwen हूँ, Alibaba की team की product हूँ` (should be Bumblebee).
   - Invented facts: `दिल से मैं बिल्कुल दिल्ली का लड़का हूँ`.
   - English words forced into Devanagari, so TTS mispronounces them: `डेवलपर्स`, `स्क्रीन`, `कंट्रोल`, **`मक` (= Mac)**, `एक्सीबिलिटी`.
   - Broken spacing: `मैंmostly`.
6. **STT: 10/10 transcripts usable**, including names, `Sarvam`, `PDF merge`, `screen`. One empty transcript from a short noise at a barge-in (harmless).

## Actions queued (in priority order)
1. Smart Turn fallback 3 s → ~1.2 s, plus **transcript-aware end of turn** (final ends in `?`/`।` and no trailing filler → end after a short grace).
2. **Persona v2:** identity = Bumblebee, English words in Latin script, one short sentence by default, no invented personal facts, calm under abuse.
3. Trim TTS leading silence (≈ −125 ms perceived) and log **perceived** latency (first audible sample).
4. Backchannel filter ("haan", "hmm", "accha" don't interrupt).
5. Voice switched to **aayan_hi_conversational** for the next run.
