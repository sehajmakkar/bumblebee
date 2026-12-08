"""Every turn speaks (C-011).

qwen3.8-27b sometimes "refuses" by ending its reply after 1–3 tokens with no text at all
(reproduced 4/6 on the Dec 4 03:04 context; 6/6 with reasoning on). In voice that is the
worst outcome: the user can't tell a refusal from a crash, repeats themselves, and the
unanswered turns pile up and make the model even more likely to stay silent.

This sits after ThinkFilter (so a reply that was *only* reasoning also counts as empty):
if an LLM response ends without one speakable character, it injects a short fallback line.
The fallback goes through TTS like any reply, so the assistant aggregator saves it to the
history too, which breaks the user-user-user pile-up.

Barge-in race (Dec 4 23:08): when the user interrupts, the LLM service cancels its request
and its `finally:` pushes LLMFullResponseEndFrame *before* the InterruptionFrame reaches us.
That looked like an empty reply, so the fallback was spoken over the user. Fix: wait a short
grace before speaking it. An InterruptionFrame makes Pipecat cancel the frame this processor
is busy with, so a barge-in in that window kills the pending fallback. Only empty replies
pay the grace; normal replies never wait.

Tool calls (Dec 8 15:18, D-033): a reply that is only a tool call has no text by design; the
spoken reply comes from the second LLM call after the result. FunctionCallsStartedFrame is a
system frame, so it can land while End waits out the grace: checked after the wait. Speaking
the fallback there delayed the real reply ≈ 4 s and taught the model to repeat the line.
"""

import asyncio

from loguru import logger
from pipecat.frames.frames import (
    Frame,
    FunctionCallsStartedFrame,
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class EmptyReplyGuard(FrameProcessor):
    def __init__(self, fallback: str, grace_secs: float = 0.05, **kwargs):
        super().__init__(**kwargs)
        self._fallback = fallback
        self._grace = grace_secs  # live gap End → Interruption was ~1 ms
        self._spoke = True  # True = nothing to guard (no response in flight)
        self._tool = False  # this response called a tool: its words come after the result
        self.fallbacks = 0

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._spoke, self._tool = False, False
        elif isinstance(frame, FunctionCallsStartedFrame):
            self._tool = True
        elif isinstance(frame, LLMTextFrame) and frame.text.strip():
            self._spoke = True
        elif isinstance(frame, InterruptionFrame):
            self._spoke = True  # the user cut in: silence is the right answer
        elif isinstance(frame, LLMFullResponseEndFrame) and not self._spoke:
            self._spoke = True
            await asyncio.sleep(self._grace)  # an interruption now cancels this frame (see top)
            if self._tool:  # a tool call, not a refusal: the reply follows the result
                await self.push_frame(frame, direction)
                return
            self.fallbacks += 1
            logger.warning("🤐 LLM returned no speakable text, speaking fallback (C-011)")
            await self.push_frame(LLMTextFrame(self._fallback), direction)
        await self.push_frame(frame, direction)
