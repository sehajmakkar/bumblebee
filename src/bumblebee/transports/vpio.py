"""Pipecat transport on Apple Voice Processing I/O: macOS's built-in echo cancellation (D-012).

Why: PyAudio opens the mic and the speaker as two unrelated streams, so nothing can subtract
the bot's voice from the mic, and the bot hears itself (C-003). Here ONE AVAudioEngine owns
both directions. With voice processing on, macOS knows exactly what it is playing (the
"far-end reference") and its adaptive filter removes that from the mic: the same AEC
FaceTime uses. It also adds noise suppression and AGC.

    Pipecat output ─► AVAudioPlayerNode ─► mixer ─► speaker ──(air leak)──┐
                              │ reference                                  ▼
    Pipecat input ◄─ 16 kHz ◄─ resample ◄─ tap ◄─ inputNode [VPIO: mic − echo]

Known cost (C-004): AVAudioEngine taps deliver 100 ms blocks (measured), so captured
audio arrives up to 100 ms late. The fix is a raw VPIO AudioUnit or the Swift app.
"""

import asyncio
import time

import AVFoundation as AV
import numpy as np
from loguru import logger
from pipecat.audio.utils import create_stream_resampler
from pipecat.frames.frames import (
    Frame,
    InputAudioRawFrame,
    InterruptionFrame,
    OutputAudioRawFrame,
    StartFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessorSetup
from pipecat.transports.base_input import BaseInputTransport
from pipecat.transports.base_output import BaseOutputTransport
from pipecat.transports.base_transport import BaseTransport, TransportParams

LEAD_SECS = 0.06  # how far ahead of the speaker we schedule audio (smaller = faster interrupt)


class _VoiceEngine:
    """One AVAudioEngine shared by input and output, which is what makes AEC possible."""

    def __init__(self, out_rate: int, agc: bool = False):
        self.engine = AV.AVAudioEngine.alloc().init()
        # Order matters (C-005): the mixer→output link must exist BEFORE voice processing is
        # enabled, otherwise the output unit fails to initialize (-10875) on engine start.
        self.mixer = self.engine.mainMixerNode()
        self.input = self.engine.inputNode()
        ok, err = self.input.setVoiceProcessingEnabled_error_(True, None)
        if not ok:
            raise RuntimeError(f"Voice processing unavailable: {err}")
        # AGC keeps boosting quiet audio, which pumps room noise up in the pauses between words.
        # STT and turn models are trained on natural levels, so it's off unless asked for (C-006).
        self.input.setVoiceProcessingAGCEnabled_(agc)
        try:  # VPIO ducks other apps' audio (music) hard by default, so keep that minimal
            self.input.setVoiceProcessingOtherAudioDuckingConfiguration_(
                (False, AV.AVAudioVoiceProcessingOtherAudioDuckingLevelMin)
            )
        except Exception as e:  # older macOS: ducking stays at the default
            logger.debug(f"VPIO ducking config not applied: {e}")

        self.player = AV.AVAudioPlayerNode.alloc().init()
        self.engine.attachNode_(self.player)
        fmt = AV.AVAudioFormat.alloc()
        self.out_format = fmt.initWithCommonFormat_sampleRate_channels_interleaved_(
            AV.AVAudioPCMFormatFloat32, out_rate, 1, False
        )
        self.engine.connect_to_format_(self.player, self.mixer, self.out_format)
        self.in_format = self.input.outputFormatForBus_(0)  # 48 kHz, N identical processed chans
        self._running = False

    def start(self):
        if self._running:
            return
        self.engine.prepare()
        ok, err = self.engine.startAndReturnError_(None)
        if not ok:
            raise RuntimeError(f"AVAudioEngine failed to start: {err}")
        self.player.play()
        self._running = True
        logger.info(
            f"🎧 VPIO engine running (echo cancellation ON, AGC "
            f"{'ON' if self.input.isVoiceProcessingAGCEnabled() else 'OFF'}), mic {self.in_format}"
        )

    def self_test(self):
        """Start and stop once so a broken audio setup fails fast, before the pipeline runs."""
        self.start()
        self.stop()

    def stop(self):
        if self._running:
            self.player.stop()
            self.engine.stop()
            self._running = False


class VPIOInputTransport(BaseInputTransport):
    def __init__(self, engine: _VoiceEngine, params: TransportParams):
        super().__init__(params)
        self._eng = engine
        self._resampler = create_stream_resampler()
        self._queue: asyncio.Queue[bytes] = asyncio.Queue()
        self._consumer: asyncio.Task | None = None

    async def setup(self, setup: FrameProcessorSetup):
        await super().setup(setup)
        loop = asyncio.get_running_loop()
        hw_rate = int(self._eng.in_format.sampleRate())

        def tap(buffer, _when):  # runs on an audio thread, not the event loop (Lesson 02)
            n = buffer.frameLength()
            mono = np.frombuffer(buffer.floatChannelData()[0].as_buffer(n), dtype=np.float32)
            pcm = (np.clip(mono, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
            loop.call_soon_threadsafe(self._queue.put_nowait, pcm)

        self._hw_rate = hw_rate
        self._eng.input.installTapOnBus_bufferSize_format_block_(0, 960, self._eng.in_format, tap)

    async def start(self, frame: StartFrame):
        await super().start(frame)
        self._consumer = asyncio.create_task(self._consume())
        self._eng.start()
        await self.set_transport_ready(frame)

    async def _consume(self):
        # single consumer = resampler state stays in order
        while True:
            pcm = await self._queue.get()
            audio = await self._resampler.resample(pcm, self._hw_rate, self.sample_rate)
            await self.push_audio_frame(
                InputAudioRawFrame(audio=audio, sample_rate=self.sample_rate, num_channels=1)
            )

    async def cleanup(self):
        await super().cleanup()
        if self._consumer:
            self._consumer.cancel()
        self._eng.input.removeTapOnBus_(0)
        self._eng.stop()


class VPIOOutputTransport(BaseOutputTransport):
    def __init__(self, engine: _VoiceEngine, params: TransportParams):
        super().__init__(params)
        self._eng = engine
        self._play_until = 0.0  # monotonic time when everything scheduled so far finishes
        self.on_flush = None  # optional callback(pipeline-clock ns) after a barge-in flush
        self.on_resume = None  # optional callback() when a pause turns out to be a backchannel
        self._playing = asyncio.Event()  # cleared while paused: writes wait, frames queue up
        self._playing.set()
        self._paused_at = 0.0

    def pause(self):
        """Silence now but keep everything (D-026): VAD heard you, the words aren't in yet.

        AVAudioPlayerNode.pause() keeps the scheduled buffers (stop() drops them), and new
        writes wait, so Pipecat's queue holds the rest of the reply and it doesn't count as
        "bot stopped speaking". To the barge-in meter this is the moment of silence.
        """
        if not self._playing.is_set():
            return
        self._eng.player.pause()
        self._playing.clear()
        self._paused_at = time.monotonic()
        if self.on_flush:
            self.on_flush(self.get_clock().get_time())

    def resume(self):
        """It was a backchannel (or noise): carry on from the exact sample we paused on."""
        if self._playing.is_set():
            return
        self._eng.player.play()
        self._play_until += time.monotonic() - self._paused_at  # the scheduled audio slid
        self._playing.set()
        if self.on_resume:
            self.on_resume()

    async def start(self, frame: StartFrame):
        await super().start(frame)
        self._eng.start()
        await self.set_transport_ready(frame)

    async def write_audio_frame(self, frame: OutputAudioRawFrame) -> bool:
        await self._playing.wait()  # paused: hold the reply here (an interruption cancels us)
        samples = np.frombuffer(frame.audio, dtype=np.int16).astype(np.float32) / 32768.0
        n = len(samples)
        if n == 0:
            return True
        buf = AV.AVAudioPCMBuffer.alloc().initWithPCMFormat_frameCapacity_(self._eng.out_format, n)
        buf.setFrameLength_(n)
        np.frombuffer(buf.floatChannelData()[0].as_buffer(n), dtype=np.float32)[:] = samples
        self._eng.player.scheduleBuffer_completionHandler_(buf, None)

        # Pace like a blocking write: stay only LEAD_SECS ahead of the speaker, so an
        # interruption has little already-queued audio to throw away.
        now = time.monotonic()
        self._play_until = max(self._play_until, now) + n / frame.sample_rate
        await asyncio.sleep(max(0.0, self._play_until - now - LEAD_SECS))
        return True

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, InterruptionFrame):
            self._eng.player.stop()  # drops every scheduled buffer → silence now (barge-in)
            if self.on_flush:
                self.on_flush(self.get_clock().get_time())  # barge-in meter (Lesson 09)
            self._eng.player.play()
            self._play_until = 0.0
            self._playing.set()  # a pause ends in either resume() or this flush


class VPIOTransport(BaseTransport):
    """Drop-in replacement for LocalAudioTransport with echo cancellation."""

    def __init__(self, params: TransportParams, agc: bool = False):
        super().__init__()
        self._params = params
        self._engine = _VoiceEngine(out_rate=params.audio_out_sample_rate or 24000, agc=agc)
        self._engine.self_test()  # raises → caller can fall back to PyAudio
        self._input: VPIOInputTransport | None = None
        self._output: VPIOOutputTransport | None = None

    def input(self) -> VPIOInputTransport:
        if not self._input:
            self._input = VPIOInputTransport(self._engine, self._params)
        return self._input

    def output(self) -> VPIOOutputTransport:
        if not self._output:
            self._output = VPIOOutputTransport(self._engine, self._params)
        return self._output
