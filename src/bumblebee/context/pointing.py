"""Pointing (Day 7, concept 20, D-028): what "ये / इसको / in dono" refers to.

    PointerTracker (thread, 30 Hz, last 10 s of the mouse)
        → read_gesture(): circle (heading turns ≥ 300°) or dwells (≤ 10 px for ≥ 300 ms)
        → point_at(): AX hit-test → file URLs, native text lines, else the pixels read by
          on-device OCR (C-026: AX frames aren't pixel truth), else AX text by frame
        → the `pointed:` line at the top of the <screen> block; a circle also gives vision a crop

Look-back starts 1.5 s before speech: people point just before or while they speak. A cursor
that never moved is only "resting" (weak evidence, used when the user says a "this" word);
a circle or a dwell after movement is deliberate.
"""

import math
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from urllib.parse import unquote, urlparse

import ApplicationServices as AX
import Quartz

from bumblebee.context import ocr
from bumblebee.context.snapshot import (
    _TEXT_ROLES,
    WALK_NODES,
    _attr,
    _bundle,
    _str,
    _wake_web_tree,
    _woken,
    pointer,
    redact,
    window_at,
)

HZ = 30
KEEP_SECS = 10.0
LOOK_BACK_SECS = 1.5
DWELL_PX, DWELL_SECS = 10.0, 0.3
PAUSE_SECS = 0.15  # a still gap this long splits strokes
CIRCLE_DEG, CIRCLE_MIN_PX = 300.0, 30.0
MAX_TARGET_CHARS = 600
TEXT_SECS = 0.08  # budget for finding text under a gesture (web/Electron)
POINT_BOX = (160, 10)  # half-width, half-height around a dwell point: its line, roughly
OCR_PAD = 4  # points around the box for OCR: glyphs cut by the loop's edge still read


class PointerTracker:
    """Samples the mouse into a ring buffer from a daemon thread (~25 µs per read)."""

    def __init__(self, hz: int = HZ, keep_secs: float = KEEP_SECS, read=pointer, wake: bool = True):
        self._dt = 1.0 / hz
        self._buf: deque = deque(maxlen=int(hz * keep_secs))
        self._read = read
        self._wake = wake  # wake the web tree of whatever app the mouse is over
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="pointer", daemon=True)
            self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        if self._wake:  # load the OCR model now, not on the first circle (≈ 100–200 ms)
            try:
                ocr.warm_up()
            except Exception:
                pass
        n = 0
        while not self._stop.is_set():
            p = self._read()
            if p is not None:
                with self._lock:
                    self._buf.append((time.monotonic(), p[0], p[1]))
                n += 1
                if self._wake and n % 15 == 0:  # twice a second
                    try:
                        _wake_under(*p)
                    except Exception:  # never kill the tracker over one app
                        pass
            self._stop.wait(self._dt)

    def since(self, t0: float) -> list[tuple[float, float, float]]:
        with self._lock:
            return [s for s in self._buf if s[0] >= t0]


def _wake_under(x: float, y: float):
    """Chrome/Electron build their AX tree only when asked (once per app): do it as soon as
    the mouse is over them, so a hit-test seconds later finds text, not empty groups."""
    w = window_at(x, y)
    pid = int(w.get("kCGWindowOwnerPID", 0)) if w else 0
    if pid and pid not in _woken:
        app = AX.AXUIElementCreateApplication(pid)
        AX.AXUIElementSetMessagingTimeout(app, 0.1)
        _wake_web_tree(app, pid, _bundle(pid))


@dataclass
class Gesture:
    kind: str  # "circle" | "dwell" | "rest" | "none" | "selection" (set by the injector)
    points: list = field(default_factory=list)  # [(x, y)] dwell centres, oldest first
    box: tuple | None = None  # circle bbox (x, y, w, h) in global points
    secs: float = 0.0  # longest dwell, or the circle's duration

    @property
    def deliberate(self) -> bool:
        return self.kind in ("circle", "dwell", "selection")


def _thin(pts: list[tuple[float, float]], min_px: float = 3.0) -> list[tuple[float, float]]:
    """Drop points closer than min_px to the last kept one: jitter makes headings noise."""
    out = pts[:1]
    for p in pts[1:]:
        if math.dist(p, out[-1]) >= min_px:
            out.append(p)
    return out


def turning(pts: list[tuple[float, float]]) -> list[float]:
    """Prefix sums (degrees) of the heading change along a path: a loop adds ≈ ±360,
    a straight approach ≈ 0, a back-and-forth wiggle cancels out."""
    pts = _thin(pts)
    sums, total, prev = [0.0], 0.0, None
    for a, b in zip(pts, pts[1:], strict=False):
        h = math.atan2(b[1] - a[1], b[0] - a[0])
        if prev is not None:
            total += math.degrees((h - prev + math.pi) % (2 * math.pi) - math.pi)
        sums.append(total)
        prev = h
    return sums


def find_loop(pts: list[tuple[float, float]]) -> list[tuple[float, float]] | None:
    """The last, shortest stretch that turns ≥ CIRCLE_DEG: the loop without the approach."""
    pts = _thin(pts)
    sums = turning(pts)  # sums[k] = turning up to segment k (point k)
    for b in range(len(sums) - 1, 0, -1):
        for a in range(b - 1, -1, -1):
            if abs(sums[b] - sums[a]) >= CIRCLE_DEG:
                return pts[a : b + 1]
    return None


def _strokes(samples: list) -> list[list]:
    """Split into moving runs at pauses (≥ PAUSE_SECS within 2 px)."""
    out, cur, still_since = [], [], None
    for i, (t, x, y) in enumerate(samples):
        moved = i == 0 or math.dist((x, y), samples[i - 1][1:]) > 2
        if moved:
            still_since = None
            cur.append((t, x, y))
        else:
            still_since = still_since or samples[i - 1][0]
            if t - still_since >= PAUSE_SECS and len(cur) > 2:
                out.append(cur)
                cur = []
    if len(cur) > 2:
        out.append(cur)
    return out


def _dwells(samples: list) -> list[tuple[float, float, float]]:
    """(x, y, secs) for each stay within DWELL_PX for ≥ DWELL_SECS, close ones merged."""
    out, i = [], 0
    while i < len(samples):
        t0, x0, y0 = samples[i]
        j = i
        while j + 1 < len(samples) and math.dist(samples[j + 1][1:], (x0, y0)) <= DWELL_PX:
            j += 1
        secs = samples[j][0] - t0
        if secs >= DWELL_SECS:
            run = samples[i : j + 1]
            cx = sum(s[1] for s in run) / len(run)
            cy = sum(s[2] for s in run) / len(run)
            if out and math.dist(out[-1][:2], (cx, cy)) <= 2 * DWELL_PX:
                px, py, ps = out[-1]
                out[-1] = (px, py, ps + secs)
            else:
                out.append((cx, cy, secs))
        i = j + 1
    return out


def read_gesture(samples: list) -> Gesture:
    """The gesture in these (t, x, y) samples: the last circle wins, else the dwells."""
    if len(samples) < 3:
        return Gesture("none")
    for stroke in reversed(_strokes(samples)):
        loop = find_loop([(x, y) for _, x, y in stroke])
        if loop is None:
            continue
        xs, ys = [p[0] for p in loop], [p[1] for p in loop]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        if w >= CIRCLE_MIN_PX and h >= CIRCLE_MIN_PX:
            secs = stroke[-1][0] - stroke[0][0]
            return Gesture("circle", box=(min(xs), min(ys), w, h), secs=secs)
    dwells = _dwells(samples)
    moved = any(math.dist(s[1:], samples[0][1:]) > DWELL_PX for s in samples)
    if dwells and moved:
        return Gesture("dwell", [(x, y) for x, y, _ in dwells], secs=max(s for *_, s in dwells))
    if not moved:
        _, x, y = samples[-1]
        return Gesture("rest", [(x, y)], secs=samples[-1][0] - samples[0][0])
    _, x, y = samples[-1]  # moving the whole time: no clear target
    return Gesture("none", [(x, y)])


# --- hit-testing: what is under a point --------------------------------------------------


@dataclass
class Pointed:
    gesture: Gesture
    app: str = ""
    role: str = ""
    text: str = ""  # the lines or element text under the gesture (redacted)
    files: list = field(default_factory=list)  # file paths under dwell points
    ms: float = 0.0
    source: str = ""  # lines (native API) | ocr (pixels) | frames (AX by frame) | selection

    def line(self) -> str:
        """The block line. Empty when nothing useful was found."""
        g = self.gesture
        how = {
            "circle": "circled",
            "dwell": f"pointed at ({len(g.points)} spot{'s' if len(g.points) > 1 else ''})",
            "rest": "the mouse rests on",
            "selection": "selected",
        }.get(g.kind, "")
        if not how or not (self.text or self.files):
            return ""
        where = f" in {self.app}" if self.app else ""
        parts = [f'what the user means by "ये / इसको / this" ({how}{where}):']
        if self.files:
            parts += [f"file: {f}" for f in self.files]
        if self.text:
            parts.append(self.text)
        return "\n".join(parts)


def _system():
    s = AX.AXUIElementCreateSystemWide()
    AX.AXUIElementSetMessagingTimeout(s, 0.1)
    return s


def _element_at(system, x: float, y: float):
    err, el = AX.AXUIElementCopyElementAtPosition(system, x, y, None)
    return el if err == AX.kAXErrorSuccess else None


def _param(el, name: str, arg):
    err, v = AX.AXUIElementCopyParameterizedAttributeValue(el, name, arg, None)
    return v if err == AX.kAXErrorSuccess else None


def _index_at(el, x: float, y: float) -> int | None:
    """Character index under a point in a native text view (Terminal, TextEdit)."""
    pt = AX.AXValueCreate(AX.kAXValueCGPointType, Quartz.CGPoint(x, y))
    rng = _param(el, "AXRangeForPosition", pt)
    if rng is None:
        return None
    ok, r = AX.AXValueGetValue(rng, AX.kAXValueCFRangeType, None)
    if not ok:
        return None
    return int(r[0] if isinstance(r, tuple) else r.location)  # pyobjc gives (loc, len)


def _lines(el, first: int, last: int) -> str:
    """Text of lines first..last (character indexes) of a native text view."""
    a = _param(el, "AXLineForIndex", first)
    b = _param(el, "AXLineForIndex", last)
    if a is None or b is None:
        return ""
    out = []
    for n in range(int(min(a, b)), int(max(a, b)) + 1):
        rng = _param(el, "AXRangeForLine", n)
        s = _param(el, "AXStringForRange", rng) if rng is not None else None
        if s:
            out.append(str(s).rstrip())
    return "\n".join(out)


def _file(el) -> str:
    """A file path on the element or one of its 4 nearest parents (Finder, open/save panels)."""
    for _ in range(5):
        if el is None:
            return ""
        u = _attr(el, "AXURL")
        if u is not None and hasattr(u, "absoluteString"):
            # Finder's Recents/search views give file *reference* URLs (file:///.file/id=…):
            # filePathURL resolves them to the real path (Dec 8 15:22, C-029)
            real = u.filePathURL() if hasattr(u, "filePathURL") else None
            url = str((real or u).absoluteString())
            if url.startswith("file://"):
                return unquote(urlparse(url).path)
        el = _attr(el, "AXParent")
    return ""


def _frame(el) -> tuple[float, float, float, float] | None:
    pos, size = _attr(el, "AXPosition"), _attr(el, "AXSize")
    if pos is None or size is None:
        return None
    ok1, p = AX.AXValueGetValue(pos, AX.kAXValueCGPointType, None)
    ok2, z = AX.AXValueGetValue(size, AX.kAXValueCGSizeType, None)
    if not (ok1 and ok2):
        return None
    return float(p.x), float(p.y), float(z.width), float(z.height)


def _overlaps(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _contains(outer, inner) -> bool:
    return (
        outer[0] <= inner[0]
        and outer[1] <= inner[1]
        and outer[0] + outer[2] >= inner[0] + inner[2]
        and outer[1] + outer[3] >= inner[1] + inner[3]
    )


def _texts_in(root, box, deadline: float) -> list[tuple[float, float, str]]:
    """(y, x, text) of text elements under `root` whose frame overlaps `box`, skipping
    subtrees whose frame is off the box (web pages and Electron apps: no line API)."""
    out, stack, seen = [], [root], 0
    while stack and seen < WALK_NODES and time.perf_counter() < deadline:
        el = stack.pop()
        seen += 1
        f = _frame(el)
        if f is not None and f[2] > 0 and f[3] > 0 and not _overlaps(f, box):
            continue
        if _str(el, "AXRole") in _TEXT_ROLES:
            t = (_str(el, "AXValue") or _str(el, "AXTitle") or _str(el, "AXDescription")).strip()
            if t and f is not None:
                out.append((f[1], f[0], t))
                continue
        stack.extend(reversed(list(_attr(el, "AXChildren") or [])))
    return out


def _text_near(el, box) -> str:
    """Text whose frame overlaps `box`: climb from the hit element to the first ancestor that
    covers the box, then collect text elements there (≤ 3 tries, ≤ 80 ms)."""
    deadline = time.perf_counter() + TEXT_SECS
    tries = 0
    for _ in range(16):
        if el is None or time.perf_counter() > deadline:
            return ""
        f = _frame(el)
        if f is None or _contains(f, box):
            found = _texts_in(el, box, deadline)
            tries += 1
            if found:
                found.sort()  # reading order: top to bottom, then left to right
                lines = []
                for _, _, t in found:
                    if not lines or lines[-1] != t:
                        lines.append(t)
                return "\n".join(lines)
            if tries >= 3:
                return ""
        el = _attr(el, "AXParent")
    return ""


def _trim_middle(text: str, n: int) -> str:
    """At most n chars of whole lines around the middle: the gesture's centre, not its top
    (C-026: keeping the top dropped the circled function and kept the one above)."""
    if len(text) <= n:
        return text
    lines = text.split("\n")
    mid = len(lines) // 2
    a, b, total = mid, mid + 1, len(lines[mid])
    while True:
        grew = False
        if a > 0 and total + len(lines[a - 1]) + 1 <= n:
            a -= 1
            total += len(lines[a]) + 1
            grew = True
        if b < len(lines) and total + len(lines[b]) + 1 <= n:
            total += len(lines[b]) + 1
            b += 1
            grew = True
        if not grew:
            return "\n".join(lines[a:b])[:n]


def _devanagari_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum("\u0900" <= c <= "\u097f" for c in letters) / len(letters) if letters else 0.0


def _read_pixels(box) -> str:
    x, y, w, h = box
    return "\n".join(ocr.read_rect(x - OCR_PAD, y - OCR_PAD, w + 2 * OCR_PAD, h + 2 * OCR_PAD))


def point_at(g: Gesture) -> Pointed:
    """Blocking AX reads + OCR (≈ 5–100 ms): call from a thread."""
    t0 = time.perf_counter()
    out = Pointed(g)
    if g.kind == "none":
        return out
    system = _system()
    if g.kind == "circle":
        x, y, w, h = g.box
        spots = [(x + w / 2, y + h / 2)]
    else:
        spots = list(g.points)
    win = window_at(*spots[0])
    out.app = win.get("kCGWindowOwnerName", "") if win else ""
    texts = []
    for sx, sy in spots:
        if g.kind == "circle":
            box = g.box
        else:
            bw, bh = POINT_BOX
            box = (sx - bw, sy - bh, 2 * bw, 2 * bh)
        el = _element_at(system, sx, sy)
        if el is not None:
            out.role = out.role or _str(el, "AXRole")
            path = _file(el) if g.kind != "circle" else ""
            if path:
                if path not in out.files:
                    out.files.append(path)
                continue
            # 1. Native text views: the exact lines. Chromium/Electron answer the line API
            # with index 0 and no text instead of an error (C-025): only text counts.
            if g.kind == "circle":
                top, bottom = _index_at(el, x + w / 2, y + 2), _index_at(el, x + w / 2, y + h - 2)
                found = _lines(el, top, bottom) if top is not None and bottom is not None else ""
            else:
                i = _index_at(el, sx, sy)
                found = _lines(el, i, i) if i is not None else ""
            if found.strip():
                texts.append(found)
                out.source = out.source or "lines"
                continue
        # 2. The pixels inside the gesture (C-026: AX frames can sit far from the drawn
        # text). 3. AX text by frame: no OCR text, or Devanagari, which OCR can't read.
        seen = _read_pixels(box)
        framed = _text_near(el, box) if el is not None else ""
        if framed and (not seen.strip() or _devanagari_share(framed) > 0.3):
            texts.append(framed)
            out.source = out.source or "frames"
        elif seen.strip():
            texts.append(seen)
            out.source = out.source or "ocr"
    text = "\n".join(t for t in texts if t)
    out.text = redact(_trim_middle(text, MAX_TARGET_CHARS))
    out.ms = (time.perf_counter() - t0) * 1000
    return out
