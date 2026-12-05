# Day 5 · 2026-12-06 · Voice depth exit: rate limits, cut-offs, STT numbers

## Plan
- Concepts: #12 endpointing (silence vs semantic vs prosody, the latency/cut-off trade-off), #10 WER + Hinglish normalisation (owed from Day 4), #11 why Whisper struggles with code-switching (short).
- Tasks:
  - [x] Live check run of the rate-limit fix *(done when: V2V p95 < 1.5 s; result: p95 5,869 → 1,016 ms, 4 ITPM 429s answered by Cerebras)*
  - [ ] Cut-offs while thinking aloud *(done when: likely cut-offs ≤ 5% of turns on a live run, V2V p50 still < 1.0 s; before: ~10/30 by hand)*
  - [ ] Backchannel pause/resume on VAD barge-in *(done when: 0/10 backchannels kill a reply, real barge-in still ≤ 200 ms)*
  - [ ] STT benchmark numbers from captured clips *(done when: WER/CER/code-switch table for Sarvam, Deepgram, Whisper)*
- Midday post hook (`/post`): tail latency 5.9 s → 1.0 s; it was the free-tier ITPM limit hidden behind the SDK's silent retry, not context length (313 ms for the full context).
- Evening post hook (`/wrap`): the WER table on my own Hinglish.

## Built
-

## Learned
-

## Broke
- Symptom → cause → fix (link C-###)

## Numbers
| Metric | Value | How measured |
|---|---|---|
|  |  |  |

## Next
-
