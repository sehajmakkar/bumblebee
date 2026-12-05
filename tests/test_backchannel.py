"""Backchannels don't interrupt the bot; real words still do."""

import asyncio

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    TranscriptionFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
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


# --- D-026: pause on VAD, let the words decide --------------------------------------------


class FakePlayer:
    def __init__(self):
        self.calls: list[str] = []

    def pause(self):
        self.calls.append("pause")

    def resume(self):
        self.calls.append("resume")


def run_paused(steps) -> tuple[list[str], list[str]]:
    """steps: frames, or floats = sleep that long. Returns (strategy events, player calls)."""
    player = FakePlayer()
    s = BackchannelUserTurnStartStrategy(player=player, max_speech_secs=0.05, words_wait_secs=0.05)
    events: list[str] = []

    async def started(_s, *args, **kwargs):
        events.append("start")
        await s.handle_user_turn_started()  # what the turn controller does next

    async def reset(_s, *args, **kwargs):
        events.append("reset")

    s.add_event_handler("on_user_turn_started", started)
    s.add_event_handler("on_reset_aggregation", reset)

    async def go():
        for step in steps:
            if isinstance(step, float):
                await asyncio.sleep(step)
            else:
                await s.process_frame(step)
        await asyncio.sleep(0.12)  # let any armed timer fire (or prove it was cancelled)
        await s.cleanup()

    asyncio.run(go())
    return events, player.calls


BOT = BotStartedSpeakingFrame()
VAD_ON = VADUserStartedSpeakingFrame()
VAD_OFF = VADUserStoppedSpeakingFrame()


def test_backchannel_pauses_then_resumes():  # the bug: "हाँ" loud enough for VAD killed the reply
    events, calls = run_paused([BOT, VAD_ON, VAD_OFF, tf("हाँ।")])
    assert events == ["reset"] and calls == ["pause", "resume"]


def test_real_words_after_pause_interrupt():
    events, calls = run_paused([BOT, VAD_ON, VAD_OFF, tf("नहीं रुको")])
    assert events == ["start"] and calls == ["pause"]  # the InterruptionFrame flushes it


def test_long_speech_interrupts_without_waiting_for_words():
    events, calls = run_paused([BOT, VAD_ON, 0.08])
    assert events == ["start"] and calls == ["pause"]


def test_noise_without_words_resumes():  # a cough: VAD fired, STT returns nothing
    events, calls = run_paused([BOT, VAD_ON, VAD_OFF, 0.08])
    assert events == [] and calls == ["pause", "resume"]


def test_words_before_the_timer_win():  # the "no words" timer must not resume afterwards
    events, calls = run_paused([BOT, VAD_ON, VAD_OFF, 0.01, tf("एक मिनट रुको")])
    assert events == ["start"] and calls == ["pause"]


def test_reply_ending_while_paused_is_your_turn():
    events, calls = run_paused([BOT, VAD_ON, BotStoppedSpeakingFrame()])
    assert events == ["start"] and calls == ["pause"]


def test_bot_silent_vad_starts_turn_at_once():
    events, calls = run_paused([VAD_ON])
    assert events == ["start"] and calls == []
