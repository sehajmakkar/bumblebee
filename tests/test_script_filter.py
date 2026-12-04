"""ScriptFilter: only Devanagari and Latin reach the TTS."""

import asyncio

import pytest
from pipecat.frames.frames import LLMFullResponseEndFrame, LLMFullResponseStartFrame, LLMTextFrame
from pipecat.tests.utils import run_test

from bumblebee.pipeline.script_filter import ScriptFilter, keep_allowed


@pytest.mark.parametrize(
    "text",
    [
        "हाँ, ये error इसलिए आ रहा है क्योंकि file path गलत है।",
        "₹500 — “quoted” café, 3.12 version!",
        "नमस्ते‍ भाई",  # zero-width joiner stays
    ],
)
def test_allowed_text_untouched(text):
    assert keep_allowed(text) == (text, 0)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("हाँ भाई, বলো, क्या करना है?", "हाँ भाई, , क्या करना है?"),  # Bengali (Gemini, Dec 5)
        ("microtasks приоритет (priority) मिले", "microtasks  (priority) मिले"),  # Cyrillic
        ("callbacks को 우선 देता है", "callbacks को  देता है"),  # Korean
        ("बढ़िया 👍", "बढ़िया "),  # emoji
    ],
)
def test_foreign_script_removed(text, expected):
    assert keep_allowed(text)[0] == expected


def spoken(texts: list[str]) -> list[str]:
    frames = [LLMFullResponseStartFrame(), *map(LLMTextFrame, texts), LLMFullResponseEndFrame()]
    down, _ = asyncio.run(run_test(ScriptFilter(), frames_to_send=frames))
    return [f.text for f in down if isinstance(f, LLMTextFrame)]


def test_streamed_tokens_filtered_and_all_foreign_tokens_dropped():
    assert spoken(["हाँ भाई, ", "বলো", ", क्या", " करना है?"]) == ["हाँ भाई, ", ", क्या", " करना है?"]
