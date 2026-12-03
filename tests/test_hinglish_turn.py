"""sounds_finished: transcripts from real runs where Smart Turn stalled, and filler trail-offs."""

import pytest

from bumblebee.pipeline.hinglish_turn import sounds_finished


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
        "",
    ],
)
def test_trailing_off_is_not_finished(text):
    assert not sounds_finished(text)
