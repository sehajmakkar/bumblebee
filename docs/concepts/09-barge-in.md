# 09 · Barge-in and cancellation
*Taught: Day 3 · Used in: `src/bumblebee/transports/vpio.py`, `src/bumblebee/pipeline/bargein_meter.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Barge-in means the user can talk over the bot and the bot stops at once, like a person would. It needs three things: hearing the user over the bot's own voice (echo cancellation, concept 19), detecting speech fast (VAD), and cancelling everything downstream: LLM stream, TTS, and audio already queued for the speaker.

## Under the hood
1. Silero VAD fires "user started speaking" after **200 ms** of speech.
2. The user aggregator broadcasts an `InterruptionFrame`. It's a **SystemFrame**, so it jumps every processor's queue instead of waiting behind audio frames.
3. Each processor drops in-flight work: the LLM task is cancelled, TTS contexts are closed.
4. Our VPIO output calls `player.stop()`, which drops every scheduled buffer, so the speaker goes silent.
5. The assistant aggregator saves only what was actually spoken (word timestamps), so history matches what the user heard.

`BargeInMeter` (an observer) timestamps step 1 and the transport timestamps step 4, both on the pipeline clock.

## Numbers to remember
- VAD → speaker silent: **p50 5 ms** (5/5, Dec 4 20:20)
- From the user's first sound: ≈ **255 ms** (200 VAD + ~50 tap + 5)
- Target ≤ 200 ms from VAD: met by 40×; the real lever is `start_secs`

## In Bumblebee
- The meter counts only downstream frames: `VADProcessor.broadcast_frame()` creates two instances (up + down), which logged a fake row before every real one (C-014).
- A barge-in with no transcribed words = likely false (noise, cough). Short backchannels ("हाँ") can still interrupt via the transcript, ~1 s late: Day 5 filter.
- `EmptyReplyGuard` treats an interruption as "spoke": silence after a barge-in is correct.

## Code pointers
- `src/bumblebee/transports/vpio.py`: `InterruptionFrame` → `player.stop()` → `on_flush`
- `src/bumblebee/pipeline/bargein_meter.py`
- `scripts/bargein_report.py`

## Interview questions
**Q:** Where does barge-in latency go?
**A:** Almost all of it is detection: the VAD needs ~200 ms of speech to avoid triggering on noise. Silencing is a queue flush, single-digit ms. So you tune the detector, not the cancel path.

**Q:** How do you avoid false barge-ins?
**A:** Echo cancellation so the bot doesn't hear itself, a minimum speech duration, and a backchannel filter so "haan/hmm" while the bot talks doesn't count as a turn.

## Gotchas
- Interrupted replies leave fragments in history ("मैं Bumble"); the model may copy them.
- An interruption cuts mid-word; the next reply must not continue the old one.
