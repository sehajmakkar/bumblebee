"""Only Devanagari and Latin reach the TTS (other scripts leak in from the LLM).

Seen Dec 5: Gemini wrote "हाँ भाई, বলো, क्या करना है?" (Bengali), qwen wrote "…microtasks
приоритет (priority) मिले" (Cyrillic) and "…promise callbacks को 우선 देता है" (Korean). The
persona already says "only Devanagari and English letters"; this enforces it in code, the
same way ThinkFilter and EmptyReplyGuard enforce their rules (prompts are requests).

Markdown too (Dec 6): the persona says "no markdown or code", but a replay gave "अगला सवाल:
`var`, `let`, और `const` में क्या अंतर है?". The voice reads the symbols or stumbles on them,
and history keeps them, so the next replies copy the style. Backticks and asterisks are
dropped; "#" only when it doesn't follow a letter ("## heading" goes, "C#" stays).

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


def strip_markdown(text: str, prev: str = " ") -> tuple[str, int]:
    """(text without markdown symbols, number removed). `prev` = the character before `text`
    (the last one of the previous streamed token), so "C" + "#" keeps the "#"."""
    out, removed = [], 0
    for ch in text:
        if ch in "`*" or (ch == "#" and not prev.isalnum()):
            removed += 1
        else:
            out.append(ch)
        prev = ch
    return ("".join(out), removed) if removed else (text, 0)


def keep_allowed(text: str) -> tuple[str, int]:
    """(text without foreign-script characters, number of characters removed)."""
    removed = sum(len(m) for m in _FOREIGN.findall(text))
    return (_FOREIGN.sub("", text), removed) if removed else (text, 0)


class ScriptFilter(FrameProcessor):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._removed = 0
        self.total_removed = 0
        self._markdown = 0
        self._last_char = " "  # last character of the previous token (for "C" + "#")

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMTextFrame):
            original = frame.text
            text, md = strip_markdown(original, self._last_char)
            text, removed = keep_allowed(text)
            self._last_char = original[-1:] or self._last_char
            self._markdown += md
            self._removed += removed
            if md or removed:
                if not text:
                    return  # the whole token was foreign script or markdown: drop it
                if removed and not text.strip():
                    return  # a foreign word with its leading space
                frame.text = text
        elif isinstance(frame, LLMFullResponseEndFrame):
            if self._removed:
                logger.warning(f"🔤 dropped {self._removed} non-Devanagari/Latin chars from reply")
                self.total_removed += self._removed
                self._removed = 0
            if self._markdown:
                logger.info(f"🔣 dropped {self._markdown} markdown symbols from reply")
                self._markdown = 0
        await self.push_frame(frame, direction)
