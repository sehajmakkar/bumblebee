"""Every LLM param we pass must be one the OpenAI SDK accepts, or Pipecat's call dies (C-010)."""

import inspect
import tomllib
from pathlib import Path

import pytest
from openai.resources.chat.completions import AsyncCompletions

from bumblebee.providers import openai_extra

CFG = tomllib.loads(Path("config/default.toml").read_text())["llm"]
SDK = set(inspect.signature(AsyncCompletions.create).parameters)


@pytest.mark.parametrize("provider", ["groq", "cerebras"])
def test_extra_keys_are_sdk_kwargs(provider):
    extra = openai_extra(CFG[provider])
    unknown = set(extra) - SDK
    assert not unknown, f"{provider}: {unknown} would raise TypeError; put them in extra_body"


def test_groq_reasoning_format_goes_in_extra_body():
    extra = openai_extra({"model": "m", "reasoning_effort": "none", "reasoning_format": "hidden"})
    assert extra == {"reasoning_effort": "none", "extra_body": {"reasoning_format": "hidden"}}
