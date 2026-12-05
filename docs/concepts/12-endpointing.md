# 12 · Endpointing: silence vs meaning vs tone, the latency/cut-off trade-off
*Taught: Day 5 · Used in: `src/bumblebee/pipeline/hinglish_turn.py`, `src/bumblebee/pipeline/cutoff_meter.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
**Endpointing** = deciding when the user has finished their turn. It fails in two directions:
- **Too late:** the bot feels slow. This shows up in the latency breakdown.
- **Too early:** the bot cuts you off. This shows up *nowhere* unless you measure it.

On Dec 6 02:32 the median was a great 750 ms, while the bot cut the user off ~10 times in 30 turns. A good endpointer balances both, and you need a metric for each.

## Under the hood
Three signals, and production systems combine them:

| Signal | What it knows | Speed | Fails on |
|---|---|---|---|
| **Silence** (Silero VAD, `stop_secs` 0.2 s) | "quiet for 200 ms" | fast | a thinking pause looks like an ending |
| **Meaning** (the transcript) | "does the text read as finished?" | needs STT (~125 ms) | Sarvam ends almost every final with "।", so punctuation tells us little; "?" does |
| **Tone** (Smart Turn v3, audio model) | falling pitch, sentence-final prosody | ~tens of ms, local | answers in a quiz: you finish a sentence *and* keep thinking |

How we combine them:
```mermaid
flowchart LR
    s["VAD: 200 ms silence"] --> t{"Smart Turn"}
    t -->|COMPLETE| h{"holds?"}
    t -->|INCOMPLETE| g{"transcript ends in?"}
    g -->|"?"| g1["end after 0.25 s"]
    g -->|"।"| g2["end after 0.8 s"]
    g -->|"nothing"| f["fallback: end after 1.5 s"]
    h -->|"trailing filler (और, मतलब)"| w1["wait 1.0 s more"]
    h -->|"answering the bot's question, 3+ words"| w2["wait 0.6 s more"]
    h -->|none| e["end now"]
```
Any new speech cancels a wait at once.

**The trade-off in numbers:** raising VAD `stop_secs` 0.2 → 0.5 for *every* turn adds 300 ms everywhere (p50 ~1.05 s, over the 1.0 s target). So the extra wait is **targeted** at turns where pauses are likely (D-025).

**A free buffer:** after the turn closes, STT + LLM + TTS need ~450 ms before any sound plays. If you resume inside that window, the unheard reply is dropped and your two halves merge into one turn, with nothing audible.

**Measuring cut-offs:** a resume within 1.5 s of the turn closing is a likely cut-off (people don't start a new thought 0.3 s after finishing one). `bot_spoke` tells the silent case from the audible one.

## Numbers to remember
- VAD stop 0.2 s · Smart Turn fallback 1.5 s · grace 0.25 s ("?") / 0.8 s ("।") · filler hold 1.0 s · answer hold 0.6 s
- Pipeline buffer after the turn closes: ~450 ms
- Cut-off window: 1.5 s · before the fix: ~10/30 (~4 audible) · target ≤ 5% of turns
- Cost seen live (Dec 6 03:18): a "।" turn Smart Turn called INCOMPLETE took 807 ms in turn detection (V2V 1.38 s)

## In Bumblebee
- D-021 (filler hold), D-025 (targeted waits), C-016 (cut-offs while thinking aloud).
- `history_text` "unheard" case: a reply you never heard isn't saved, so a resume merges cleanly.

## Code pointers
- `src/bumblebee/pipeline/hinglish_turn.py`: `_hold_for()`, `_end_after_grace()`
- `src/bumblebee/pipeline/cutoff_meter.py`
- `src/bumblebee/main.py`: `bot_asked()`
- `config/default.toml` `[turn]`

## Interview questions
**Q:** Your latency is great. How do you know the bot isn't cutting people off?
**A:** I measure it: a user turn that starts within 1.5 s of the previous one closing is a likely cut-off, split by whether the bot had already started talking. Our latency looked great while we cut users off ~30% of the time.

**Q:** Why not just wait longer?
**A:** Every 100 ms of global wait lands on every turn. I put the extra wait only where pauses are likely: trailing fillers, and answers to the bot's own questions. The pipeline's ~450 ms startup doubles as a free window to merge resumed speech silently.

## Gotchas
- A punctuation-based rule is only as good as the STT's punctuation (Sarvam's "।" carries no information).
- A deliberate quick follow-up ("और?") also counts as a "cut-off": it's a proxy, not ground truth.
- The holds go through `report_user_turn_stopped`, so they also apply to the transcript-override path.
