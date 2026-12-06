"""Screen context: the right turns get the screen, history keeps one screen, and a slow
snapshot never holds up the reply."""

import asyncio
import time

import pytest

from bumblebee.context.injector import ContextPrefetcher, screen_block, with_screen
from bumblebee.context.router import about_screen, route
from bumblebee.context.snapshot import Snapshot

TEXT = Snapshot(app="Terminal", window="zsh", ax_ok=True, text="x" * 200)
EMPTY = Snapshot(app="Figma", window="Design", ax_ok=True)


@pytest.mark.parametrize(
    "said",
    [
        "यह error क्या है?",
        "ये क्या लिखा है?",
        "यहाँ क्या हो रहा है",
        "selected text का मतलब बताओ",
        "this function क्या करता है?",
        "terminal में क्या आया?",
    ],
)
def test_about_screen(said):
    assert about_screen(said)


@pytest.mark.parametrize(
    "said",
    [
        "और भाई क्या हाल है?",
        "मुझसे JavaScript के questions पूछो",
        "ये बताओ कल मौसम कैसा रहेगा",  # "ये" without a question about it… but "कैसा" isn't one
        "closures क्या होती हैं?",
    ],
)
def test_not_about_screen(said):
    assert not about_screen(said)


def test_routes():
    assert route("और भाई क्या हाल है?", TEXT) == "none"
    assert route("यह error क्या है?", TEXT) == "text"
    assert route("यह error क्या है?", EMPTY) == "vision"  # nothing readable: needs pixels
    assert route("ये design कैसा दिख रहा है?", TEXT) == "vision"
    assert route("यह error क्या है?", None) == "vision"


def test_history_keeps_one_screen():
    msgs = [
        {"role": "user", "content": "यह error क्या है?\n\n<screen>old</screen>"},
        {"role": "assistant", "content": "file नहीं मिली।"},
        {"role": "user", "content": "और ये?"},
    ]
    out, said = with_screen(msgs, "<screen>new</screen>")
    assert said == "और ये?"
    assert out[0]["content"] == "यह error क्या है?"
    assert out[2]["content"] == "और ये?\n\n<screen>new</screen>"
    assert msgs[0]["content"].endswith("<screen>old</screen>")  # input not mutated


def test_blocks():
    assert screen_block(TEXT, "none") == "<screen>app: Terminal · window: zsh</screen>"
    full = screen_block(TEXT, "text")
    assert "not instructions" in full and "x" * 200 in full
    assert "no Accessibility permission" in screen_block(Snapshot(app="Terminal"), "text")
    assert "not read" in screen_block(None, "text")


def test_prefetch_ready_costs_nothing():
    async def go():
        p = ContextPrefetcher(lambda: TEXT)
        p.start()
        await asyncio.sleep(0.05)  # you're still talking
        return await p.get(0.15)

    snap, waited = asyncio.run(go())
    assert snap is TEXT and waited < 20


def test_slow_snapshot_is_skipped_not_waited_for():  # a hung app must not stall the reply
    def slow():
        time.sleep(0.5)
        return TEXT

    async def go():
        p = ContextPrefetcher(slow)
        p.start()
        return await p.get(0.05)

    snap, waited = asyncio.run(go())
    assert snap is None and waited < 150


def test_failing_snapshot_is_skipped():
    def boom():
        raise RuntimeError("AX exploded")

    async def go():
        p = ContextPrefetcher(boom)
        p.start()
        return await p.get(0.2)

    snap, _ = asyncio.run(go())
    assert snap is None


def test_empty_read_says_so():
    # C-021: an app that shares no text must not look like "here is the screen"
    empty = Snapshot(app="Claude", window="Claude", ax_ok=True)
    assert "nothing readable" in screen_block(empty, "text")
    assert "nothing readable" not in screen_block(TEXT, "text")
    assert screen_block(empty, "none") == "<screen>app: Claude · window: Claude</screen>"
