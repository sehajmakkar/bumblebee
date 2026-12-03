"""Never speak the LLM's reasoning (C-009).

Reasoning models sometimes stream their thinking inline, e.g. "draft…</think>real answer".
Anything that reaches TTS is said out loud, so this sits between the LLM and TTS and:
  - drops everything inside <think>…</think>
  - drops a stray </think> (its text before it was already streamed; we log it)
  - holds back a trailing "<", "</th"… until we know whether it's a tag (tags split across chunks)
"""

from loguru import logger
from pipecat.frames.frames import (
    Frame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

OPEN, CLOSE = "<think>", "</think>"


class ThinkStripper:
    """Streaming filter: feed() chunks in, get speakable text out."""

    def __init__(self):
        self.inside = False
        self.pending = ""  # a possible partial tag at the end of the last chunk
        self.stray_closes = 0

    def feed(self, chunk: str) -> str:
        text, out = self.pending + chunk, []
        self.pending = ""
        while text:
            low = text.lower()
            if self.inside:
                end = low.find(CLOSE)
                if end < 0:
                    self.pending = _partial_tag(text, CLOSE)
                    return "".join(out)
                text, self.inside = text[end + len(CLOSE) :], False
                continue
            i, j = low.find(OPEN), low.find(CLOSE)
            if j >= 0 and (i < 0 or j < i):  # stray close: model never opened the block
                out.append(text[:j])
                text = text[j + len(CLOSE) :]
                self.stray_closes += 1
                continue
            if i >= 0:
                out.append(text[:i])
                text, self.inside = text[i + len(OPEN) :], True
                continue
            tail = _partial_tag(text, OPEN) or _partial_tag(text, CLOSE)
            out.append(text[: len(text) - len(tail)])
            self.pending = tail
            break
        return "".join(out)

    def flush(self) -> str:
        text, self.pending = ("" if self.inside else self.pending), ""
        self.inside = False
        return text


def _partial_tag(text: str, tag: str) -> str:
    """Longest suffix of text that is a proper prefix of tag ("</th" for "</think>")."""
    low = text.lower()
    for n in range(min(len(tag) - 1, len(text)), 0, -1):
        if tag.startswith(low[-n:]):
            return text[-n:]
    return ""


class ThinkFilter(FrameProcessor):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._s = ThinkStripper()

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._s = ThinkStripper()
        elif isinstance(frame, LLMTextFrame):
            frame.text = self._s.feed(frame.text)
            if not frame.text:
                return  # nothing speakable in this chunk
        elif isinstance(frame, LLMFullResponseEndFrame):
            rest = self._s.flush()
            if rest:
                await self.push_frame(LLMTextFrame(rest), direction)
            if self._s.stray_closes:
                logger.warning(f"🧠 dropped stray </think> ×{self._s.stray_closes} (C-009)")
        await self.push_frame(frame, direction)
