"""Hinglish-aware end of turn: Smart Turn + what the transcript says.

Problem (docs/analysis, Dec 3–4): Smart Turn v3 sometimes calls finished Hindi turns
INCOMPLETE ("कहाँ से हो आप?", "conceptually क्या फर्क है इनमें?"), so the turn only ends on its
3 s silence fallback: 10–30% of turns stalled ~2.8 s.

Fix: keep Smart Turn as the main judge, but when it says INCOMPLETE and the *final* STT
transcript clearly ends a sentence (? । . !) and the last word isn't a filler
("मतलब", "तो", "और", "matlab", "um"…), end the turn after a short grace period, unless
the user starts speaking again. Smart Turn's own fallback is also shortened (config).
"""

import asyncio
import re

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
_WORD = re.compile(r"[\wऀ-ॿ]+")


def sounds_finished(text: str) -> bool:
    """True if the transcript ends a sentence and doesn't trail off on a filler."""
    text = text.strip()
    if not text or not _END.search(text):
        return False
    if text.endswith("?"):  # "Quant तो?", "है ना?": a question tag, not a trail-off
        return True
    words = _WORD.findall(text.lower())
    return bool(words) and words[-1] not in FILLERS


class HinglishTurnStopStrategy(TurnAnalyzerUserTurnStopStrategy):
    def __init__(self, *, grace_secs: float = 0.25, **kwargs):
        super().__init__(**kwargs)
        self._grace_secs = grace_secs
        self._grace: asyncio.Task | None = None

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
        try:
            await asyncio.sleep(self._grace_secs)
        except asyncio.CancelledError:
            return
        logger.info(f"⏹️ turn ended by transcript (Smart Turn said INCOMPLETE): {text!r}")
        self._turn_complete = True
        self._transcript_finalized = True
        await self._maybe_report_user_turn_stopped()

    def _cancel_grace(self):
        if self._grace and not self._grace.done():
            self._grace.cancel()
        self._grace = None

    async def _reset(self):
        self._cancel_grace()
        await super()._reset()
