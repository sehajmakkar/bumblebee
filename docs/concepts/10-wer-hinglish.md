# 10 · WER/CER, Hinglish normalization, code-switch errors
*Taught: Day 5 (owed from Day 4) · Used in: `src/bumblebee/stt_metrics.py`, `bench/stt/run.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
**Word error rate (WER)** is the standard score for speech-to-text: how many word edits turn the transcript into the correct text, divided by the number of correct words. It exists because "sounds about right" can't be compared across providers or tracked over time.

For Hinglish, plain WER is misleading. The same spoken word has several correct spellings ("screen" / "स्क्रीन", "हाँ" / "हां", "ज़रूर" / "जरूर", "2" / "दो"). Count those as errors and you're measuring spelling conventions, not hearing. So we **normalize** first and **label** each error by type.

## Under the hood
**WER = (S + D + I) / N**
- S = substitutions, D = deletions, I = insertions: from a Levenshtein alignment of reference and hypothesis words.
- N = number of words in the reference.
- It can exceed 100% (a hallucinated paragraph is all insertions).

**CER** is the same on characters. It's kinder to Hindi, where one wrong vowel sign makes a whole word "wrong".

Worked example:
```
ref:  ये  error  क्यों  आ  रहा  है
hyp:  ये  एरर    क्यों  आ  रहा  है  ना
           S                          I     → WER = 2/6 = 33%
```
"एरर" is the right word in the wrong script, so it's a **script error**. With that forgiven: **phonetic WER** = 1/6 = 17%.

**Normalization (applied to both sides before aligning):**
1. Unicode NFC, lowercase, Devanagari digits → 0–9.
2. Drop the optional nukta on क ख ग ज फ (keep it on ड़ ढ़, where it changes the sound).
3. Chandrabindu ँ → anusvara ं.
4. Number words → digits ("दो" / "two" → 2). "3.12" stays one token.
5. Strip punctuation (। ? , …).

**Labelling errors:**
- **Script error:** a substitution where the two words are in different scripts but have the same consonant skeleton (`skeleton()`: transliterate, drop vowels and aspiration, collapse doubles: बिल्कुल / bilkul → `blkl`).
- **EN / HI error rate:** errors split by the reference word's script.
- **Switch-point error:** error rate only on words next to a language switch ("file **को** delete"). That's where code-switching models break first.

## Numbers to remember
- WER = (S+D+I)/N; can go above 100%.
- Dev-set rule of thumb: ~100 utterances / ~1,000 words before differences of a few points mean anything.
- Our benchmark: real clips from use (`BUMBLEBEE_CAPTURE=1`), references made blind (transcripts shuffled and unlabelled).

## In Bumblebee
- D-023: clips from real use, not read-aloud scripts; blind review to limit anchoring bias.
- D-013: Sarvam `saaras:v4` in `codemix` mode was picked partly *because* it writes English words in Latin, which is what the LLM and the persona expect.
- Only the aggregate table is published (`bench/stt/results/`). Audio and references stay local.

## Code pointers
- `src/bumblebee/stt_metrics.py`: `normalize()`, `align()`, `score()`, `Score.phonetic_wer`
- `bench/stt/run.py`: `transcribe` → `review` → `score --save`

## Interview questions
**Q:** Why isn't WER enough for code-mixed speech?
**A:** Hinglish has no single correct spelling: "screen" and "स्क्रीन" are both right. I normalize away spelling-only differences, then label errors by type: script errors, errors on English vs Hindi words, and errors at switch points. A provider can have a fine WER and still fail exactly where the language switches.

**Q:** How did you get references without a labelled dataset?
**A:** I captured my own speech during real use and reviewed each clip with the three providers' transcripts shuffled and unlabelled, picking or fixing the right one. That's fast, and blinding stops me from favouring the provider I already use.

## Gotchas
- Correcting a hypothesis anchors you to it: blinding helps, it doesn't remove it.
- Don't normalize away real errors: ड़ vs ड changes the word, so that nukta stays.
- Batch latency in the benchmark ≠ live streaming time-to-final (that's in `logs/turns.jsonl`).
