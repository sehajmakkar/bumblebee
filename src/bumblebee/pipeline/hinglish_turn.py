"""Hinglish-aware end of turn: Smart Turn + what the transcript says.

Problem (docs/analysis, Dec 3–4): Smart Turn v3 sometimes calls finished Hindi turns
INCOMPLETE ("कहाँ से हो आप?", "conceptually क्या फर्क है इनमें?"), so the turn only ends on its
3 s silence fallback: 10–30% of turns stalled ~2.8 s.

Fix: keep Smart Turn as the main judge, but when it says INCOMPLETE and the *final* STT
transcript clearly ends a sentence (? । . !) and the last word isn't a filler
("मतलब", "तो", "और", "matlab", "um"…), end the turn after a short grace period, unless
the user starts speaking again. Smart Turn's own fallback is also shortened (config).

The other direction (Dec 5 02:25): Smart Turn said COMPLETE on a bare "और" and the bot
answered while the user was still thinking. So when the turn would end on a trailing filler
("और", "मतलब", "तो"…), hold it for `filler_hold_secs`: if the user speaks again the turn
continues; if not, it ends anyway (then "और" alone means "go on").

Dec 6 (mock interview, ~10 cut-offs while thinking aloud):
- Sarvam ends almost every final with "।", so "ends in ।" is no evidence the thought is done.
  The transcript override now waits `statement_grace_secs` (0.8 s) after a "।"/"." ending;
  a "?" still ends the turn after `grace_secs` (0.25 s): questions are clearly finished.
- When the bot's last reply asked a question, you're answering, and answers come with
  thinking pauses. Turns of 3+ words then wait `answer_hold_secs` more. Short answers
  ("हाँ", "नहीं यार") don't: there's nothing left to think about.
"""

import asyncio
import re
from collections.abc import Callable

from loguru import logger
from pipecat.frames.frames import TranscriptionFrame, VADUserStartedSpeakingFrame
from pipecat.turns.user_stop import TurnAnalyzerUserTurnStopStrategy

# Words people trail off on when they're NOT done ("haan toh… matlab…")
FILLERS = {
    "मतलब",
    "तो",
    "और",
    "कि",
    "जो",
    "वो",
    "यानी",
    "जैसे",
    "अं",
    "हम्म",
    "उम",
    "आह",
    "फिर",
    "लेकिन",
    "matlab",
    "toh",
    "to",
    "aur",
    "ki",
    "jo",
    "woh",
    "yaani",
    "jaise",
    "phir",
    "lekin",
    "um",
    "uh",
    "hmm",
    "like",
    "so",
    "and",
    "but",
    "basically",
}
_END = re.compile(r"[?।.!]\s*$")
# Letters + Devanagari signs, but not the danda "।" / "॥" (U+0964–5): "और।" must read as "और"
WORD = re.compile(r"[\w\u0900-\u0963\u0966-\u097F]+")


# "इस function का मतलब।": मतलब after का/की/के is the noun "meaning", a finished question,
# not the trailing "matlab…" (05:18 run: two turns held 1 s for nothing)
_POSSESSIVE = {"का", "की", "के", "ka", "ki", "ke"}


def _ends_on_filler(words: list[str]) -> bool:
    if not words or words[-1] not in FILLERS:
        return False
    return not (words[-1] in ("मतलब", "matlab") and len(words) > 1 and words[-2] in _POSSESSIVE)


def trails_off(text: str) -> bool:
    """True if the transcript ends on a filler ("अच्छा और", "मतलब वो…"), not a question."""
    text = text.strip()
    if not text or text.endswith("?"):
        return False
    words = WORD.findall(text.lower())
    return _ends_on_filler(words)


def sounds_finished(text: str) -> bool:
    """True if the transcript ends a sentence and doesn't trail off on a filler."""
    text = text.strip()
    if not text or not _END.search(text):
        return False
    if text.endswith("?"):  # "Quant तो?", "है ना?": a question tag, not a trail-off
        return True
    words = WORD.findall(text.lower())
    return bool(words) and not _ends_on_filler(words)


class HinglishTurnStopStrategy(TurnAnalyzerUserTurnStopStrategy):
    def __init__(
        self,
        *,
        grace_secs: float = 0.25,
        statement_grace_secs: float = 0.8,
        filler_hold_secs: float = 1.0,
        answer_hold_secs: float = 0.0,
        bot_asked: Callable[[], bool] | None = None,
        answer_now: Callable[[str], bool] | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._grace_secs = grace_secs
        self._statement_grace_secs = statement_grace_secs
        self._grace: asyncio.Task | None = None
        self._hold_secs = filler_hold_secs
        self._answer_hold_secs = answer_hold_secs
        self._bot_asked = bot_asked or (lambda: False)
        # The answer the app is waiting for ("हाँ डाल दो" to a readback): no hold, no grace.
        # Dec 8 15:47: a yes waited 437–513 ms for nothing.
        self._answer_now = answer_now or (lambda text: False)
        self._hold: asyncio.Task | None = None
        self._held = False  # one hold per stretch of silence

    def _hold_for(self) -> tuple[float, str]:
        """How much longer to wait before ending this turn, and why (0 = end now)."""
        if self._answer_now(self._text):
            return 0.0, ""
        if self._hold_secs > 0 and trails_off(self._text):
            return self._hold_secs, "trailing filler"
        if (
            self._answer_hold_secs > 0
            and len(WORD.findall(self._text)) >= 3
            and not self._text.rstrip().endswith("?")  # you asked back: that's finished
            and self._bot_asked()
        ):
            return self._answer_hold_secs, "answering the bot's question"
        return 0.0, ""

    async def report_user_turn_stopped(self, **kwargs):
        secs, why = (0.0, "") if self._held else self._hold_for()
        if secs > 0:
            self._held = True
            logger.info(f"⏸️ {why}, holding the turn {secs}s: {self._text!r}")
            self._hold = asyncio.create_task(self._end_after_hold(secs, kwargs))
            return
        await super().report_user_turn_stopped(**kwargs)

    async def _end_after_hold(self, secs: float, kwargs: dict):
        try:
            await asyncio.sleep(secs)
        except asyncio.CancelledError:
            return
        if self._turn_complete:  # VAD start in the meantime would have cleared it
            await super().report_user_turn_stopped(**kwargs)

    async def process_frame(self, frame):
        if isinstance(frame, VADUserStartedSpeakingFrame):
            self._cancel_grace()  # user kept talking: the sentence wasn't the end
        await super().process_frame(frame)
        if (
            isinstance(frame, TranscriptionFrame)
            and self._vad_stopped  # silence already detected…
            and not self._vad_user_speaking
            and not self._turn_complete  # …but Smart Turn said INCOMPLETE
            and sounds_finished(frame.text)
        ):
            self._cancel_grace()
            self._grace = asyncio.create_task(self._end_after_grace(frame.text))

    async def _end_after_grace(self, text: str):
        # "?" = clearly finished; "।"/"." = Sarvam's default ending, so give the thought time
        secs = self._grace_secs if text.rstrip().endswith("?") else self._statement_grace_secs
        if self._answer_now(text):
            secs = 0.0
        try:
            await asyncio.sleep(secs)
        except asyncio.CancelledError:
            return
        logger.info(f"⏹️ turn ended by transcript (Smart Turn said INCOMPLETE): {text!r}")
        self._turn_complete = True
        self._transcript_finalized = True
        await self._maybe_report_user_turn_stopped()

    def _cancel_grace(self):
        for task in (self._grace, self._hold):
            if task and not task.done():
                task.cancel()
        self._grace = self._hold = None
        self._held = False

    async def _reset(self):
        self._cancel_grace()
        await super()._reset()
