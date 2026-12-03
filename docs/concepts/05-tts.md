# 05 · TTS: text → audio, TTFB, leading silence, sentence chunking
*Taught: Day 1–3 · Code: `src/bumblebee/providers.py` (`make_tts`), `scripts/latency_compare.py tts`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
Modern TTS turns text into **acoustic tokens** or a **mel spectrogram**, then a vocoder/decoder turns that into PCM. Streaming TTS sends audio chunks as it generates. Pipecat buffers LLM tokens **until a sentence ends**, then sends that sentence, so sentence 1 plays while the LLM writes sentence 2.

## Under the hood
- **TTFB** = sending text → first audio byte.
- **Leading silence** = silence at the *start* of that audio, before the first audible sample.
- **What you hear = TTFB + leading silence.** Measure **first audible sound**, not first byte.

## Numbers to remember (warm, same 4 Hinglish replies)
| Voice | First byte | Leading silence | **First audible** |
|---|---|---|---|
| **Cartesia sonic-3.6 · Dev (male)** | 90 ms | 134 ms | **249 ms** (max 297) |
| Sarvam bulbul:v4-flash · Aayan | 202 ms | 147 ms | 351 ms (max 560) |
| Sarvam bulbul:v3 · Kavya | 206 ms | 146 ms | 355 ms |
Prices: Sarvam v4-flash ₹2.00 vs v3 ₹3.00 per 1k chars.

## In Bumblebee
Default: **Cartesia Dev** (D-014). Every provider adds ~130–150 ms of silence, so trimming it is worth ~130 ms whichever TTS we use.

## Interview questions
**Q:** Your TTS has 90 ms TTFB but users still feel lag: why? **A:** Leading silence (~140 ms) plus sentence aggregation. Measure first *audible* sample.
**Q:** Why chunk by sentence? **A:** TTS needs enough context for prosody, and waiting for the full reply wastes the LLM's generation time.

## Gotchas
- A "flash" model wasn't faster from India (v4-flash 229 vs v3 206 ms).
- Mixed script: English words written in Devanagari get mispronounced ("Mac" → "मक").
