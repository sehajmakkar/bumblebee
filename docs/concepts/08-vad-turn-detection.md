# 08 · VAD and turn detection
*Taught: Day 3 · Used in: `config/default.toml [vad]`, `src/bumblebee/pipeline/hinglish_turn.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
**VAD** (voice activity detection) answers "is someone speaking right now?" frame by frame. **Turn detection** answers the harder question, "has the user *finished* their thought?". Silence alone is a bad signal in Hinglish: people pause on "matlab…", "woh…" mid-sentence. End too early and you cut them off; wait too long and the bot feels slow.

## Under the hood
- **Silero VAD:** a small neural net scoring each audio chunk 0–1 for speech. `start_secs = 0.2` (speech must last 200 ms to count as started), `stop_secs = 0.2` (200 ms silence = stopped).
- **Smart Turn v3** (local model): on VAD stop, looks at the last few seconds of *audio* (prosody, intonation) and says COMPLETE or INCOMPLETE. If INCOMPLETE, the turn waits up to the fallback (3 s → **1.5 s**).
- **Our rule (D-015):** Smart Turn under-calls Hindi questions as INCOMPLETE. So if the final transcript ends in `?`, `।` or `.` and doesn't end on a filler, end the turn after **0.25 s** more silence.

```mermaid
flowchart LR
    v[VAD stop 200 ms] --> st{Smart Turn}
    st -->|COMPLETE| go[end turn]
    st -->|INCOMPLETE| tr{transcript ends ?/।/. and not a filler}
    tr -->|yes, +0.25 s| go
    tr -->|no| fb[wait up to 1.5 s] --> go
```

## Numbers to remember
- VAD start/stop 200 ms each; Smart Turn decision ~2–10 ms on the M4
- Stalled Hindi turn: 882 ms with D-015 (Smart Turn said INCOMPLETE)
- Smart Turn stalls: 30% on Hindi before D-015 → 0/10 and 0/13 after

## In Bumblebee
`HinglishTurnStopStrategy` extends Pipecat's turn-analyzer stop strategy. Filler-aware endpointing and the false-cutoff curve are Day 5 (concept 12).

## Code pointers
- `src/bumblebee/pipeline/hinglish_turn.py`
- `config/default.toml`: `[vad]` start/stop secs, `smart_turn_fallback_secs`, `transcript_grace_secs`

## Interview questions
**Q:** Why not just use a longer silence timeout?
**A:** It adds that wait to every turn. 700 ms of silence threshold puts V2V over a second before the LLM even starts. A turn model + transcript cues lets you end fast when the thought is complete and wait only when it isn't.

**Q:** VAD vs turn detection?
**A:** VAD is "sound or not" per frame; turn detection is "done or not" per utterance, using prosody and text.

## Gotchas
- The transcript arrives after VAD stop, so a transcript rule needs a small grace window, not zero.
- A trailing filler ("toh…") with a `.` from STT must not end the turn.
