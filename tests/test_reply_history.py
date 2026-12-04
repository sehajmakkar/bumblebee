"""Interrupted replies are saved as generated whole sentences, not heard fragments (C-015)."""

import asyncio

from pipecat.frames.frames import (
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.tests.utils import SleepFrame, run_test

from bumblebee.pipeline.reply_history import (
    ReplyRecorder,
    fix_context,
    history_text,
    merge_user_turns,
)

FULL = "मैं Bumblebee हूँ, तुम्हारे Mac पर चलने वाला voice assistant।"


def test_finished_reply_saved_whole():
    assert history_text(FULL) == ("full", FULL)


def test_mid_stream_cut_keeps_whole_sentences():
    text = "दो प्लस दो चार होता है भाई। अभी तो मैं बस बात कर"
    assert history_text(text) == ("trimmed", "दो प्लस दो चार होता है भाई।")


def test_no_full_sentence_is_dropped():
    assert history_text("अभी नहीं कर सकता भाई,") == ("dropped", "")


def test_decimal_point_is_not_a_sentence_end():
    assert history_text("Python 3.12 में list") == ("dropped", "")


def ctx(*msgs) -> LLMContext:
    return LLMContext(messages=[{"role": r, "content": c} for r, c in msgs])


def test_heard_fragment_replaced_by_generated():
    c = ctx(("user", "तू है कौन?"), ("assistant", "मैं Bumblebee हूँ, तुम्हारे Mac"))
    assert fix_context(c, "मैं Bumblebee हूँ, तुम्हारे Mac", FULL) == "full"
    assert c.get_messages()[-1] == {"role": "assistant", "content": FULL}


def test_nothing_heard_but_generated_is_added():  # cut in before the first word played
    c = ctx(("user", "क्या कर सकता है तू?"))
    fix_context(c, "", "दो प्लस दो चार होता है भाई।")
    assert c.get_messages()[-1]["content"] == "दो प्लस दो चार होता है भाई।"


def test_fragment_without_sentence_removed():
    c = ctx(("user", "screen पढ़ेगा?"), ("assistant", "अभी नहीं"))
    assert fix_context(c, "अभी नहीं", "अभी नहीं कर सकता भाई,") == "dropped"
    assert [m["role"] for m in c.get_messages()] == ["user"]


def test_nothing_generated_keeps_heard():
    c = ctx(("user", "hi"), ("assistant", "हाँ"))
    assert fix_context(c, "हाँ", "") == "none"
    assert c.get_messages()[-1]["content"] == "हाँ"


def test_back_to_back_user_turns_merged():
    msgs = [
        {"role": "user", "content": "ये 2 + 2 बताओ।"},
        {"role": "user", "content": "क्या कर सकता है तू?"},
        {"role": "assistant", "content": "चार।"},
    ]
    assert merge_user_turns(msgs) == [
        {"role": "user", "content": "ये 2 + 2 बताओ। क्या कर सकता है तू?"},
        {"role": "assistant", "content": "चार।"},
    ]


def recorded(frames) -> str:
    rec = ReplyRecorder()
    asyncio.run(run_test(rec, frames_to_send=frames))
    return rec.take()


def test_recorder_snapshots_on_interruption():
    frames = [
        LLMFullResponseStartFrame(),
        LLMTextFrame("मैं Bumblebee हूँ, "),
        LLMTextFrame("voice assistant।"),
        LLMFullResponseEndFrame(),
        SleepFrame(0.05),  # you cut in seconds later, while it's still being spoken
        InterruptionFrame(),
    ]
    assert recorded(frames) == "मैं Bumblebee हूँ, voice assistant।"


def test_recorder_ignores_finished_turn_without_interruption():
    frames = [LLMFullResponseStartFrame(), LLMTextFrame("ठीक है।"), LLMFullResponseEndFrame()]
    assert recorded(frames) == ""
