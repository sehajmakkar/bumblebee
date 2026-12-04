"""Backchannels don't interrupt the bot; real words still do."""

import asyncio

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    TranscriptionFrame,
)

from bumblebee.pipeline.backchannel import BackchannelUserTurnStartStrategy, is_backchannel


@pytest.mark.parametrize(
    "text", ["अच्छा।", "जी।", "ओके।", "हाँ हाँ", "अच्छा ठीक है।", "hmm okay", "Haan ji."]
)
def test_backchannels(text):
    assert is_backchannel(text)


@pytest.mark.parametrize(
    "text",
    [
        "नहीं नहीं रुको",  # a real interruption
        "अच्छा तो ये बताओ",  # starts with a backchannel, then a question
        "अच्छा अच्छा अच्छा, कौन हो आप?",
        "stop",
        "",
        "हाँ हाँ हाँ ठीक है जी",  # 5 words: too long to be just listening along
    ],
)
def test_not_backchannels(text):
    assert not is_backchannel(text)


def run(frames) -> list[str]:
    s = BackchannelUserTurnStartStrategy()
    events: list[str] = []

    async def started(_s, *args, **kwargs):
        events.append("start")

    async def reset(_s, *args, **kwargs):
        events.append("reset")

    s.add_event_handler("on_user_turn_started", started)
    s.add_event_handler("on_reset_aggregation", reset)

    async def go():
        for f in frames:
            await s.process_frame(f)

    asyncio.run(go())
    return events


def tf(text: str) -> TranscriptionFrame:
    return TranscriptionFrame(text=text, user_id="", timestamp="")


def test_backchannel_while_bot_speaks_is_dropped():
    assert run([BotStartedSpeakingFrame(), tf("अच्छा।")]) == ["reset"]


def test_real_words_while_bot_speaks_interrupt():
    assert run([BotStartedSpeakingFrame(), tf("नहीं रुको")]) == ["start"]


def test_backchannel_when_bot_silent_is_a_turn():  # "ठीक है।" answering the bot's question
    assert run([BotStartedSpeakingFrame(), BotStoppedSpeakingFrame(), tf("ठीक है।")]) == ["start"]
