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
# Dec 5 02:10: the Roman tail was never heard, but saving it made the next 7 replies Roman
DRIFT = (
    "Event loop JS को non-blocking बनाता है। Main thread call stack और callback queue पर नजर"
    " रखता है, और जयब तक stack खाली है, callbacks wahan push karta hai."
)


def test_keeps_only_sentences_heard():
    heard = "Event loop JS को non-blocking बनाता है। Main thread call"
    assert history_text(heard, DRIFT) == ("heard", "Event loop JS को non-blocking बनाता है।")


def test_all_heard_keeps_all():
    assert history_text(DRIFT, DRIFT) == ("heard", DRIFT)


def test_no_sentence_heard_keeps_first_generated():  # the Dec 4 spiral context
    full = "अभी नहीं कर सकता भाई, स्क्रीन देखना जल्द आ रहा है। और कुछ?"
    assert history_text("अभी नहीं कर सकता भाई,", full) == (
        "first",
        "अभी नहीं कर सकता भाई, स्क्रीन देखना जल्द आ रहा है।",
    )


def test_no_sentence_generated_is_dropped():  # cut while the LLM was mid-first-sentence
    assert history_text("अभी नहीं", "अभी नहीं कर सकता भाई,") == ("dropped", "")


def test_decimal_point_is_not_a_sentence_end():
    assert history_text("Python 3.12", "Python 3.12 में list") == ("dropped", "")


def ctx(*msgs) -> LLMContext:
    return LLMContext(messages=[{"role": r, "content": c} for r, c in msgs])


def test_heard_fragment_replaced_by_generated():
    c = ctx(("user", "तू है कौन?"), ("assistant", "मैं Bumblebee हूँ, तुम्हारे Mac"))
    assert fix_context(c, "मैं Bumblebee हूँ, तुम्हारे Mac", FULL) == "first"
    assert c.get_messages()[-1] == {"role": "assistant", "content": FULL}


def test_nothing_heard_is_not_saved():  # you resumed before the first word played (Dec 6)
    c = ctx(("user", "interview question पूछो"))
    assert fix_context(c, "", "पहला सवाल: var, let और const में क्या अंतर है?") == "unheard"
    assert [m["role"] for m in c.get_messages()] == ["user"]  # merger joins your next half


def test_fragment_without_sentence_removed():
    c = ctx(("user", "screen पढ़ेगा?"), ("assistant", "अभी नहीं"))
    assert fix_context(c, "अभी नहीं", "अभी नहीं कर सकता भाई,") == "dropped"
    assert [m["role"] for m in c.get_messages()] == ["user"]


def test_nothing_generated_falls_back_to_heard():  # recorder missed the text: same rule
    c = ctx(("user", "hi"), ("assistant", "हाँ भाई। ये"))
    assert fix_context(c, "हाँ भाई। ये", "") == "heard"
    assert c.get_messages()[-1]["content"] == "हाँ भाई।"


def test_nothing_at_all_is_a_no_op():
    c = ctx(("user", "hi"))
    assert fix_context(c, "", "") == "none"
    assert c.get_messages() == [{"role": "user", "content": "hi"}]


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


# --- replies the LLM stopped mid-sentence (Dec 6 03:19, the "Arrow" spiral) -----------------

import pytest  # noqa: E402

from bumblebee.pipeline.reply_history import drop_unfinished, finished  # noqa: E402


@pytest.mark.parametrize(
    "text, done",
    [
        ("Arrow", False),
        ("Arrow functions और normal functions में कौन सा अंतर", False),
        ("ठीक है, अगला सवाल है।", True),
        ("event loop क्या होता है?", True),
        ('उसने कहा "ठीक है।"', True),
        ("Python 3.12", False),
        ("", False),
    ],
)
def test_finished(text, done):
    assert finished(text) is done


def _ctx(*pairs):
    from pipecat.processors.aggregators.llm_context import LLMContext

    return LLMContext([{"role": r, "content": c} for r, c in pairs])


def test_unfinished_reply_is_dropped_and_turns_merge():
    ctx = _ctx(("user", "बोलो।"), ("assistant", "Arrow"))
    assert drop_unfinished(ctx, "Arrow")
    ctx.add_message({"role": "user", "content": "क्या कह रहे हो?"})
    assert merge_user_turns(ctx.get_messages()) == [
        {"role": "user", "content": "बोलो। क्या कह रहे हो?"}
    ]


def test_finished_reply_stays():
    ctx = _ctx(("user", "और पूछो"), ("assistant", "event loop क्या होता है?"))
    assert not drop_unfinished(ctx, "event loop क्या होता है?")
    assert len(ctx.get_messages()) == 2


def test_other_reply_is_left_alone():  # the last assistant message isn't the one we heard about
    ctx = _ctx(("user", "hi"), ("assistant", "नमस्ते"))
    assert not drop_unfinished(ctx, "Arrow")
    assert len(ctx.get_messages()) == 2
