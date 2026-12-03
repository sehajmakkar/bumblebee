"""Every turn speaks (C-011).

qwen3.8-27b sometimes "refuses" by ending its reply after 1–3 tokens with no text at all
(reproduced 4/6 on the Dec 4 03:04 context; 6/6 with reasoning on). In voice that is the
worst outcome: the user can't tell a refusal from a crash, repeats themselves, and the
unanswered turns pile up and make the model even more likely to stay silent.

This sits after ThinkFilter (so a reply that was *only* reasoning also counts as empty):
if an LLM response ends without one speakable character, it injects a short fallback line.
The fallback goes through TTS like any reply, so the assistant aggregator saves it to the
history too, which breaks the user-user-user pile-up.
"""

from loguru import logger
from pipecat.frames.frames import (
    Frame,
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class EmptyReplyGuard(FrameProcessor):
    def __init__(self, fallback: str, **kwargs):
        super().__init__(**kwargs)
        self._fallback = fallback
        self._spoke = True  # True = nothing to guard (no response in flight)
        self.fallbacks = 0

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._spoke = False
        elif isinstance(frame, LLMTextFrame) and frame.text.strip():
            self._spoke = True
        elif isinstance(frame, InterruptionFrame):
            self._spoke = True  # the user cut in: silence is the right answer
        elif isinstance(frame, LLMFullResponseEndFrame) and not self._spoke:
            self._spoke = True
            self.fallbacks += 1
            logger.warning("🤐 LLM returned no speakable text, speaking fallback (C-011)")
            await self.push_frame(LLMTextFrame(self._fallback), direction)
        await self.push_frame(frame, direction)
