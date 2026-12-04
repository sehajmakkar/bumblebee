"""Save each thing you say as a WAV clip, for the Hinglish STT benchmark (opt-in).

`BUMBLEBEE_CAPTURE=1 uv run bumblebee` → bench/stt/audio/session-<run>/NNN.wav + manifest.jsonl
(gitignored: your voice stays on this Mac). Instead of a separate recording session, normal
use builds the benchmark set; `bench/stt/run.py` then transcribes, reviews and scores it.

A clip = one VAD speech segment, exactly the 16 kHz audio the STT heard (after VPIO echo
cancellation): from VAD start minus a pre-roll (VAD fires ~200 ms after you start) to VAD
stop plus a short tail. The live Sarvam transcript is kept in the manifest for reference.
WAV writes run in a worker thread (no file I/O on the event loop).
"""

import asyncio
import json
import wave
from collections import deque
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import (
    CancelFrame,
    EndFrame,
    Frame,
    InputAudioRawFrame,
    TranscriptionFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


def _write_wav(path: Path, pcm: bytes, rate: int):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(pcm)


class TurnCapture(FrameProcessor):
    def __init__(
        self,
        out_dir: Path,
        *,
        pre_roll_secs: float = 0.4,
        tail_secs: float = 0.15,
        min_secs: float = 0.4,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._dir = out_dir
        self._pre, self._tail, self._min = pre_roll_secs, tail_secs, min_secs
        self._rate = 16_000
        self._ring: deque[bytes] = deque()
        self._ring_bytes = 0
        self._clip: list[bytes] | None = None  # recording
        self._tail_left = 0  # bytes still to record after VAD stop
        self.clips: list[dict] = []
        self._writes: set[asyncio.Task] = set()

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, InputAudioRawFrame):
            self._rate = frame.sample_rate
            self._on_audio(frame.audio)
        elif direction == FrameDirection.DOWNSTREAM:
            if isinstance(frame, VADUserStartedSpeakingFrame):
                if self._clip is not None:  # spoke again inside the tail: close the old clip
                    self._close()
                self._clip, self._tail_left = list(self._ring), 0
            elif isinstance(frame, VADUserStoppedSpeakingFrame) and self._clip is not None:
                self._tail_left = int(self._tail * self._rate) * 2
            elif isinstance(frame, TranscriptionFrame) and self.clips:
                c = self.clips[-1]  # transcripts arrive after VAD stop: the latest clip
                c["live"] = f"{c.get('live', '')} {frame.text}".strip()
            elif isinstance(frame, (EndFrame, CancelFrame)):
                await self._finish()
        await self.push_frame(frame, direction)

    def _on_audio(self, pcm: bytes):
        if self._clip is not None:
            self._clip.append(pcm)
            if self._tail_left:
                self._tail_left -= len(pcm)
                if self._tail_left <= 0:
                    self._close()
            return
        self._ring.append(pcm)
        self._ring_bytes += len(pcm)
        limit = int(self._pre * self._rate) * 2
        while self._ring and self._ring_bytes - len(self._ring[0]) >= limit:
            self._ring_bytes -= len(self._ring.popleft())

    def _close(self):
        pcm, self._clip, self._tail_left = b"".join(self._clip or []), None, 0
        self._ring.clear()
        self._ring_bytes = 0
        secs = len(pcm) / 2 / self._rate
        if secs < self._min:
            return
        name = f"{len(self.clips) + 1:03d}.wav"
        self.clips.append({"clip": name, "secs": round(secs, 2)})
        task = asyncio.create_task(asyncio.to_thread(_write_wav, self._dir / name, pcm, self._rate))
        self._writes.add(task)
        task.add_done_callback(self._writes.discard)

    async def _finish(self):
        if self._clip is not None:
            self._close()
        if self._writes:
            await asyncio.gather(*self._writes, return_exceptions=True)
        if not self.clips:
            return
        lines = "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in self.clips)
        await asyncio.to_thread(self._write_manifest, lines)
        logger.info(f"🎙️ captured {len(self.clips)} clips → {self._dir}")

    def _write_manifest(self, lines: str):
        self._dir.mkdir(parents=True, exist_ok=True)
        (self._dir / "manifest.jsonl").write_text(lines)
