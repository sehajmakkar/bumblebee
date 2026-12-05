# 11 · How Whisper-style models work, and why code-switching is hard
*Taught: Day 5 (short) · Used in: `bench/stt/run.py` (the Whisper baseline)*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Whisper is OpenAI's open speech-to-text model: an **encoder–decoder transformer** trained on a very large amount of web audio paired with its transcripts. It's the default open baseline, which is why it's in our benchmark. It's good at "one language per clip". Hinglish breaks that assumption.

## Under the hood
```mermaid
flowchart LR
    a["audio, 16 kHz<br/>padded to 30 s"] --> m["log-Mel spectrogram<br/>10 ms hop → 3,000 frames<br/>(128 bins in large-v3)"]
    m --> e["encoder<br/>conv ↓2 → 1,500 positions"]
    e --> d["decoder (autoregressive)<br/>&lt;|sot|&gt; &lt;|hi|&gt; &lt;|transcribe|&gt; … text tokens"]
```
1. **Fixed 30 s window.** Every input is padded or cut to 30 s, so a 2 s command still pays for 30 s of encoder work. That's why Whisper is a batch model, not a streaming one.
2. **The decoder is prompted with special tokens:** start, *one language tag*, the task, timestamps or not. Then it writes text token by token, like an LLM.
3. **One language tag per window.** It's predicted once (or forced, as we do with `language="hi"`), then everything after it is decoded as if it were that language.

**Why code-switching is hard:**
- **One tag for a mixed sentence.** Forced to "hi", English words come out in Devanagari ("स्क्रीन", "फाइल"). Left on auto, it may pick "en" and write Hindi in Roman letters, or translate.
- **Training data is mostly one language per clip,** and transcripts of Hinglish on the web are spelled inconsistently. The model never learned a stable convention for "Hindi in Devanagari, English in Latin".
- **Tokenizer cost:** byte-level BPE built mostly for English. A Devanagari character is 3 bytes in UTF-8, so Hindi needs many more tokens per word: a slower decoder and more places to go wrong.
- **Hallucination:** on silence or noise the decoder can still produce fluent text (it's a language model), e.g. repeated phrases.

Sarvam's `codemix` mode is trained and decoded for exactly this mix, and it streams.

## Numbers to remember
- 30 s window · 16 kHz · 10 ms hop → 3,000 frames → 1,500 encoder positions.
- large-v3 ≈ 1.55B params; **large-v3-turbo** (our baseline) keeps the encoder and cuts the decoder from 32 layers to 4 (≈ 0.8B): much faster decoding.
- On this Mac (mlx, Apple GPU): first call ~5.3 s (model load), then ~1.1 s per clip. That's why the benchmark does an untimed warm-up.

## In Bumblebee
- The Whisper baseline runs locally with `language="hi"`, so the **script-error** column (concept 10) is where it should lose most.
- Not used live: no streaming, ~1 s per clip vs Sarvam's ~125 ms time-to-final after VAD stop.

## Code pointers
- `bench/stt/run.py`: `whisper()` (mlx-whisper, `mlx-community/whisper-large-v3-turbo`)

## Interview questions
**Q:** Why does Whisper struggle with Hinglish?
**A:** It decodes each 30 s window under a single language tag, and its training data is mostly monolingual. Forced to Hindi, it writes English words in Devanagari; on auto it may pick English and romanize or translate. A code-mix model like Sarvam's is trained for both scripts in one sentence.

**Q:** Why not use Whisper for live voice?
**A:** It's a batch model over a 30 s window, so you transcribe after the user stops, not while they speak. Streaming models give a final transcript ~100–300 ms after speech ends.

## Gotchas
- Forcing `language="hi"` doesn't make it code-mix aware; it just fixes the script.
- Time the first call separately: it includes model loading.
