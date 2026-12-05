"""Backchannels ("हाँ", "अच्छा", "जी", "ok") don't interrupt the bot.

Live runs (Dec 4–5): while the bot was talking, "अच्छा।", "जी।" and "ओके।" cut it off. They
were too short for VAD (< 200 ms of speech), so Pipecat's `TranscriptionUserTurnStartStrategy`
started the turn ~1 s later, from the transcript. The user was only listening along.

This strategy replaces that one: while the bot speaks, a transcript made only of backchannel
words is dropped (the user aggregation is reset, so it never becomes a turn). Anything else
("नहीं रुको", "अच्छा तो ये बताओ…") starts a turn as before. When the bot is silent,
every transcript starts a turn.

Pause, then decide (D-026, Dec 6). A backchannel loud enough for VAD used to interrupt at once:
VAD has no words to judge. Holding every barge-in until the transcript would break the
≤ 200 ms target. So with a `player`, VAD speech while the bot talks only PAUSES the speaker
(silent within ~5 ms, nothing thrown away), and the words decide:

    VAD start while bot speaks → pause ─┬─ transcript is a backchannel     → resume
                                        ├─ transcript has real words       → interrupt
                                        ├─ still talking after 0.8 s       → interrupt
                                        ├─ stopped, no words within 1.0 s  → resume (cough, noise)
                                        └─ bot's reply ran out meanwhile   → interrupt (= your turn)

You hear silence exactly as fast as before; a backchannel costs a gap of ~0.5–1 s in the reply
instead of killing it. "Interrupt" = report the turn start, so the aggregator broadcasts the
InterruptionFrame that cancels LLM + TTS and flushes the paused audio.
"""

import asyncio
import time
from typing import Protocol

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    TranscriptionFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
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


class Player(Protocol):
    """What the strategy needs from the output transport (VPIOOutputTransport)."""

    def pause(self) -> None: ...
    def resume(self) -> None: ...


class BackchannelUserTurnStartStrategy(BaseUserTurnStartStrategy):
    """Turn start that ignores backchannels while the bot is speaking.

    Without a `player`: transcript-based only (pair it with VADUserTurnStartStrategy).
    With a `player`: also owns VAD starts, pausing the bot instead of interrupting it.
    """

    def __init__(
        self,
        *,
        player: Player | None = None,
        max_speech_secs: float = 0.8,
        words_wait_secs: float = 1.0,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._player = player
        self._max_speech = max_speech_secs
        self._words_wait = words_wait_secs
        self._bot_speaking = False
        self._paused_at: float | None = None  # monotonic time of the pause, None = not paused
        self._timer: asyncio.Task | None = None
        self.ignored = 0
        self.resumed = 0

    @property
    def paused(self) -> bool:
        return self._paused_at is not None

    async def process_frame(self, frame: Frame):
        await super().process_frame(frame)
        if isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False
            if self.paused:  # the reply ran out while you were talking: it's your turn now
                await self._interrupt("the reply ended")
        elif isinstance(frame, VADUserStartedSpeakingFrame) and self._player:
            if self.paused:
                self._arm(self._max_speech, self._interrupt, "still talking")
            elif self._bot_speaking:
                self._player.pause()
                self._paused_at = time.monotonic()
                self._arm(self._max_speech, self._interrupt, "still talking")
            else:
                await self.report_user_turn_started()
        elif isinstance(frame, VADUserStoppedSpeakingFrame) and self.paused:
            self._arm(self._words_wait, self._resume, "no words")
        elif isinstance(frame, TranscriptionFrame):
            if self._bot_speaking and is_backchannel(frame.text):
                self.ignored += 1
                logger.info(f"👂 backchannel ignored while bot speaks: {frame.text!r}")
                await self.trigger_reset_aggregation()
                if self.paused:
                    await self._resume("backchannel")
            elif self.paused:
                await self._interrupt(f"words {frame.text!r}")
            else:
                await self.report_user_turn_started()

    async def handle_user_turn_started(self):
        await super().handle_user_turn_started()
        self._cancel_timer()
        self._paused_at = None  # the turn's InterruptionFrame flushes the paused audio

    async def cleanup(self):
        self._cancel_timer()
        await super().cleanup()

    def _ms(self) -> int:
        return round((time.monotonic() - (self._paused_at or time.monotonic())) * 1000)

    async def _interrupt(self, why: str):
        logger.info(f"✋ paused {self._ms()} ms, then interrupted: {why}")
        self._cancel_timer()
        self._paused_at = None
        await self.report_user_turn_started()

    async def _resume(self, why: str):
        self.resumed += 1
        logger.info(f"▶️ paused {self._ms()} ms, resumed the reply: {why}")
        self._cancel_timer()
        self._paused_at = None
        if self._player:
            self._player.resume()

    def _arm(self, secs: float, action, why: str):
        self._cancel_timer()

        async def fire():
            await asyncio.sleep(secs)  # cancelled = a newer event decided first
            self._timer = None
            await action(f"{why} ({secs:.1f} s)")

        self._timer = asyncio.get_running_loop().create_task(fire())

    def _cancel_timer(self):
        if self._timer and self._timer is not asyncio.current_task():
            self._timer.cancel()
        self._timer = None
