"""Pointing (concept 20): circles, dwells and resting cursors read right from mouse samples,
and the pointed target leads the <screen> block."""

import asyncio
import math

from bumblebee.context.injector import ScreenContext, screen_block
from bumblebee.context.pointing import Gesture, Pointed, PointerTracker, read_gesture, turning
from bumblebee.context.router import route
from bumblebee.context.snapshot import Snapshot

DT = 1 / 30


def _circle(cx=400, cy=300, r=60, secs=0.8, t0=0.0):
    n = int(secs / DT)
    return [
        (
            t0 + i * DT,
            cx + r * math.cos(2 * math.pi * i / n),
            cy + r * math.sin(2 * math.pi * i / n),
        )
        for i in range(n + 1)
    ]


def _still(x, y, secs, t0):
    return [(t0 + i * DT, x, y) for i in range(int(secs / DT))]


def _move(a, b, secs, t0):
    n = int(secs / DT)
    return [
        (t0 + i * DT, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)
    ]


def test_turning():
    loop = [(x, y) for _, x, y in _circle()]
    assert abs(abs(turning(loop)[-1]) - 360) < 20
    assert abs(turning([(x, 0.0) for x in range(0, 300, 5)])[-1]) < 1  # a line doesn't turn
    zig = [(x, 10.0 * (x // 20 % 2)) for x in range(0, 300, 5)]
    assert abs(turning(zig)[-1]) < 90  # a wiggle cancels out


def test_circle_found_with_its_box():
    s = _still(100, 100, 0.4, 0) + _move((100, 100), (460, 300), 0.3, 0.4) + _circle(t0=0.8)
    g = read_gesture(s + _still(460, 300, 0.4, 1.7))
    assert g.kind == "circle" and g.deliberate
    x, y, w, h = g.box
    assert 330 <= x <= 345 and 230 <= y <= 245 and 110 <= w <= 125


def test_small_wiggle_is_not_a_circle():
    g = read_gesture(_circle(r=8) + _still(400, 300, 0.5, 0.9))
    assert g.kind != "circle"


def test_two_dwells_after_moving():  # "in dono ko merge karo" over two files
    s = (
        _move((0, 0), (200, 200), 0.3, 0)
        + _still(200, 200, 0.5, 0.3)
        + _move((200, 200), (200, 260), 0.2, 0.8)
        + _still(200, 260, 0.5, 1.0)
    )
    g = read_gesture(s)
    assert g.kind == "dwell" and len(g.points) == 2


def test_idle_cursor_is_only_resting():
    g = read_gesture(_still(50, 60, 2.0, 0))
    assert g.kind == "rest" and not g.deliberate and g.points == [(50, 60)]


def test_tracker_buffers_samples():
    pts = iter([(1.0, 2.0)] * 1000)
    tr = PointerTracker(hz=200, read=lambda: next(pts), wake=False)
    tr.start()
    import time

    time.sleep(0.1)
    tr.stop()
    assert len(tr.since(0)) >= 5


def test_gesture_makes_this_a_screen_question():
    snap = Snapshot(app="Terminal", ax_ok=True, text="x" * 200)
    assert route("इसको explain करो", snap) == "none"
    assert route("इसको explain करो", snap, pointing="dwell") == "text"
    assert route("इसको explain करो", snap, pointing="rest") == "none"  # resting isn't asking
    assert route("और भाई क्या हाल है?", snap, pointing="dwell") == "none"
    # A circle is a question on its own, even with no "ये" (05:18: "नहीं, @ sign का मतलब")
    assert route("नहीं strong sign मतलब।", snap, pointing="circle") == "text"


def test_pointed_leads_the_block():
    p = Pointed(
        Gesture("circle", box=(0, 0, 50, 50)), app="Terminal", text="npm ERR! missing script"
    )
    snap = Snapshot(app="Terminal", window="zsh", ax_ok=True, text="lots of scrollback " * 20)
    block = screen_block(snap, "text", pointed=p.line())
    assert block.index("circled in Terminal") < block.index("lots of scrollback")
    assert Pointed(Gesture("rest", [(1, 1)])).line() == ""  # nothing found: no line


def test_circle_turn_uses_the_pointed_text(tmp_path, monkeypatch):
    import bumblebee.context.injector as inj

    class Pre:
        started = 100.0

        async def get(self, wait):
            return Snapshot(app="Terminal", window="zsh", ax_ok=True, text="y" * 200), 0.0

        async def shot(self, wait):
            return None, 0.0

    class Tr:
        def since(self, t0):
            return _circle(t0=99.0)

    hit = Pointed(Gesture("circle"), app="Terminal", text="TypeError: x is undefined", ms=3.0)
    monkeypatch.setattr(inj, "point_at", lambda g: hit)
    ctx = ScreenContext(Pre(), tmp_path / "context.jsonl", "t", tracker=Tr())

    class Ctx:
        msgs = [{"role": "user", "content": "इसको explain करो"}]

        def get_messages(self):
            return list(self.msgs)

        def set_messages(self, m):
            self.msgs = m

    from types import SimpleNamespace

    frame = SimpleNamespace(context=Ctx())
    asyncio.run(ctx._add_screen(frame))
    assert "TypeError: x is undefined" in frame.context.msgs[-1]["content"]
    assert (tmp_path / "gestures.jsonl").read_text().count('"kind": "circle"') == 1


def test_electron_line_api_stub_falls_back_to_frame_text(monkeypatch):
    """C-025: Chromium answers AXRangeForPosition with index 0 and no lines; the real
    point_at must then collect text by frame instead of returning nothing."""
    import bumblebee.context.pointing as P

    monkeypatch.setattr(P, "_system", lambda: object())
    monkeypatch.setattr(P, "window_at", lambda x, y: {"kCGWindowOwnerName": "Claude"})
    monkeypatch.setattr(P, "_element_at", lambda s, x, y: "el")
    monkeypatch.setattr(P, "_str", lambda el, name: "AXStaticText")
    monkeypatch.setattr(P, "_file", lambda el: "")
    monkeypatch.setattr(P, "_index_at", lambda el, x, y: 0)  # the stub: "index 0"
    monkeypatch.setattr(P, "_lines", lambda el, a, b: "")  # ...and no text
    monkeypatch.setattr(P, "_text_near", lambda el, box: "def find_loop(pts):")
    for g in (Gesture("circle", box=(100, 100, 200, 80)), Gesture("dwell", [(150, 120)])):
        assert P.point_at(g).text == "def find_loop(pts):"

    monkeypatch.setattr(P, "_lines", lambda el, a, b: "npm ERR! missing")  # native view
    assert P.point_at(Gesture("circle", box=(100, 100, 200, 80))).text == "npm ERR! missing"


def test_pointed_target_shortens_the_nearby_text():
    """05:18: 1.5k chars of nearby text on every screen turn → Groq 429 on 6/13. With a
    pointed target the rest is only context: ≤ 600 chars, whole lines."""
    snap = Snapshot(
        app="Claude", ax_ok=True, text="\n".join(f"line {i:04d} " * 4 for i in range(60))
    )
    full = screen_block(snap, "text")
    hit = Pointed(Gesture("circle", box=(0, 0, 9, 9)), app="Claude", text="def find_loop(pts):")
    short = screen_block(snap, "text", pointed=hit.line())
    near = short.split("text near the cursor (newest last):\n")[1].split("\n</screen>")[0]
    assert len(near) <= 600 and near.startswith("line ") and "line 0059" in near
    assert len(short) < len(full) - 1000
