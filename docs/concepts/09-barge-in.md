# 09 · Barge-in and cancellation
*Taught: Day 3, pause-then-decide Day 5 · Used in: `src/bumblebee/transports/vpio.py`, `src/bumblebee/pipeline/bargein_meter.py`, `src/bumblebee/pipeline/backchannel.py`*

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
- A barge-in with no transcribed words = likely false (noise, cough). Short backchannels ("हाँ") arriving as a transcript are filtered (D-020); loud ones VAD catches are paused, not flushed (D-026).
- `EmptyReplyGuard` treats an interruption as "spoke": silence after a barge-in is correct.

## Day 5: pause, then decide (D-026)
**Problem:** VAD knows only "speech started", with no words. Starting a turn broadcasts the `InterruptionFrame`, which cancels the LLM + TTS and drops the queued audio, so a loud "हाँ" killed the reply before the words could show it was only a backchannel. Once it's flushed there's nothing to resume. Waiting for the transcript before going silent would push barge-in from ~5 ms to ~1 s.

**Idea:** barge-in is two decisions with different deadlines. *Go silent* must be instant; *throw the reply away* can wait for the words. So make the first step reversible.

```mermaid
flowchart LR
    v["VAD: you speak<br/>while bot talks"] --> p["PAUSE speaker<br/>(~5 ms, audio kept)"]
    p -->|"transcript = हाँ / अच्छा"| r["resume from<br/>the same sample"]
    p -->|"real words"| i["interrupt:<br/>cancel LLM+TTS, flush"]
    p -->|"still talking 0.8 s"| i
    p -->|"stopped, no words 1.0 s"| r
    p -->|"reply ran out"| i
```
- `AVAudioPlayerNode.pause()` keeps scheduled buffers (`stop()` drops them).
- New audio writes wait on an `asyncio.Event`, so the rest of the reply queues inside Pipecat and doesn't count as "bot stopped speaking".
- "Interrupt" = `report_user_turn_started()`; the aggregator then broadcasts the usual `InterruptionFrame`.

```python
elif isinstance(frame, VADUserStartedSpeakingFrame) and self._player:
    if self._bot_speaking and not self.paused:
        self._player.pause()                       # silent now, nothing thrown away
        self._paused_at = time.monotonic()
        self._arm(self._max_speech, self._interrupt, "still talking")   # 0.8 s
elif isinstance(frame, TranscriptionFrame):
    if self._bot_speaking and is_backchannel(frame.text):
        await self.trigger_reset_aggregation()     # "हाँ" never becomes a turn
        if self.paused:
            await self._resume("backchannel")      # player.play(), writes unblock
    elif self.paused:
        await self._interrupt(f"words {frame.text!r}")
```

**Trade-offs:** barge-in latency is unchanged (the pause *is* the silence). A backchannel costs a 0.5–1 s gap instead of the whole reply. A short real interruption ("रुको") starts its turn at the transcript, so the *next* reply may come ~1 s later.

**Check:** why can't the pause use `player.stop()` and replay later? (Because `stop()` discards the scheduled buffers and the interruption cancels the TTS that would regenerate them: there's nothing left to replay.)

**Interview line:** "Barge-in is two decisions with different deadlines: go silent within 200 ms, but only cancel once you have the words. I made the first step reversible, pausing instead of flushing, so a 'हाँ' resumes the reply and a real interruption still sounds instant."

## Code pointers
- `src/bumblebee/transports/vpio.py`: `InterruptionFrame` → `player.stop()` → `on_flush`
- `src/bumblebee/pipeline/bargein_meter.py` (pauses that resumed are tagged `resumed: true`)
- `src/bumblebee/pipeline/backchannel.py`: `BackchannelUserTurnStartStrategy(player=…)`
- `scripts/bargein_report.py`

## Interview questions
**Q:** Where does barge-in latency go?
**A:** Almost all of it is detection: the VAD needs ~200 ms of speech to avoid triggering on noise. Silencing is a queue flush, single-digit ms. So you tune the detector, not the cancel path.

**Q:** How do you avoid false barge-ins?
**A:** Echo cancellation so the bot doesn't hear itself, a minimum speech duration, and a backchannel filter so "haan/hmm" while the bot talks doesn't count as a turn.

## Gotchas
- Interrupted replies leave fragments in history ("मैं Bumble"); the model may copy them.
- An interruption cuts mid-word; the next reply must not continue the old one.
