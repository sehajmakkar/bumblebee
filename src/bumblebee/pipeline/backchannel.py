"""Backchannels ("हाँ", "अच्छा", "जी", "ok") don't interrupt the bot.

Live runs (Dec 4–5): while the bot was talking, "अच्छा।", "जी।" and "ओके।" cut it off. They
were too short for VAD (< 200 ms of speech), so Pipecat's `TranscriptionUserTurnStartStrategy`
started the turn ~1 s later, from the transcript. The user was only listening along.

This strategy replaces that one: while the bot speaks, a transcript made only of backchannel
words is dropped (the user aggregation is reset, so it never becomes a turn). Anything else
("नहीं रुको", "अच्छा तो ये बताओ…") starts a turn as before. When the bot is silent,
every transcript starts a turn.

Not covered: a backchannel long enough to trip VAD still interrupts at once (VAD has no
words to judge). Filtering that would mean holding every barge-in until the transcript
(~300–1000 ms), which breaks the ≤ 200 ms barge-in target. Trade-off logged in D-020.
"""

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    TranscriptionFrame,
)
from pipecat.turns.user_start.base_user_turn_start_strategy import BaseUserTurnStartStrategy

from bumblebee.pipeline.hinglish_turn import WORD

BACKCHANNELS = {
    # Hindi (Devanagari, as Sarvam codemix writes it)
    "हाँ",
    "हां",
    "हा",
    "हम्म",
    "हम",
    "हूँ",
    "अच्छा",
    "अच्छे",
    "ठीक",
    "है",
    "जी",
    "सही",
    "बढ़िया",
    "बिल्कुल",
    "ओके",
    "ओह",
    "अरे",
    "वाह",
    # Roman / English
    "haan",
    "han",
    "ha",
    "hmm",
    "hm",
    "mm",
    "achha",
    "acha",
    "accha",
    "theek",
    "thik",
    "hai",
    "ji",
    "sahi",
    "ok",
    "okay",
    "yes",
    "yeah",
    "yep",
    "right",
    "cool",
    "nice",
    "oh",
    "wow",
}


def is_backchannel(text: str, max_words: int = 4) -> bool:
    """True if every word is a backchannel ("हाँ हाँ", "अच्छा ठीक है", "ok ji")."""
    words = WORD.findall(text.lower())
    return 0 < len(words) <= max_words and all(w in BACKCHANNELS for w in words)


class BackchannelUserTurnStartStrategy(BaseUserTurnStartStrategy):
    """Transcript-based turn start that ignores backchannels while the bot is speaking."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bot_speaking = False
        self.ignored = 0

    async def process_frame(self, frame: Frame):
        await super().process_frame(frame)
        if isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False
        elif isinstance(frame, TranscriptionFrame):
            if self._bot_speaking and is_backchannel(frame.text):
                self.ignored += 1
                logger.info(f"👂 backchannel ignored while bot speaks: {frame.text!r}")
                await self.trigger_reset_aggregation()
            else:
                await self.report_user_turn_started()
