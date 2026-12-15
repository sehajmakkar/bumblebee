"""Never speak the model's planning (C-041).

qwen normally plans inside <think> tags, or not at all with reasoning off. Dec 15 it planned in
plain text: "नहीं, अब दिख गई—Ideally I should use tools, but "open" isn't a listed tool… Need
concise Hinglish. No tool. Good.", 959 characters, all read out. Worse, it went into history,
where qwen copies the shape of its own replies: replayed with that line in history it called
the right tool 2 times in 5, without it 5 in 5.

So, in code, between ThinkFilter and the voice:
- the reply is read in pieces (up to । ? ! . … — or a new line);
- a piece with Devanagari in it streams straight through: that's a normal Hinglish reply;
- a piece that is only Latin so far is held until a Devanagari letter or the piece's end. TTS
  waits for whole sentences anyway, so this costs the time of a few tokens;
- planning marks ("the user asks", "I should use … tool", a tool's name, "[tool: …]") end the
  reply there: what follows is drafts of the same answer. English without marks passes.
- nothing said yet, and no tool called → ask the model once more. Still nothing → the
  EmptyReplyGuard line.

Dropped text never reaches the assistant aggregator, so it can't poison history.
"""

import asyncio
import re

from loguru import logger
from pipecat.frames.frames import (
    Frame,
    FunctionCallsStartedFrame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

_PLANNING = (
    r"\b(?:the )?user (?:asks|asked|wants|wanted|said|says|is asking|is saying)\b",
    r"\b(?:should|can|could|must|need to|let me|will|'ll) (?:use|call)\b.*\btools?\b",
    r"\bneeds? (?:a |to be )?(?:concise|short)\b",
    r"^\W*(?:use|need|reply in|respond in|answer in)\b.*\b(?:hinglish|devanagari)\b",
    r"^\W*no (?:tools?|markdown)\b",
    r"\bsystem prompt\b",
)
_DEVANAGARI = re.compile(r"[ऄ-हक़-ॡ]")
_TAG_MAX = 24  # longest "<name" we wait for before deciding it isn't a tag


class ThoughtStripper:
    """Streaming: feed(chunk) → what may be spoken. `leaked` = planning was found and cut."""

    def __init__(self, tool_names: tuple[str, ...] = ()):
        # only names with "_": "reminder" is a word, "do_task" is never one
        names = [rf"\b{re.escape(n)}\b" for n in tool_names if "_" in n]
        self._plan = re.compile("|".join([*_PLANNING, *names]), re.IGNORECASE)
        self._held = ""  # the Latin-only start of the current piece
        self._mark = ""  # an open "[…" or "<…" we can't judge yet
        self._hindi = False  # this piece has Devanagari: stream it
        self._before = " "
        self.leaked = False
        self.dropped = ""

    def feed(self, text: str) -> str:
        return "".join(self._char(c) for c in text)

    def flush(self) -> str:
        out = "" if self.leaked else self._release(self._mark)
        self._mark = ""
        return out

    def _cut(self, text: str) -> str:
        self.leaked, self.dropped = True, self.dropped + text
        self._held = self._mark = ""
        return ""

    def _release(self, more: str = "") -> str:
        """The held piece, if it isn't planning."""
        held, self._held = self._held + more, ""
        return self._cut(held) if not self._hindi and self._plan.search(held) else held

    def _char(self, c: str) -> str:
        if self.leaked:
            self.dropped += c
            return ""
        prev, self._before = self._before, c
        if self._mark:
            return self._in_mark(c)
        if c in "[<" and not prev.isalnum():  # not arr[0] or Array<string>
            self._mark = c
            return ""
        if self._hindi:
            self._hindi = not self._ends(prev, c)
            return c
        self._held += c
        if _DEVANAGARI.match(c):
            out = self._release()  # checked while still "not Hindi"
            self._hindi = not self.leaked
            return out
        if self._ends(prev, c):
            return self._release()
        if not c.isalnum() and c != "_" and self._plan.search(self._held):
            return self._cut(self._held)
        return ""

    def _in_mark(self, c: str) -> str:
        self._mark += c
        m = self._mark
        if m[0] == "[":
            if m[1:].strip("0123456789, ") == "":  # "[1" so far: a source number
                return ""
            if c == "]":  # "[1]": drop only that
                self._mark = ""
                return ""
            return self._cut(self._held + m)  # "[tool: …", "[The user wants …"
        if re.fullmatch(r"</?[A-Za-z]\w*", m) and len(m) <= _TAG_MAX:
            return ""
        if "_" in m or re.match(r"</?(?:tool|function|thinking)", m, re.IGNORECASE):
            return self._cut(self._held + m)  # <tool_call>, <three_dots/>, <thinking>
        self._mark = ""  # "<div>", "< 5": ordinary text
        if self._hindi:
            return m
        self._held += m
        return ""

    @staticmethod
    def _ends(prev: str, c: str) -> bool:
        return c in "—–…\n" or (c.isspace() and prev in "।?!.")


class ThoughtFilter(FrameProcessor):
    def __init__(self, context: LLMContext, tool_names: tuple[str, ...] = (), grace_secs=0.05):
        super().__init__()
        self._context, self._names = context, tool_names
        self._grace = grace_secs  # same race as reply_guard.py: a barge-in's End comes first
        self._new_reply()
        self._again = False  # the reply in flight is the second try
        self.leaks = 0

    def _new_reply(self):
        self._s = ThoughtStripper(self._names)
        self._spoke = self._tool = False

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._new_reply()
            if self._again:  # downstream already has this reply's Start
                return
        elif isinstance(frame, FunctionCallsStartedFrame):
            self._tool = True
        elif isinstance(frame, InterruptionFrame):
            self._new_reply()
            self._again = False
        elif isinstance(frame, LLMTextFrame):
            frame.text = self._s.feed(frame.text)
            if not frame.text:
                return
            self._spoke = self._spoke or bool(frame.text.strip())
        elif isinstance(frame, LLMFullResponseEndFrame):
            if rest := self._s.flush():
                self._spoke = self._spoke or bool(rest.strip())
                await self.push_frame(LLMTextFrame(rest), direction)
            if self._s.leaked:
                self.leaks += 1
                retry = not self._spoke and not self._again
                if retry:
                    await asyncio.sleep(self._grace)  # an interruption cancels this frame
                    retry = not self._tool
                logger.warning(
                    f"💭 planning cut from the reply ({len(self._s.dropped)} chars, C-041)"
                    + (", asking again" if retry else "")
                )
                if retry:  # swallow this End: the second try continues the same reply
                    self._again = True
                    await self.push_frame(LLMContextFrame(self._context), FrameDirection.UPSTREAM)
                    return
            self._again = False
        await self.push_frame(frame, direction)
