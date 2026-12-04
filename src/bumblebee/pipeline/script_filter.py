"""Only Devanagari and Latin reach the TTS (other scripts leak in from the LLM).

Seen Dec 5: Gemini wrote "हाँ भाई, বলো, क्या करना है?" (Bengali), qwen wrote "…microtasks
приоритет (priority) मिले" (Cyrillic) and "…promise callbacks को 우선 देता है" (Korean). The
persona already says "only Devanagari and English letters"; this enforces it in code, the
same way ThinkFilter and EmptyReplyGuard enforce their rules (prompts are requests).

Character-level, so it works on streamed tokens without buffering: a foreign word split
across tokens is removed piece by piece. Runs before EmptyReplyGuard, so a reply that was
*all* foreign script still gets the fallback line instead of silence.
"""

import re

from loguru import logger
from pipecat.frames.frames import Frame, LLMFullResponseEndFrame, LLMTextFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

# Allowed: Latin (ASCII, Latin-1, Extended-A/B), combining accents, Devanagari (+ Extended),
# Vedic marks, general punctuation (dashes, quotes, ZWJ/ZWNJ), currency (₹), whitespace.
_ALLOWED = [
    (0x0000, 0x024F),  # Latin: ASCII, Latin-1, Extended-A/B
    (0x0300, 0x036F),  # combining accents
    (0x0900, 0x097F),  # Devanagari
    (0xA8E0, 0xA8FF),  # Devanagari Extended
    (0x1CD0, 0x1CFF),  # Vedic extensions
    (0x2000, 0x206F),  # general punctuation: dashes, quotes, ZWJ/ZWNJ
    (0x20A0, 0x20CF),  # currency (₹)
]
_FOREIGN = re.compile("[^" + "".join(f"\\u{a:04x}-\\u{b:04x}" for a, b in _ALLOWED) + "\\s]+")


def keep_allowed(text: str) -> tuple[str, int]:
    """(text without foreign-script characters, number of characters removed)."""
    removed = sum(len(m) for m in _FOREIGN.findall(text))
    return (_FOREIGN.sub("", text), removed) if removed else (text, 0)


class ScriptFilter(FrameProcessor):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._removed = 0
        self.total_removed = 0

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMTextFrame):
            text, removed = keep_allowed(frame.text)
            if removed:
                self._removed += removed
                if not text.strip():
                    return  # the whole token was foreign: drop it
                frame.text = text
        elif isinstance(frame, LLMFullResponseEndFrame) and self._removed:
            logger.warning(f"🔤 dropped {self._removed} non-Devanagari/Latin chars from reply")
            self.total_removed += self._removed
            self._removed = 0
        await self.push_frame(frame, direction)
