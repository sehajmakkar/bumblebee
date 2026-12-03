"""Debug: save exactly what the pipeline hears (post-transport, 16 kHz) to a WAV file.

Enable with BUMBLEBEE_DUMP_AUDIO=1. Frames are kept in memory and written once at
shutdown, so there's no file I/O on the hot path. Used to A/B transports (C-006).
"""

import wave
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import CancelFrame, EndFrame, Frame, InputAudioRawFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class InputRecorder(FrameProcessor):
    def __init__(self, path: Path, **kwargs):
        super().__init__(**kwargs)
        self._path = path
        self._chunks: list[bytes] = []
        self._rate = 16_000

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, InputAudioRawFrame):
            self._chunks.append(frame.audio)
            self._rate = frame.sample_rate
        elif isinstance(frame, (EndFrame, CancelFrame)):
            self._save()
        await self.push_frame(frame, direction)

    def _save(self):
        if not self._chunks:
            return
        self._path.parent.mkdir(exist_ok=True)
        with wave.open(str(self._path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(self._rate)
            f.writeframes(b"".join(self._chunks))
        secs = sum(map(len, self._chunks)) / 2 / self._rate
        logger.info(f"💾 saved {secs:.1f} s of pipeline input to {self._path}")
        self._chunks.clear()
