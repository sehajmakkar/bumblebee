# 07 · Measuring latency honestly: clocks, p50/p95
*Taught: Day 3 · Used in: `src/bumblebee/main.py` (turn logger), `scripts/latency_report.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Voice-to-voice (V2V) latency is the time from the user's **actual** end of speech to the first bot audio sample. It is the number users feel. It's easy to report a flattering number by starting the clock late (after VAD confirms silence) or stopping it early (when TTS sends its first byte, not when sound comes out). We measure per stage so we know *which* stage to fix, and report percentiles because averages hide the bad turns.

## Under the hood
```mermaid
flowchart LR
    A[speech ends] -->|endpointing 200 ms| B[VAD stop]
    B -->|STT ~140 ms| C[final transcript]
    C -->|turn ~3 ms| D[turn confirmed]
    D -->|LLM TTFT ~160 ms| E[first token]
    E -->|clause ~25 ms| F[first clause]
    F -->|TTS TTFB ~85 ms| G[first byte]
    G -->|leading silence ~125 ms + tap ~50 ms| H[heard]
```
- **Clocks:** `time.perf_counter_ns()` / the pipeline clock (monotonic). Wall-clock can jump (NTP), so never use it for durations.
- **p50** = median turn; **p95** = the turn that 1 in 20 are worse than. A run with p50 0.64 s and one 2.1 s stall still has a fine p50, but the stall shows in p95/max.
- Pipecat's per-stage contributions are written to `logs/turns.jsonl` with a `run` id; the report groups by run and skips fallback turns (no LLM answer = not a V2V sample).

## Numbers to remember
- Budget ≈ 950 ms: endpoint 250 · STT 150 · LLM 300 · clause 50 · TTS 150 · playback 50
- Dec 4 03:04 (Groq): **p50 639 ms, p95 844 ms**, ≈ 0.82 s as heard
- Cerebras run: p50 920 ms (LLM 404 vs 163 ms)
- TTS leading silence ~110–160 ms; VPIO tap block 100 ms (~50 ms average delay)

## In Bumblebee
"Logged" vs "heard": the logged total stops at the first TTS byte; we add leading silence + tap delay to state the as-heard number (C-004, D-014). Run ids fixed a report that merged two runs.

## Code pointers
- `src/bumblebee/main.py`: turn rows to `logs/turns.jsonl`
- `scripts/latency_report.py`: `sessions()`, `answered()`, `pct()`, `--md`

## Interview questions
**Q:** Why p95 and not the average?
**A:** Latency is long-tailed. One 2 s stall barely moves the mean of 20 turns but is the turn the user remembers. p50 says what's typical, p95 says how bad the bad turns are.

**Q:** Where does your clock start?
**A:** At the user's real end of speech, so it includes the 200 ms VAD silence wait. Starting at "VAD stopped" would hide 200 ms.

## Gotchas
- Fallback/error turns aren't V2V samples: exclude them or they flatter or skew the stats.
- Provider "TTFB" metrics can be stale after an error (a Groq 429 logged an 8.4 s TTFB on the next turn).
- Same model, different host = different latency: never mix Groq and Cerebras runs in one number.
