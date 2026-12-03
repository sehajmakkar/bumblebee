"""Hotkey combo config is valid pynput syntax and shows nicely in the log."""

import tomllib
from pathlib import Path

from pynput.keyboard import HotKey

from bumblebee.hotkey import pretty


def test_configured_combo_parses():
    combo = tomllib.loads(Path("config/default.toml").read_text())["hotkey"]["toggle"]
    assert len(HotKey.parse(combo)) == 3


def test_pretty():
    assert pretty("<ctrl>+<alt>+<space>") == "⌃⌥Space"
