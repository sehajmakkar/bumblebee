# 06 · Pipecat: frames, processors, pipelines, interruptions
*Taught: Day 1 · Code: `src/bumblebee/main.py` (`build_task`), `pipeline/echo_guard.py`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
Pipecat is a chain of **processors** passing typed **frames** down a pipeline. Each processor is asyncio tasks plus a queue. Audio, transcripts, tokens and TTS audio all travel as frames.

## Under the hood
```
InputAudioRawFrame → [STT] → TranscriptionFrame → [user aggregator] → context
  → [LLM] → LLMTextFrame… → [TTS] → TTSAudioRawFrame… → [output] → speaker → [assistant aggregator]
```
- **System frames** jump the queue. `InterruptionFrame` reaches every processor: the LLM cancels, TTS drops its context, output flushes.
- **Turn strategies:** start = VAD (or transcript), stop = **Smart Turn v3** (an audio model: "done or just pausing?", 3 s fallback).
- The **assistant aggregator sits after the speaker**, so history = what was actually *spoken*, cut at a barge-in.
- `UserBotLatencyObserver` timestamps every stage and subtracts the VAD stop wait to recover your real end of speech.

## In Bumblebee
Our own pieces: `VPIOTransport` (input/output), `BotSpeechTracker` + `EchoGuardUserTurnStartStrategy` (backstop, off with AEC), `InputRecorder` (debug), provider factories.

## Interview questions
**Q:** How does Pipecat implement barge-in? **A:** VAD speech-start broadcasts an `InterruptionFrame`. Processors cancel in-flight work, and the output transport drops queued audio.
**Q:** Why put the assistant aggregator after the output transport? **A:** So the context only holds what the user heard, not the full reply the LLM wrote.

## Gotchas
- Pipecat changes fast (1.17: `PipelineWorker`, `settings=…`, turn strategies). Read the installed source, not memory.
- Stored history depends on TTS word timestamps (C-008 with Cartesia).
