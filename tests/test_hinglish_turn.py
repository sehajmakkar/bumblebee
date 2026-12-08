"""sounds_finished: transcripts from real runs where Smart Turn stalled, and filler trail-offs."""

import asyncio

import pytest

from bumblebee.pipeline.hinglish_turn import HinglishTurnStopStrategy, sounds_finished, trails_off


@pytest.mark.parametrize(
    "text",
    [
        "कहाँ से हो आप?",  # Dec 4 00:20, stalled 2.8 s
        "यार but conceptually क्या फर्क है इनमें?",  # Dec 4 00:36, stalled 2.9 s
        "ठीक है, bye bye.",  # Dec 4 00:13, stalled 2.9 s
        "Hello.",  # Dec 3 21:12, stalled 2.8 s
        # ends in the filler "तो" but as a question tag ("…right?"), Dec 4 00:21
        "वैसे आप कौन सा, आप वो होगे ना, LLM होगे, Quant तो?",
    ],
)
def test_finished_turns(text):
    assert sounds_finished(text)


@pytest.mark.parametrize(
    "text",
    [
        "हाँ तो मतलब",  # no end punctuation
        "हाँ तो मतलब.",  # STT added a period, but it trails off on a filler
        "और इसमें जो है ना, तो.",
        "matlab, so.",
        "अच्छा और।",  # danda glued to the filler: the regex used to read "और।" as a word
        "",
    ],
)
def test_trailing_off_is_not_finished(text):
    assert not sounds_finished(text)


# --- filler hold: a turn ending on "और" waits for more speech -----------------------------


class _StubAnalyzer:
    params = None

    def set_sample_rate(self, _rate): ...


def _strategy(hold: float) -> tuple[HinglishTurnStopStrategy, list[float]]:
    s = HinglishTurnStopStrategy(turn_analyzer=_StubAnalyzer(), filler_hold_secs=hold)
    stops: list[float] = []

    async def stopped(_s, *args, **kwargs):
        stops.append(asyncio.get_running_loop().time())

    s.add_event_handler("on_user_turn_stopped", stopped)
    return s, stops


@pytest.mark.parametrize("text", ["और", "अच्छा और।", "मतलब वो", "so", "हाँ तो मतलब", "matlab"])
def test_trails_off(text):
    assert trails_off(text)


@pytest.mark.parametrize(
    "text",
    [
        "ठीक है।",
        "और क्या?",
        "Python में क्या फर्क है?",
        "",
        "नहीं नहीं, इस function का मतलब।",  # 05:18: "meaning", not a trail-off
        "इस word की मतलब",
        "is line ka matlab",
    ],
)
def test_does_not_trail_off(text):
    assert not trails_off(text)


def test_filler_turn_is_held_then_ends():
    async def go():
        s, stops = _strategy(0.05)
        s._text, s._turn_complete = "और", True
        t0 = asyncio.get_running_loop().time()
        await s.report_user_turn_stopped()
        assert stops == []  # held
        await asyncio.sleep(0.1)
        assert len(stops) == 1 and stops[0] - t0 >= 0.05  # …then ends anyway

    asyncio.run(go())


def test_speaking_again_cancels_the_hold():
    async def go():
        s, stops = _strategy(0.05)
        s._text, s._turn_complete = "मतलब वो", True
        await s.report_user_turn_stopped()
        s._cancel_grace()  # what a VADUserStartedSpeakingFrame does first
        s._turn_complete = False
        await asyncio.sleep(0.1)
        assert stops == []

    asyncio.run(go())


def test_finished_sentence_is_not_held():
    async def go():
        s, stops = _strategy(1.0)
        s._text, s._turn_complete = "ठीक है, bye.", True
        await s.report_user_turn_stopped()
        assert len(stops) == 1

    asyncio.run(go())


# --- answer mode (Dec 6): the bot asked a question, so your answer gets thinking time -----


def _answer_strategy(asked: bool) -> tuple[HinglishTurnStopStrategy, list[float]]:
    s = HinglishTurnStopStrategy(
        turn_analyzer=_StubAnalyzer(),
        filler_hold_secs=0,
        answer_hold_secs=0.05,
        bot_asked=lambda: asked,
    )
    stops: list[float] = []

    async def stopped(_s, *args, **kwargs):
        stops.append(1)

    s.add_event_handler("on_user_turn_stopped", stopped)
    return s, stops


@pytest.mark.parametrize(
    ("asked", "text", "held"),
    [
        (True, "जितना मुझे याद है, var जो होता है।", True),  # answering: wait for more
        (True, "हाँ यार।", False),  # short answer: nothing left to think about
        (True, "तुम ही बताओ क्या होता है?", False),  # asked back: finished
        (False, "जितना मुझे याद है, var जो होता है।", False),  # not answering anything
    ],
)
def test_answer_hold(asked, text, held):
    async def go():
        s, stops = _answer_strategy(asked)
        s._text, s._turn_complete = text, True
        await s.report_user_turn_stopped()
        assert (stops == []) == held
        await asyncio.sleep(0.1)
        assert len(stops) == 1  # held turns still end if you stay quiet

    asyncio.run(go())


@pytest.mark.parametrize(("text", "min_wait"), [("var क्या होता है?", 0.0), ("var जो होता है।", 0.05)])
def test_override_waits_longer_after_danda_than_question(text, min_wait):
    async def go():
        s = HinglishTurnStopStrategy(
            turn_analyzer=_StubAnalyzer(),
            grace_secs=0.0,
            statement_grace_secs=0.05,
            filler_hold_secs=0,
        )
        stops: list[float] = []

        async def stopped(_s, *args, **kwargs):
            stops.append(asyncio.get_running_loop().time())

        s.add_event_handler("on_user_turn_stopped", stopped)
        s._text = text
        t0 = asyncio.get_running_loop().time()
        await s._end_after_grace(text)
        assert len(stops) == 1 and stops[0] - t0 >= min_wait

    asyncio.run(go())


def test_a_clear_answer_to_a_readback_ends_at_once():
    """Dec 8 15:47: "हां हां हां डाल दो" to "… Trash में डाल दूँ?" waited 437–513 ms (the answer
    hold, plus Smart Turn's grace). With an action waiting, a clear yes/no ends the turn now."""

    async def go():
        s = HinglishTurnStopStrategy(
            turn_analyzer=_StubAnalyzer(),
            statement_grace_secs=5.0,
            filler_hold_secs=0,
            answer_hold_secs=5.0,
            bot_asked=lambda: True,
            answer_now=lambda text: "डाल दो" in text,
        )
        stops: list[float] = []

        async def stopped(_s, *args, **kwargs):
            stops.append(1)

        s.add_event_handler("on_user_turn_stopped", stopped)
        s._text, s._turn_complete = "हां हां हां डाल दो।", True
        await s.report_user_turn_stopped()
        assert stops == [1]  # no 5 s answer hold
        s._turn_complete = False
        await asyncio.wait_for(s._end_after_grace("हां डाल दो।"), 0.5)  # no 5 s grace
        assert len(stops) == 2

    asyncio.run(go())
