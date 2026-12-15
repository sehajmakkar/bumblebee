"""Planning the model wrote as plain text must not be spoken or saved (C-041)."""

import asyncio

import pytest
from pipecat.frames.frames import (
    FunctionCallsStartedFrame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.tests.utils import SleepFrame, run_test

from bumblebee.pipeline.thought_filter import ThoughtFilter, ThoughtStripper

TOOLS = ("do_task", "open_app", "weather")


def strip(text: str, size: int = 3) -> tuple[str, bool]:
    s = ThoughtStripper(TOOLS)
    out = "".join(s.feed(text[i : i + size]) for i in range(0, len(text), size)) + s.flush()
    return out, s.leaked


# The three live leaks of Dec 15 (file names changed)
LEAK_1 = (
    'नहीं, अब दिख गई—Ideally I should use tools, but "open" isn\'t a listed tool... actually I '
    "can use do_task to open? Or say I can open in Preview via do_task? The user asks if I can "
    'see selected images now. Yes confirm. Need concise Hinglish. "हाँ, अब दिख गयी।" No tool. Good.'
)
LEAK_2 = "[attempt failed]"
LEAK_3 = (
    "[The user wants to convert PNG to JPG. I should use do_task.] हम्म, देखा तो कुछ नहीं… "
    "[tool: do_task]"
)


@pytest.mark.parametrize("size", [1, 3, 7, 1000])
@pytest.mark.parametrize("text, spoken", [
    (LEAK_1, "नहीं, अब दिख गई—"),
    (LEAK_2, ""),
    (LEAK_3, ""),
    ("ठीक है। [tool: do_task]", "ठीक है। "),
    ("User asked can it see? Just answer.", ""),
    ("Use Devanagari for Hindi, English filenames.", ""),
    ("<tool_call>do_task</tool_call>", ""),
    ("<three_dots/>हाँ", ""),
    ("<thinking>\nWe could reply.</thinking>", ""),  # Cerebras, Dec 15: not a <think> tag
])  # fmt: skip
def test_planning_is_cut(text, spoken, size):
    assert strip(text, size) == (spoken, True)


@pytest.mark.parametrize("size", [1, 3, 1000])
@pytest.mark.parametrize("text", [
    "हाँ, अब दिख गई। दो screenshots select करी हैं।",
    "It’s a new ChatGPT Mac mode that can watch your live screen and perform tasks.",
    "Abhi koi progress nahi dikh raha, toh kya aap chahte hain main wait karoon?",
    "Screenshot 2026-02-07 011550.png और resume_final.pdf दिख रही हैं। Sarvam 3.5 भी।",
    "Subject: Leave on Friday. Hi Asha, I need to take Friday off. I should be back Monday.",
    "arr[0] पहला item है, Array<string> type है, और <div> एक tag है। 3 < 5 सही है।",
    "User experience अच्छा है। Tools की list लंबी है — सब काम की हैं… ठीक?",
])  # fmt: skip
def test_real_replies_pass_untouched(text, size):
    assert strip(text, size) == (text, False)


def test_source_numbers_are_dropped_quietly():
    assert strip("Bitcoin ऊपर है [1], [2, 3] कल से।") == ("Bitcoin ऊपर है ,  कल से।", False)


def test_hindi_is_not_held_back():  # no added wait: each chunk leaves as it arrives
    s = ThoughtStripper(TOOLS)
    assert s.feed("हाँ") == "हाँ" and s.feed(", Sarvam") == ", Sarvam"
    assert s.feed("। Open") == "। " and s.feed(" कर") == "Open कर"


def run(frames):
    down, up = asyncio.run(run_test(ThoughtFilter(LLMContext(), TOOLS), frames_to_send=frames))
    said = "".join(f.text for f in down if isinstance(f, LLMTextFrame))
    retries = sum(isinstance(f, LLMContextFrame) for f in up)
    shape = [type(f).__name__[15:-5] for f in down if "FullResponse" in type(f).__name__]
    return said, retries, shape


def reply(text):
    return [LLMFullResponseStartFrame(), LLMTextFrame(text), LLMFullResponseEndFrame()]


def test_all_planning_asks_once_more_as_one_reply():
    said, retries, shape = run([*reply(LEAK_3), SleepFrame(0.2), *reply("ठीक है, करता हूँ।")])
    assert (said, retries, shape) == ("ठीक है, करता हूँ।", 1, ["Start", "End"])


def test_second_try_that_leaks_too_ends_the_reply():  # EmptyReplyGuard speaks next
    said, retries, shape = run([*reply(LEAK_2), SleepFrame(0.2), *reply(LEAK_2)])
    assert (said, retries, shape) == ("", 1, ["Start", "End"])


def test_no_second_try_after_something_was_said():
    assert run(reply(LEAK_1)) == ("नहीं, अब दिख गई—", 0, ["Start", "End"])


@pytest.mark.parametrize("cut", [FunctionCallsStartedFrame(function_calls=[]), InterruptionFrame()])
def test_no_second_try_after_a_tool_call_or_barge_in(cut):
    assert run([*reply(LEAK_3), SleepFrame(0.01), cut])[1] == 0
