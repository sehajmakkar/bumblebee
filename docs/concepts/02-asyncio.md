# 02 · Python asyncio: event loop, tasks, queues, cancellation
*Taught: Day 1 · Code: `src/bumblebee/transports/vpio.py` (`_consume`, tap → `call_soon_threadsafe`), `pipeline/echo_guard.py`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
A voice agent spends almost all its time **waiting on I/O**: mic chunks, STT messages, LLM tokens, TTS audio. asyncio runs all of these on **one thread**: each task runs until it `await`s, then hands control back to the **event loop**, which wakes whichever task's I/O is ready.

## Under the hood
- **Coroutine** = pausable function (`async def`). **Task** = coroutine scheduled on the loop. **Queue** = hand-off between a producer and a consumer.
- The loop asks the OS (kqueue on macOS) which sockets are ready and resumes those tasks.
- **Cancellation:** `task.cancel()` raises `CancelledError` *inside* the task at its current `await`. Clean up, then **re-raise**. This is barge-in: cancel the LLM and TTS tasks, flush the speaker.
- **Never block the loop:** one `time.sleep(0.2)` freezes every task for 200 ms.
- Audio callbacks run on a **separate real-time thread**. Hop onto the loop with `loop.call_soon_threadsafe(queue.put_nowait, chunk)`.

## Numbers to remember
- A task switch costs microseconds. A blocked call adds its full duration to every stream.

## In Bumblebee
The VPIO tap (audio thread) → `call_soon_threadsafe` → `asyncio.Queue` → **one consumer** task, so the resampler state stays in order → Pipecat frames. Pipecat itself is an asyncio pipeline: each processor runs as tasks with queues.

## Key code
```python
def tap(buffer, _when):                      # Core Audio thread, NOT the loop
    pcm = to_int16(buffer)
    loop.call_soon_threadsafe(self._queue.put_nowait, pcm)   # safe hop onto the loop

async def _consume(self):                    # single consumer = ordered resampling
    while True:
        pcm = await self._queue.get()
        audio = await self._resampler.resample(pcm, 48000, 16000)
        await self.push_audio_frame(InputAudioRawFrame(audio=audio, sample_rate=16000, num_channels=1))
```

## Interview questions
**Q:** Why asyncio over threads for a voice pipeline? **A:** It's all I/O-bound and needs precise cancellation. One thread avoids locks, and cancellation lands at a known `await`.
**Q:** What happens if you swallow `CancelledError`? **A:** The task keeps running after barge-in. The bot keeps talking, or the pipeline hangs on shutdown.

## Gotchas
- Sync file or HTTP calls on the hot path (use `asyncio.to_thread`). Coroutines scheduled from another thread with no ordering guarantee (use one queue + one consumer).
