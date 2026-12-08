"""On-device text recognition (concept 21): the text actually drawn in a screen rectangle.

AX frames are the app's model of the UI, not a picture of it: some panes (a scaled web
preview, C-026) report text far from where it's drawn. A circle is drawn on pixels, so its
text is read from pixels: Apple Vision, on the Neural Engine, nothing leaves the Mac.

    grab_rect (CGWindowList, points → ×2 pixels) → VNRecognizeTextRequest (accurate)
        → one observation per line: text + normalised box (origin bottom-left!)
        → rows top to bottom, pieces on one row joined left to right

No Hindi/Devanagari model (en and a few European/East Asian scripts only): Devanagari comes
back empty or as junk, and the caller falls back to AX text.
"""

import time

import Vision

from bumblebee.context.snapshot import grab_rect


def _request():
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(False)  # code: keep "_thin", "find_loop" as written
    return req


def read_image(img) -> list[str]:
    """Lines of text in a CGImage, top to bottom. Blocking (≈ 50–80 ms warm): use a thread."""
    if img is None:
        return []
    req = _request()
    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    ok, _ = handler.performRequests_error_([req], None)
    if not ok:
        return []
    pieces = []  # (top, height, left, text), top measured downwards from the image top
    for o in req.results() or []:
        cands = o.topCandidates_(1)
        if not cands:
            continue
        bb = o.boundingBox()
        top = 1.0 - (bb.origin.y + bb.size.height)
        pieces.append((top, bb.size.height, bb.origin.x, str(cands[0].string())))
    pieces.sort()
    rows: list[list] = []  # pieces whose tops are within half a line height share a row
    for top, h, left, text in pieces:
        if rows and abs(top - rows[-1][0][0]) < 0.5 * max(h, rows[-1][0][1]):
            rows[-1].append((top, h, left, text))
        else:
            rows.append([(top, h, left, text)])
    return [" ".join(t for *_, t in sorted(r, key=lambda p: p[2])) for r in rows]


def read_rect(x: float, y: float, w: float, h: float) -> list[str]:
    """Lines of text visible in a screen rectangle (global points)."""
    return read_image(grab_rect(x, y, w, h))


def warm_up() -> float:
    """The first request loads the model (≈ 100–200 ms): pay that before the first turn."""
    t0 = time.perf_counter()
    read_rect(0, 0, 64, 24)
    return (time.perf_counter() - t0) * 1000
