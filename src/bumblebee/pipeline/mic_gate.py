"""Mic gate: the hotkey's mute switch, right after the input transport.

Muted → mic audio frames are dropped here, so nothing reaches VAD or STT (private, and free:
streaming STT bills per audio minute). Muting while the bot talks interrupts it, using the
same InterruptionFrame path as a barge-in.
"""

from loguru import logger
from pipecat.frames.frames import Frame, InputAudioRawFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class MicGate(FrameProcessor):
    def __init__(self, muted: bool = False, **kwargs):
        super().__init__(**kwargs)
        self.muted = muted

    async def set_muted(self, muted: bool):
        if muted == self.muted:
            return
        self.muted = muted
        logger.info("🔇 muted (⌃⌥Space to talk)" if muted else "🎙️ listening…")
        if muted:
            await self.broadcast_interruption()  # stop the bot mid-sentence, drop queued audio

    async def toggle(self):
        await self.set_muted(not self.muted)

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if self.muted and isinstance(frame, InputAudioRawFrame):
            return  # swallow mic audio
        await self.push_frame(frame, direction)
