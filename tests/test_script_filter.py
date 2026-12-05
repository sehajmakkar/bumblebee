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


# --- markdown (Dec 6 replay: "`var`, `let`, और `const`") ----------------------------------

from bumblebee.pipeline.script_filter import strip_markdown  # noqa: E402


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("`var`, `let`, और `const` में क्या अंतर है?", "var, let, और const में क्या अंतर है?"),
        ("**closure** एक function है", "closure एक function है"),
        ("## Event loop", " Event loop"),
        ("C# और F# दोनों", "C# और F# दोनों"),
        ("issue #12", "issue 12"),  # spoken "issue 12": fine
    ],
)
def test_markdown_stripped(text, expected):
    assert strip_markdown(text)[0] == expected


def test_markdown_across_tokens():  # the replay's tokens: spaces survive, "C"+"#" kept
    assert "".join(spoken(["अगला सवाल:", " `", "var", "`,", " `", "let", "`"])) == (
        "अगला सवाल: var, let"
    )
    assert "".join(spoken(["C", "#", " सीखो"])) == "C# सीखो"
