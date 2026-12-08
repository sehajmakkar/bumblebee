"""Snapshot of what you're looking at: app, window, selection, text near the focus (concept 13).

Read through the Accessibility (AX) tree, the API VoiceOver uses, so no pixels or OCR:

    system-wide → AXFocusedApplication → AXFocusedWindow (AXTitle)
                                       → AXFocusedUIElement (AXSelectedText, AXValue)
                                       → a bounded walk of the window (AXStaticText values)

Every attribute read is a synchronous IPC call into that app, so each one is capped at
`AX_TIMEOUT` and the whole snapshot runs in a thread started when you begin speaking
(`ContextPrefetcher`, Day 6). Terminal's focused AXTextArea holds the whole scrollback: we keep
the tail. Chrome and Electron apps (VS Code, Slack) build their web tree only after an
assistive client asks, so the first read of such an app sets AXManualAccessibility /
AXEnhancedUserInterface and may come back thin.

Needs the Accessibility permission for the app that runs Bumblebee (TCC). Without it,
`Snapshot.ax_ok` is False and only the app name (from the window list) is known.

Vision (Day 7, concept 14): with `capture=True` the same thread also grabs the front window's
pixels as a ≤ 1024 px JPEG (~30 ms capture + ~20 ms scale/encode). The image stays in memory
and leaves the Mac only if the turn routes to vision. Needs Screen Recording (TCC).

Probe: `uv run python -m bumblebee.context.snapshot --delay 3`, then switch to an app.
Add `--ask "इसको क्या हुआ?"` to capture the window and run the vision model on it.
"""

import argparse
import re
import time
from dataclasses import dataclass, field

import ApplicationServices as AX
import Quartz

AX_TIMEOUT = 0.1  # s per attribute read: a hung app can't stall the voice
WALK_NODES = 1500  # max elements visited when the focused element has no text
WALK_SECS = 0.25  # runs while you speak (prefetch), so it is off the critical path
MAX_CHARS = 1500  # screen text kept for the LLM (~400–600 tokens)

# Browsers: read the page top-down (the rest are read newest-last) and get
# AXEnhancedUserInterface, which wakes Chromium's web tree but can slow window animations.
BROWSERS = {
    "com.google.Chrome",
    "com.brave.Browser",
    "com.microsoft.edgemac",
    "com.apple.Safari",
    "company.thebrowser.Browser",  # Arc
}
_TEXT_ROLES = {"AXStaticText", "AXTextArea", "AXTextField", "AXHeading", "AXLink", "AXCell"}
_woken: set[int] = set()  # pids we already asked to build their web tree

# Secrets never leave the Mac: API keys, tokens, "password: …" (screen text is sent to the LLM)
_SECRETS = [
    re.compile(r"\b(?:sk|pk|rk|gsk|xox[abpr])[-_][A-Za-z0-9_\-]{16,}"),  # OpenAI/Stripe/Groq/Slack
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),  # AWS access key id
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),  # GitHub tokens
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),  # JWT
    re.compile(
        r"(?i)(\w*(?:api[_-]?key|secret|token|password|passwd|pwd)\w*)(\s*[:=]\s*)(\S+)"
    ),  # NAME = value, incl. GROQ_API_KEY=… (over-redacts `max_tokens = 400`: fine)
    re.compile(r"\b[A-Fa-f0-9]{40,}\b|\b[A-Za-z0-9+/]{48,}={0,2}"),  # long hex / base64 blobs
]


def redact(text: str) -> str:
    """Replace anything that looks like a credential with [redacted]."""
    for i, pat in enumerate(_SECRETS):
        if i == 4:
            text = pat.sub(lambda m: f"{m.group(1)}{m.group(2)}[redacted]", text)
        else:
            text = pat.sub("[redacted]", text)
    return text


def tail(text: str, max_chars: int = MAX_CHARS) -> str:
    """The last `max_chars` of text, starting on a line boundary (a terminal's newest output)."""
    text = text.rstrip()
    if len(text) <= max_chars:
        return text
    cut = text[-max_chars:]
    nl = cut.find("\n")
    return cut[nl + 1 :] if 0 <= nl < max_chars // 2 else cut


@dataclass
class Snapshot:
    app: str = ""
    bundle: str = ""
    pid: int = 0
    window: str = ""
    window_id: int | None = None
    role: str = ""  # focused element's AX role
    selection: str = ""
    text: str = ""  # text near the focus, tail-capped and redacted
    url: str = ""
    ax_ok: bool = False  # False = no Accessibility permission (or the app refused)
    via: str = ""  # "system" (focused app) or "pid" (front window's app, fallback)
    ms: float = 0.0
    parts_ms: dict = field(default_factory=dict)
    image: bytes | None = field(default=None, repr=False)  # front window JPEG (capture=True)

    def header(self) -> str:
        """One line for every turn (~25 tokens)."""
        bits = [f"app: {self.app or 'unknown'}"]
        if self.window:
            bits.append(f"window: {self.window[:80]}")
        if self.url:
            bits.append(f"url: {self.url[:100]}")
        return " · ".join(bits)

    def has_text(self, min_chars: int = 80) -> bool:
        return len(self.selection) + len(self.text) >= min_chars


def screen_capture_allowed(prompt: bool = False) -> bool:
    """Screen Recording permission for this process's host app. prompt=True asks once.
    macOS usually applies a new grant only after the host app restarts."""
    if Quartz.CGPreflightScreenCaptureAccess():
        return True
    return bool(Quartz.CGRequestScreenCaptureAccess()) if prompt else False


def capture_window(window_id: int, max_px: int = 1024, quality: float = 0.7) -> bytes | None:
    """One window's pixels (even if covered) as a JPEG with the long side ≤ max_px."""
    img = Quartz.CGWindowListCreateImage(
        Quartz.CGRectNull,
        Quartz.kCGWindowListOptionIncludingWindow,
        window_id,
        Quartz.kCGWindowImageBoundsIgnoreFraming | Quartz.kCGWindowImageNominalResolution,
    )
    return _jpeg(img, max_px, quality)


def capture_rect(
    x: float, y: float, w: float, h: float, max_px: int = 1024, quality: float = 0.8
) -> bytes | None:
    """What's visible in a screen rectangle (global points), e.g. a circled region."""
    return _jpeg(grab_rect(x, y, w, h), max_px, quality)


def grab_rect(x: float, y: float, w: float, h: float):
    """CGImage of what's on screen in a rectangle (global points; pixels are ×2 on Retina)."""
    return Quartz.CGWindowListCreateImage(
        Quartz.CGRectMake(x, y, w, h),
        Quartz.kCGWindowListOptionOnScreenOnly,
        Quartz.kCGNullWindowID,
        Quartz.kCGWindowImageDefault,
    )


def _jpeg(img, max_px: int, quality: float) -> bytes | None:
    if img is None:
        return None
    w, h = Quartz.CGImageGetWidth(img), Quartz.CGImageGetHeight(img)
    if not w or not h:
        return None
    scale = min(1.0, max_px / max(w, h))
    if scale < 1.0:  # the encoder's max-size option is ignored here, so scale by drawing
        sw, sh = int(w * scale), int(h * scale)
        ctx = Quartz.CGBitmapContextCreate(
            None,
            sw,
            sh,
            8,
            0,
            Quartz.CGColorSpaceCreateDeviceRGB(),
            Quartz.kCGImageAlphaNoneSkipLast,
        )
        Quartz.CGContextSetInterpolationQuality(ctx, Quartz.kCGInterpolationHigh)
        Quartz.CGContextDrawImage(ctx, Quartz.CGRectMake(0, 0, sw, sh), img)
        img = Quartz.CGBitmapContextCreateImage(ctx)
    data = Quartz.CFDataCreateMutable(None, 0)
    dest = Quartz.CGImageDestinationCreateWithData(data, "public.jpeg", 1, None)
    Quartz.CGImageDestinationAddImage(
        dest, img, {Quartz.kCGImageDestinationLossyCompressionQuality: quality}
    )
    return bytes(data) if Quartz.CGImageDestinationFinalize(dest) else None


def pointer() -> tuple[float, float] | None:
    """Mouse position in global points (top-left origin, same space as window bounds)."""
    ev = Quartz.CGEventCreate(None)
    if ev is None:
        return None
    p = Quartz.CGEventGetLocation(ev)
    return p.x, p.y


def window_at(x: float, y: float) -> dict | None:
    """The top-most normal window under a point (the list is front to back)."""
    for w in _normal_windows():
        b = w.get("kCGWindowBounds") or {}
        bx, by = b.get("X", 0), b.get("Y", 0)
        if bx <= x < bx + b.get("Width", 0) and by <= y < by + b.get("Height", 0):
            return w
    return None


def capture_front(max_px: int = 1024) -> Snapshot:
    """The pixels of the window you're pointing at (else the front window), without touching
    Accessibility (window list + capture only), so a slow app's AX tree can't hold up vision.

    Pointer first: on Dec 8 the graph sat in Preview *beside* the focused Claude window, and
    "front" (= focused) captured Claude. Runs in its own thread."""
    t0 = time.perf_counter()
    snap = Snapshot(via="front")
    pos = pointer()
    w = window_at(*pos) if pos else None
    if w is None:
        ws = _normal_windows()
        w = ws[0] if ws else None
    else:
        snap.via = "pointer"
    if w is not None:
        snap.app = w.get("kCGWindowOwnerName", "")
        snap.pid = int(w.get("kCGWindowOwnerPID", 0))
        snap.window_id = int(w.get("kCGWindowNumber", 0)) or None
        snap.window = str(w.get("kCGWindowName") or "")  # needs Screen Recording; else ""
    if snap.window_id and screen_capture_allowed():
        snap.image = capture_window(snap.window_id, max_px)
    snap.ms = snap.parts_ms["capture"] = (time.perf_counter() - t0) * 1000
    return snap


def trusted(prompt: bool = False) -> bool:
    """Is this process (its host terminal app) allowed to read other apps? prompt=True asks."""
    return bool(AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt: prompt}))


def _attr(el, name: str):
    err, value = AX.AXUIElementCopyAttributeValue(el, name, None)
    return value if err == AX.kAXErrorSuccess else None


def _str(el, name: str) -> str:
    v = _attr(el, name)
    return str(v) if isinstance(v, str) else ""


MIN_WINDOW = (200, 120)  # smaller layer-0 windows are hover bubbles, tooltips, popovers


def _normal_windows(pid: int | None = None) -> list[dict]:
    """On-screen app windows, front to back. Skips Chrome's link-hover bubble and similar
    small or invisible windows: on Dec 8 one was captured instead of the page (10 KB)."""
    opts = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements
    out = []
    for w in Quartz.CGWindowListCopyWindowInfo(opts, Quartz.kCGNullWindowID) or []:
        if w.get("kCGWindowLayer") != 0 or float(w.get("kCGWindowAlpha", 1.0)) == 0.0:
            continue
        if pid is not None and int(w.get("kCGWindowOwnerPID", 0)) != pid:
            continue
        b = w.get("kCGWindowBounds") or {}
        if b.get("Width", 0) < MIN_WINDOW[0] or b.get("Height", 0) < MIN_WINDOW[1]:
            continue
        out.append(w)
    return out


def front_window() -> tuple[str, int, int | None]:
    """(app name, pid, window id) of the front-most normal window. Needs no permission."""
    for w in _normal_windows():
        return (
            w.get("kCGWindowOwnerName", ""),
            int(w.get("kCGWindowOwnerPID", 0)),
            int(w.get("kCGWindowNumber", 0)) or None,
        )
    return "", 0, None


def _window_id(pid: int) -> int | None:
    for w in _normal_windows(pid):
        return int(w.get("kCGWindowNumber", 0)) or None
    return None


def _bundle(pid: int) -> str:
    from AppKit import NSRunningApplication

    app = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    return str(app.bundleIdentifier() or "") if app else ""


def _wake_web_tree(app_el, pid: int, bundle: str):
    """Ask Chromium/Electron to build its web AX tree (once per process).

    Every app gets AXManualAccessibility: Electron apps we never listed (the Claude app)
    need it, and native apps just answer kAXErrorAttributeUnsupported.
    """
    if pid in _woken:
        return
    _woken.add(pid)
    AX.AXUIElementSetAttributeValue(app_el, "AXManualAccessibility", True)  # Electron
    if bundle in BROWSERS:
        AX.AXUIElementSetAttributeValue(app_el, "AXEnhancedUserInterface", True)  # Chrome


def _walk_text(root, max_chars: int, newest_last: bool = True) -> tuple[str, str]:
    """Depth-first text of a window, within a node, time and size budget. Returns (text, url).

    Depth-first because Electron/web text sits ~15 levels below hundreds of AXGroup
    wrappers: a breadth-first walk spends its budget on the wrappers (C-021).
    newest_last=True walks last child first (chat apps, editors: the newest content is at
    the bottom, the sidebar at the top) and flips the result back into reading order.
    """
    out, url, size = [], "", 0
    seen = 0
    deadline = time.perf_counter() + WALK_SECS
    stack = [root]
    while stack and seen < WALK_NODES and time.perf_counter() < deadline and size < max_chars:
        el = stack.pop()
        seen += 1
        role = _str(el, "AXRole")
        if role == "AXWebArea" and not url:
            u = _attr(el, "AXURL")
            url = str(u.absoluteString()) if u is not None and hasattr(u, "absoluteString") else ""
        if role in _TEXT_ROLES:
            t = _str(el, "AXValue") or _str(el, "AXTitle") or _str(el, "AXDescription")
            t = t.strip()
            if t and (not out or out[-1] != t):
                out.append(t)
                size += len(t) + 1
        kids = list(_attr(el, "AXChildren") or [])
        # the stack pops from the end: push in reverse for document order
        stack.extend(kids if newest_last else reversed(kids))
    if newest_last:
        out.reverse()
    return "\n".join(out), url


def take_snapshot(
    max_chars: int = MAX_CHARS, capture: bool = False, max_px: int = 1024
) -> Snapshot:
    """Blocking (tens of ms): call it from a thread, never on the event loop.
    capture=True also grabs the front window as a JPEG (needs Screen Recording)."""
    t0 = time.perf_counter()
    snap = Snapshot()
    parts = snap.parts_ms

    system = AX.AXUIElementCreateSystemWide()
    AX.AXUIElementSetMessagingTimeout(system, AX_TIMEOUT)
    app_el = _attr(system, "AXFocusedApplication")
    if app_el is None:
        # The system-wide query can fail with kAXErrorCannotComplete even when trusted
        # (seen from the Claude app's shell, and right after an app switch). Asking the
        # front window's app directly by pid still works, so try that before giving up.
        snap.app, snap.pid, snap.window_id = front_window()
        snap.bundle = _bundle(snap.pid) if snap.pid else ""
        by_pid = AX.AXUIElementCreateApplication(snap.pid) if snap.pid else None
        if by_pid is not None:
            AX.AXUIElementSetMessagingTimeout(by_pid, AX_TIMEOUT)
        if by_pid is None or _attr(by_pid, "AXTitle") is None:  # no permission
            if capture and snap.window_id and screen_capture_allowed():
                snap.image = capture_window(snap.window_id, max_px)  # pixels still work
            snap.ms = parts["total"] = (time.perf_counter() - t0) * 1000
            return snap
        app_el = by_pid
        snap.via = "pid"

    snap.ax_ok = True
    snap.via = snap.via or "system"
    AX.AXUIElementSetMessagingTimeout(app_el, AX_TIMEOUT)
    err, pid = AX.AXUIElementGetPid(app_el, None)
    snap.pid = int(pid) if err == AX.kAXErrorSuccess else 0
    snap.app = _str(app_el, "AXTitle")
    snap.bundle = _bundle(snap.pid)
    _wake_web_tree(app_el, snap.pid, snap.bundle)
    parts["app"] = (time.perf_counter() - t0) * 1000

    win = _attr(app_el, "AXFocusedWindow")
    if win is not None:
        snap.window = _str(win, "AXTitle")
        doc = _str(win, "AXDocument")  # file URL in document apps
        snap.url = doc if doc.startswith("http") else ""
    # A focused alert, Spotlight or menu-bar app owns no normal window: fall back to the
    # front-most one so a screenshot still shows what you're looking at
    snap.window_id = _window_id(snap.pid) or front_window()[2]
    parts["window"] = (time.perf_counter() - t0) * 1000

    focused = _attr(app_el, "AXFocusedUIElement")
    if focused is not None:
        snap.role = _str(focused, "AXRole")
        snap.selection = redact(_str(focused, "AXSelectedText").strip())[:max_chars]
        value = _str(focused, "AXValue")
        if len(value.strip()) >= 40:  # a terminal or editor: the newest text is at the end
            snap.text = tail(value, max_chars)
    parts["focus"] = (time.perf_counter() - t0) * 1000

    if not snap.text and win is not None:  # browsers, chat apps: walk the visible tree
        text, url = _walk_text(win, max_chars, newest_last=snap.bundle not in BROWSERS)
        snap.text = tail(text, max_chars)
        snap.url = snap.url or url
        parts["walk"] = (time.perf_counter() - t0) * 1000

    snap.text = redact(snap.text)
    if capture and snap.window_id and screen_capture_allowed():
        snap.image = capture_window(snap.window_id, max_px)
        parts["capture"] = (time.perf_counter() - t0) * 1000
    snap.ms = parts["total"] = (time.perf_counter() - t0) * 1000
    return snap


def _probe():
    ap = argparse.ArgumentParser(description="Print what Bumblebee sees in the front app.")
    ap.add_argument("--delay", type=float, default=3.0, help="seconds to switch apps first")
    ap.add_argument("--repeat", type=int, default=2, help="snapshots (the 2nd shows warm cost)")
    ap.add_argument("--ask", default="", help='also screenshot + vision, e.g. "इसको क्या हुआ?"')
    a = ap.parse_args()
    if a.ask and not screen_capture_allowed(prompt=True):
        print(
            "✗ No Screen Recording permission for the app running this.\n"
            "  System Settings → Privacy & Security → Screen Recording → turn it on,\n"
            "  then quit and reopen that app."
        )
    if not trusted(prompt=True):
        print(
            "✗ No Accessibility permission for the app running this (e.g. Terminal).\n"
            "  System Settings → Privacy & Security → Accessibility → turn it on, then rerun.\n"
            "  Until then only the front app's name is known."
        )
    print(f"Switch to the app to read… ({a.delay:.0f} s)")
    time.sleep(a.delay)
    for i in range(a.repeat):
        s = take_snapshot(capture=bool(a.ask))
        timing = " · ".join(f"{k} {v:.0f}" for k, v in s.parts_ms.items())
        print(f"\n#{i + 1}  {s.ms:.0f} ms  ({timing} ms)  ax_ok={s.ax_ok} via={s.via}")
        print(f"  {s.header()}  · bundle {s.bundle} · role {s.role} · window id {s.window_id}")
        print(f"  selection ({len(s.selection)} chars): {s.selection[:200]!r}")
        print(f"  text ({len(s.text)} chars), last lines:")
        for line in s.text.splitlines()[-8:]:
            print(f"    │ {line[:140]}")
        if a.ask:
            _ask(s, a.ask)
        time.sleep(0.5)


def _ask(s: Snapshot, question: str):
    """Run the vision path on this snapshot's screenshot and print the timing."""
    import asyncio

    from bumblebee.config import load_config
    from bumblebee.context.vision import Vision

    if s.image is None:
        print("  👁️ no screenshot (permission, or no window)")
        return
    print(f"  👁️ capture done at {s.parts_ms.get('capture', 0):.0f} ms, {len(s.image) // 1024} KB")
    c = load_config()["context"]
    vision = Vision(c.get("vision_groq_model", ""), c.get("vision_google_model", ""))
    t0 = time.perf_counter()
    seen = asyncio.run(vision.describe(s.image, question))
    print(f"  👁️ {vision.last} {(time.perf_counter() - t0) * 1000:.0f} ms: {seen}")


if __name__ == "__main__":
    _probe()
