"""Keep interrupted replies out of history as fragments (C-015, the reply spiral).

On a barge-in, Pipecat's assistant aggregator saves only the words you *heard* ("मैं B").
qwen copies the shape of its own past turns, so fragments in history make the next replies
shrink until they're empty. Saving everything the LLM *wrote* fixes that, but also saves text
you never heard, including the model's own slips (Dec 5 02:10: an unheard Roman tail → the
next 7 replies Roman). So history keeps whole sentences, preferring what you heard:

    what you heard                        saved in history
    ≥1 complete sentence                → those sentences, as the LLM wrote them
    no complete sentence (cut mid-one)  → the first sentence the LLM wrote
    nothing (cut before the first word) → nothing (Dec 6: you were still talking, see below)
    the LLM hasn't finished a sentence  → nothing (UserTurnMerger then joins your two turns)

Nothing heard = the turn was closed while you were only pausing, and you carried on before
the bot's first word played. Saving its unheard reply put words in history you never heard
(Dec 6 02:34: "पहला सवाल: var, let, const…" unheard → you said "या नहीं?" → the bot replied
"हाँ, वो सवाल पूछा था"). Dropping it lets UserTurnMerger join your two halves into one turn.

Replay at the 02:10 drift turn, 6 calls each: heard fragment 6/6 collapsed; everything
generated 4/6 Roman; whole sentences heard 0/6 collapsed, 0/6 Roman.

Why sentence punctuation, not "did LLMFullResponseEndFrame arrive?": when an interruption
cancels the LLM, its `finally:` still pushes the End frame (see reply_guard.py), so End
can't tell a finished reply from a cancelled one.

Wiring (main.py):
    ReplyRecorder   after the LLM's text filters  → captures each reply's generated text
    on_assistant_turn_stopped(interrupted=True)   → fix_context() rewrites that turn
    UserTurnMerger  right before the LLM          → joins back-to-back user turns (C-011)
"""

import re

from loguru import logger
from pipecat.frames.frames import (
    Frame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

# A sentence ends at । ? ! or . followed by a space or the end ("2.5" is not a sentence end).
_SENTENCE_END = re.compile(r"[।?!.](?=\s|$)")


def _sentence_ends(text: str) -> list[int]:
    return [m.end() for m in _SENTENCE_END.finditer(text)]


def history_text(heard: str, generated: str) -> tuple[str, str]:
    """(case, text to save) for an interrupted reply. case: heard | first | unheard | dropped.

    Sentences are counted in the heard text (Pipecat keeps the punctuation) and cut from the
    generated text, which is the exact LLM output.
    """
    if generated.strip() and not heard.strip():
        return "unheard", ""  # you resumed before the first word played: you were mid-turn
    text = (generated or heard).strip()
    ends = _sentence_ends(text)
    if not ends:
        return "dropped", ""
    n_heard = len(_sentence_ends(heard.strip()))
    if n_heard == 0:
        return "first", text[: ends[0]]
    return "heard", text[: ends[min(n_heard, len(ends)) - 1]]


def merge_user_turns(messages: list) -> list:
    """Join consecutive plain-text user messages (two user turns in a row triggered C-011)."""
    out: list = []
    for m in messages:
        prev = out[-1] if out else None
        if (
            isinstance(m, dict)
            and isinstance(prev, dict)
            and m.get("role") == prev.get("role") == "user"
            and isinstance(m.get("content"), str)
            and isinstance(prev.get("content"), str)
        ):
            out[-1] = {**prev, "content": f"{prev['content']} {m['content']}"}
        else:
            out.append(m)
    return out


def fix_context(context: LLMContext, heard: str, generated: str) -> str:
    """Replace the heard fragment of the turn that just stopped. Returns the case."""
    if not (generated.strip() or heard.strip()):  # cancelled before the first token
        return "none"
    case, text = history_text(heard, generated)
    msgs = list(context.get_messages())
    # The aggregator only adds an assistant message if some words were heard.
    idx = None
    if heard:
        for i in range(len(msgs) - 1, -1, -1):
            m = msgs[i]
            if isinstance(m, dict) and m.get("role") == "assistant":
                idx = i
                break
    if idx is not None:
        if text:
            msgs[idx] = {**msgs[idx], "content": text}
        else:
            del msgs[idx]
    elif text:
        msgs.append({"role": "assistant", "content": text})
    context.set_messages(msgs)
    logger.info(
        f"📝 interrupted reply saved as {case}: heard {len(heard)} chars, "
        f"generated {len(generated.strip())}, saved {len(text)} (C-015)"
    )
    return case


class ReplyRecorder(FrameProcessor):
    """Remembers the text of the reply in flight; snapshots it when a barge-in hits."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._parts: list[str] = []
        self._interrupted_text = ""

    def take(self) -> str:
        """The generated text of the last interrupted reply (once)."""
        text, self._interrupted_text = self._interrupted_text, ""
        return text

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._parts, self._interrupted_text = [], ""  # drop a stale snapshot
        elif isinstance(frame, LLMTextFrame):
            self._parts.append(frame.text)
        elif isinstance(frame, InterruptionFrame):
            if self._parts:
                self._interrupted_text = "".join(self._parts)
            self._parts = []
        await self.push_frame(frame, direction)


def trim_history(messages: list, max_messages: int) -> list:
    """Keep the last `max_messages` messages, starting on a user turn.

    Why: every request re-sends the whole history, and Groq's free tier allows 8,000
    tokens/min. A 21-exchange history cost ~1,900 tokens a request, so 4 turns in a minute
    hit the limit and the SDK's silent retry looked like a 5-7 s LLM (Dec 5 03:00 run).
    The model itself read 1,880 tokens in 313 ms: the cost is the budget, not the prefill.
    0 = keep everything.
    """
    if max_messages <= 0 or len(messages) <= max_messages:
        return messages
    out = messages[-max_messages:]
    while out and not (isinstance(out[0], dict) and out[0].get("role") == "user"):
        out = out[1:]  # never start on an assistant reply to a question we dropped
    return out


class UserTurnMerger(FrameProcessor):
    """Before each LLM call: join back-to-back user turns left by dropped replies, and
    keep only the last `max_messages` messages (the system prompt is sent separately)."""

    def __init__(self, max_messages: int = 0, **kwargs):
        super().__init__(**kwargs)
        self._max = max_messages

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame):
            msgs = frame.context.get_messages()
            kept = trim_history(merge_user_turns(msgs), self._max)
            if kept != msgs:
                frame.context.set_messages(kept)
        await self.push_frame(frame, direction)


def finished(text: str) -> bool:
    """Does the reply end like a sentence (। ? ! .), ignoring closing quotes and brackets?"""
    t = text.strip().rstrip("\"'”’)]")
    return bool(t) and t[-1] in "।?!."


def drop_unfinished(context: LLMContext, spoken: str) -> bool:
    """Keep a reply the LLM stopped mid-sentence out of history. Returns True if dropped.

    Dec 6 03:19: Groq returned `finish_reason=stop` after "Arrow functions … में कौन सा
    अंतर" (no "है?"). Saved in history, the next replies copied it and shrank: "Arrow",
    "Arrow functions", "Arrow". Replay: the same context gave 4/5 cut replies; a clean one
    0/4. Dropping it leaves two user turns in a row, which UserTurnMerger joins, so the model
    answers both fresh instead of continuing its own fragment.
    """
    if not spoken.strip() or finished(spoken):
        return False
    msgs = list(context.get_messages())
    for i in range(len(msgs) - 1, -1, -1):
        m = msgs[i]
        if isinstance(m, dict) and m.get("role") == "assistant":
            if " ".join(str(m.get("content", "")).split()) != " ".join(spoken.split()):
                return False  # not the reply we were told about: leave history alone
            del msgs[i]
            context.set_messages(msgs)
            logger.warning(f"🧹 reply stopped mid-sentence, kept out of history: {spoken!r}")
            return True
    return False
