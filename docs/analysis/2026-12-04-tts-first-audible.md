# Dec 4 · TTS shootout on "first audible sound" (Cartesia vs Sarvam)

**Why:** "first byte" hides the silence TTS models put at the start of their audio. What the user hears is **first byte + leading silence**.
**How:** `uv run python scripts/latency_compare.py tts`, warm connections from this Mac. 4 realistic Bumblebee replies (mixed Devanagari/Roman) × 2 = 8 requests per voice, after a discarded warm-up. Leading silence = start of the audio until the first sample with |x| > 500 (≈ −36 dBFS). Samples saved to `logs/voices/*_cartesia.wav`, `*_sarvam.wav`.

| Voice | First byte p50 | Leading silence p50 | **First audible p50** | First audible max |
|---|---|---|---|---|
| **Cartesia sonic-3.6 · Dev (male)** | **90 ms** | 134 ms | **249 ms** | 297 ms |
| Cartesia sonic-3.6 · Siya (female) | 96 ms | 133 ms | 236 ms | 274 ms |
| Sarvam bulbul:v4-flash · Aayan (male) | 202 ms | 147 ms | 351 ms | **560 ms** |
| Sarvam bulbul:v3 · Kavya (female) | 206 ms | 146 ms | 355 ms | 452 ms |

## Findings
1. **Cartesia is ~100 ms faster to first audible sound** and much steadier (worst case 297 vs 560 ms).
2. **Every provider starts with ~130–150 ms of silence.** Trimming it is worth ~130 ms on *any* TTS.
3. **Correction:** the earlier claim "v4-flash has less leading silence than v3 (~125 vs ~178 ms)" (from Pipecat's TTFA log on different live sentences) doesn't hold in a controlled test. Both are ~147 ms.
4. Not measured here: Hindi pronunciation and naturalness. That's a listening judgment (samples in `logs/voices/`).

## Action
Default TTS switched to **Cartesia sonic-3.6, male voice "Dev – Friendly Host"** for the next live run. Sarvam v4-flash Aayan stays one line away in config. Decide after the live run on latency + how it sounds.
