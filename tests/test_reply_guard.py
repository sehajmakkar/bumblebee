"""EmptyReplyGuard: an LLM reply with no speakable text must still say something (C-011)."""

import asyncio

from pipecat.frames.frames import (
    FunctionCallsStartedFrame,
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.tests.utils import SleepFrame, run_test

from bumblebee.pipeline.reply_guard import EmptyReplyGuard

FALLBACK = "कुछ और पूछो?"


def spoken(frames_to_send) -> list[str]:
    down, _ = asyncio.run(run_test(EmptyReplyGuard(FALLBACK), frames_to_send=frames_to_send))
    return [f.text for f in down if isinstance(f, LLMTextFrame)]


def test_normal_reply_untouched():
    frames = [LLMFullResponseStartFrame(), LLMTextFrame("ठीक है।"), LLMFullResponseEndFrame()]
    assert spoken(frames) == ["ठीक है।"]


def test_empty_reply_gets_fallback():  # the 03:04 live bug: Start → End, nothing between
    assert spoken([LLMFullResponseStartFrame(), LLMFullResponseEndFrame()]) == [FALLBACK]


def test_whitespace_only_reply_gets_fallback():  # e.g. ThinkFilter dropped everything else
    frames = [LLMFullResponseStartFrame(), LLMTextFrame("  "), LLMFullResponseEndFrame()]
    assert spoken(frames) == ["  ", FALLBACK]


def test_interrupted_reply_stays_silent():  # barge-in: the user wants the bot quiet
    # InterruptionFrame is a system frame and jumps the queue; the sleep lets Start land first,
    # as it does live (you barge in after the reply has started).
    frames = [
        LLMFullResponseStartFrame(),
        SleepFrame(0.05),
        InterruptionFrame(),
        LLMFullResponseEndFrame(),
    ]
    assert spoken(frames) == []


def test_cancelled_reply_then_interruption_stays_silent():
    """Dec 4 23:08 live bug: a barge-in cancels the LLM, whose `finally` pushes End *before*
    the InterruptionFrame arrives. That must not count as an empty reply."""
    frames = [
        LLMFullResponseStartFrame(),
        LLMFullResponseEndFrame(),
        SleepFrame(0.01),  # Interruption lands while the guard holds the fallback
        InterruptionFrame(),
    ]
    assert spoken(frames) == []


def test_tool_call_reply_stays_silent():
    """Dec 8 15:18: a reply that is only a tool call got the fallback spoken first, which
    delayed the real reply ≈ 4 s. FunctionCallsStartedFrame is a system frame and can land
    while End waits out the grace."""
    frames = [
        LLMFullResponseStartFrame(),
        LLMFullResponseEndFrame(),
        SleepFrame(0.01),
        FunctionCallsStartedFrame(function_calls=[]),
    ]
    assert spoken(frames) == []
    assert spoken([LLMFullResponseStartFrame(), LLMFullResponseEndFrame()]) == [FALLBACK]
