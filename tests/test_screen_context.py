"""Screen context: the right turns get the screen, history keeps one screen, and a slow
snapshot never holds up the reply."""

import asyncio
import time

import pytest

from bumblebee.context.injector import (
    ContextPrefetcher,
    ScreenContext,
    screen_block,
    strip_filler,
    with_screen,
)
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
    # Dec 7: "दिख रहा है क्या?" over readable Terminal text must stay on text
    assert route("मैंने दबा दिया, तुम्हें दिख रहा है क्या?", TEXT) == "text"
    assert route("ये chart क्या बता रहा है?", TEXT) == "vision"
    assert route("ये page कैसा लग रहा है?", TEXT) == "vision"
    assert route("तुम्हें क्या दिख रहा है?", EMPTY) == "vision"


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


def test_vision_block():
    seen = "TypeError: can't multiply sequence by non-int of type 'str' on line 12"
    block = screen_block(TEXT, "vision", seen=seen)
    assert seen in block and "vision model" in block and "nothing readable" not in block
    failed = screen_block(EMPTY, "vision", problem="the vision model took over 3 s")
    assert "couldn't look" in failed and "nothing readable" in failed


def test_filler_kept_out_of_history():
    filler = "एक सेकंड, देखता हूँ।"
    msgs = [
        {"role": "user", "content": "ये chart क्या है?"},
        {"role": "assistant", "content": f"{filler} ये sales का bar chart है।"},
    ]
    assert strip_filler(msgs, filler)[1]["content"] == "ये sales का bar chart है।"
    assert strip_filler(msgs, "") == msgs


class FakeVision:
    model = "fake"

    def __init__(self, secs: float, fail: bool = False):
        self.secs, self.fail = secs, fail

    async def describe(self, jpeg: bytes, question: str) -> str:
        await asyncio.sleep(self.secs)
        if self.fail:
            raise RuntimeError("503")
        return "a bar chart"


def _look(vision, image=b"jpeg", said=None):
    ctx = ScreenContext(
        None,
        None,
        "test",
        vision=vision,
        vision_timeout_secs=0.05,
        filler="एक सेकंड",
        filler_after_secs=0.02,
    )

    async def push(frame, direction=None):
        said.append(frame.text) if said is not None else None

    ctx.push_frame = push
    return asyncio.run(ctx._look(image, "ये क्या है?"))


def test_look_outcomes():
    # each failure becomes a spoken "couldn't look", never a hang or a crash
    assert _look(FakeVision(0.0))["seen"] == "a bar chart"
    assert "took over" in _look(FakeVision(0.5))["problem"]
    assert "failed" in _look(FakeVision(0.0, fail=True))["problem"]
    assert "no screenshot" in _look(FakeVision(0.0), image=None)["problem"]


def test_filler_only_when_slow():
    quick, slow = [], []
    assert _look(FakeVision(0.0), said=quick)["filler"] is False
    assert quick == []  # a fast answer isn't delayed by ~1.2 s of filler audio
    assert "took over" in _look(FakeVision(0.5), said=slow)["problem"]
    assert slow == ["एक सेकंड"]


def test_stuck_snapshot_doesnt_blank_later_turns(monkeypatch):
    # Dec 8 04:44: one slow read was reused, so 6/9 turns got no screen at all
    import bumblebee.context.injector as inj

    monkeypatch.setattr(inj, "STUCK_SECS", 0.05)
    calls = []

    def snapshot():
        calls.append(1)
        time.sleep(0.3 if len(calls) == 1 else 0.0)  # the first read hangs
        return Snapshot(app="Chrome", ax_ok=True, text="x" * 100)

    async def turns():
        p = ContextPrefetcher(snapshot)
        p.start()
        first, _ = await p.get(0.02)
        await asyncio.sleep(0.06)
        p.start()  # next turn: the old read is stuck, so a new one starts
        second, _ = await p.get(0.1)
        return first, second

    first, second = asyncio.run(turns())
    assert first is None and second is not None and len(calls) == 2


def test_screenshot_independent_of_ax():
    def slow_ax():
        time.sleep(0.3)
        return Snapshot(app="Chrome", ax_ok=True)

    async def turn():
        p = ContextPrefetcher(slow_ax, capture=lambda: Snapshot(app="Chrome", image=b"jpg"))
        p.start()
        snap, _ = await p.get(0.05)
        shot, _ = await p.shot(0.05)
        return snap, shot

    snap, shot = asyncio.run(turn())
    assert snap is None and shot.image == b"jpg"  # vision can still look


def test_failed_read_says_so():
    # Dec 8 04:45: "ये Claude का दिख रहा है?" + an empty "not read" block → "हाँ, दिख रहा है"
    assert "can't see it" in screen_block(None, "vision")
    assert "can't see it" in screen_block(None, "text")
    assert screen_block(None, "none") == '<screen note="not read this turn"></screen>'
