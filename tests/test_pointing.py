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
    monkeypatch.setattr(P, "_read_pixels", lambda box: "")  # OCR found nothing here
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


def _fake_ax(monkeypatch, framed: str, pixels: str):
    import bumblebee.context.pointing as P

    monkeypatch.setattr(P, "_system", lambda: object())
    monkeypatch.setattr(P, "window_at", lambda x, y: {"kCGWindowOwnerName": "Claude"})
    monkeypatch.setattr(P, "_element_at", lambda s, x, y: "el")
    monkeypatch.setattr(P, "_str", lambda el, name: "AXStaticText")
    monkeypatch.setattr(P, "_file", lambda el: "")
    monkeypatch.setattr(P, "_index_at", lambda el, x, y: 0)
    monkeypatch.setattr(P, "_lines", lambda el, a, b: "")
    monkeypatch.setattr(P, "_text_near", lambda el, box: framed)
    monkeypatch.setattr(P, "_read_pixels", lambda box: pixels)
    return P


def test_circle_trusts_pixels_over_ax_frames(monkeypatch):
    """C-026: AX frames in a scaled pane sit away from the drawn text, so frame overlap
    returned the function above; the pixels inside the circle are the truth."""
    P = _fake_ax(monkeypatch, framed="def _file(el):", pixels="def _frame(el):")
    p = P.point_at(Gesture("circle", box=(100, 100, 200, 80)))
    assert p.text == "def _frame(el):" and p.source == "ocr"


def test_devanagari_falls_back_to_ax_text(monkeypatch):
    """Apple's OCR has no Hindi model: Devanagari comes back as junk, the AX text is right."""
    P = _fake_ax(monkeypatch, framed="क्या हाल है भाई", pixels="aT 6 6Te")
    p = P.point_at(Gesture("circle", box=(100, 100, 200, 80)))
    assert p.text == "क्या हाल है भाई" and p.source == "frames"


def test_long_target_is_trimmed_around_its_centre():
    """C-026: a cut that keeps the top drops the circled lines at the bottom of the box."""
    from bumblebee.context.pointing import _trim_middle

    text = "\n".join(f"line {i:02d} " + "x" * 30 for i in range(40))
    out = _trim_middle(text, 600)
    kept = [int(t.split()[1]) for t in out.split("\n")]
    assert len(out) <= 600 and kept == list(range(kept[0], kept[-1] + 1))  # whole, in order
    assert kept[0] > 5 and kept[-1] < 34 and 19 <= sum(kept) / len(kept) <= 21  # centred
    assert _trim_middle("short", 600) == "short"


def _sel_turns(tmp_path, said_list, selection, circle=False, monkeypatch=None):
    """Run turns through ScreenContext with a fixed selection; return each turn's message."""
    from types import SimpleNamespace

    import bumblebee.context.injector as inj

    class Pre:
        started = 100.0

        async def get(self, wait):
            return Snapshot(app="Claude", ax_ok=True, selection=selection, text="z" * 200), 0.0

        async def shot(self, wait):
            return None, 0.0

    class Tr:
        def since(self, t0):
            return _circle(t0=99.0) if circle else _still(500, 500, 2.0, 99.0)

    if monkeypatch is not None:
        hit = Pointed(Gesture("circle"), app="Claude", text="def circled():", ms=2.0)
        monkeypatch.setattr(inj, "point_at", lambda g: hit)
    ctx = ScreenContext(Pre(), tmp_path / "context.jsonl", "t", tracker=Tr())
    out = []
    for said in said_list:

        class Ctx:
            msgs = [{"role": "user", "content": said}]

            def get_messages(self):
                return list(self.msgs)

            def set_messages(self, m):
                self.msgs = m

        frame = SimpleNamespace(context=Ctx())
        asyncio.run(ctx._add_screen(frame))
        out.append(frame.context.msgs[-1]["content"])
    return out


def test_fresh_selection_is_what_ye_means(tmp_path):
    """Select, then ask: the selection is the target even without "ये" or a gesture; asked
    again with the same selection, it's only context."""
    first, second = _sel_turns(tmp_path, ["explain करो", "और batao"], "@dataclass")
    assert 'means by "ये / इसको / this" (selected in Claude)' in first
    assert first.count("@dataclass") == 1  # not repeated under "selected text"
    assert "selected in Claude" not in second  # same selection: old news
    rows = (tmp_path / "gestures.jsonl").read_text()
    assert '"kind": "selection"' in rows and '"source": "selection"' in rows


def test_circle_beats_a_selection(tmp_path, monkeypatch):
    (msg,) = _sel_turns(tmp_path, ["ये क्या है?"], "@dataclass", circle=True, monkeypatch=monkeypatch)
    assert "(circled in Claude)" in msg and "def circled():" in msg
    assert "selected text:\n@dataclass" in msg  # still there, as context


def test_pointing_starts_at_the_vad_stop_and_is_reused(tmp_path, monkeypatch):
    """C-027: the read started when the VAD hears you stop is the one the turn uses, so
    OCR's 35–120 ms is off the critical path; a different gesture by then reads afresh."""
    import time
    from types import SimpleNamespace

    import bumblebee.context.injector as inj

    calls = []

    def slow_point(g):
        calls.append(g.box)
        time.sleep(0.12)  # a live OCR read: under POINT_SECS only if it started early
        return Pointed(g, app="Claude", text="def circled():", ms=120.0)

    monkeypatch.setattr(inj, "point_at", slow_point)

    class Pre:
        started = 100.0

        async def get(self, wait):
            return Snapshot(app="Claude", ax_ok=True, text="z" * 200), 0.0

        async def shot(self, wait):
            return None, 0.0

    class Tr:
        samples = _circle(t0=99.0)

        def since(self, t0):
            return self.samples

    class Ctx:
        msgs = [{"role": "user", "content": "ये क्या है?"}]

        def get_messages(self):
            return list(self.msgs)

        def set_messages(self, m):
            self.msgs = m

    async def turn(ctx, gap):
        ctx._point_early()  # what a VADUserStoppedSpeakingFrame triggers
        await asyncio.sleep(gap)  # the STT final arrives later
        frame = SimpleNamespace(context=Ctx())
        await ctx._add_screen(frame)
        return frame.context.msgs[-1]["content"]

    ctx = ScreenContext(Pre(), tmp_path / "context.jsonl", "t", tracker=Tr())
    msg = asyncio.run(turn(ctx, 0.1))
    assert "def circled():" in msg and len(calls) == 1  # reused, not read twice

    tr = Tr()
    ctx = ScreenContext(Pre(), tmp_path / "context.jsonl", "t", tracker=tr)

    async def moved():
        ctx._point_early()
        tr.samples = _circle(t0=99.0, cx=900)  # a new circle after the pause
        frame = SimpleNamespace(context=Ctx())
        await ctx._add_screen(frame)

    calls.clear()
    asyncio.run(moved())
    assert len(calls) == 2  # the early read was for the old circle: read again
