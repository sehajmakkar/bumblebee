# Day 2 catch-up · D-008: which script should the LLM write Hinglish in? (Dec 4)

**Method:** `uv run python scripts/tts_script_check.py`. 4 typical replies, each written 3 ways (**roman**, **mixed** = Hindi Devanagari + English Latin, **deva** = all Devanagari incl. English words), synthesized by Cartesia sonic-3.6 Dev and Sarvam bulbul:v4-flash Aayan. Then **Sarvam STT (saaras:v4 codemix) transcribes the audio back**. Score = share of reference words recovered, matched by phonetic skeleton so script differences don't count as errors. Audio in `logs/script_check/`.

| TTS | Script | Words recovered | First audible (p50) |
|---|---|---|---|
| Cartesia Dev | roman | 95% | 277 ms |
| Cartesia Dev | **mixed** | **98%** | **259 ms** |
| Cartesia Dev | deva | 98% | 283 ms |
| Sarvam Aayan | roman | 93% | 369 ms |
| Sarvam Aayan | mixed | 93% | 343 ms |
| Sarvam Aayan | deva | 93% | 350 ms |

## Findings
1. **Script choice barely changes intelligibility** (±1 word in ~40). Mixed is best or tied on both TTS, and fastest on Cartesia.
2. The live "मक" (= Mac) mispronunciation was an **LLM spelling error**, not a TTS limit. Correctly spelled `मैक` was recovered fine. → enforce "English words in English letters" in the persona.
3. Caveat: an STT round trip is a *lenient* proxy (STT can recover an accented word). Naturalness still needs an ear check: `afplay logs/script_check/cartesia_mixed_2.wav` vs `…_deva_2.wav`.

## Decision
**D-008 → mixed script** (current rule), now stated explicitly with banned Devanagari spellings of English words in persona v2.
