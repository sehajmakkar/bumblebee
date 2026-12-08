"""On-device OCR (concept 21, C-026): code drawn into an image reads back in order, as written."""

import time

import CoreText
import Quartz
from Foundation import NSAttributedString

from bumblebee.context import ocr

CODE = [
    "def _thin(pts, min_px=3.0):",
    "    out = pts[:1]",
    "    return out",
    "def find_loop(pts):",
    "    sums = turning(pts)",
]


def _render(lines, scale=2, line_pt=18, width_pt=420):
    """Like a Retina code pane: 13 pt Menlo, 18 pt lines, white on a dark background."""
    w, h = width_pt * scale, (len(lines) * line_pt + 12) * scale
    ctx = Quartz.CGBitmapContextCreate(
        None,
        w,
        h,
        8,
        0,
        Quartz.CGColorSpaceCreateDeviceRGB(),
        Quartz.kCGImageAlphaPremultipliedLast,
    )
    Quartz.CGContextSetRGBFillColor(ctx, 0.12, 0.12, 0.12, 1)
    Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(0, 0, w, h))
    font = CoreText.CTFontCreateWithName("Menlo", 13 * scale, None)
    white = Quartz.CGColorCreateGenericRGB(0.9, 0.9, 0.9, 1)
    attrs = {CoreText.kCTFontAttributeName: font, CoreText.kCTForegroundColorAttributeName: white}
    for i, text in enumerate(lines):
        line = CoreText.CTLineCreateWithAttributedString(
            NSAttributedString.alloc().initWithString_attributes_(text, attrs)
        )
        Quartz.CGContextSetTextPosition(ctx, 8 * scale, h - (i + 1) * line_pt * scale)
        CoreText.CTLineDraw(line, ctx)
    return Quartz.CGBitmapContextCreateImage(ctx)


def test_code_reads_back_in_order_and_as_written():
    img = _render(CODE)
    ocr.read_image(img)  # warm the model
    t0 = time.perf_counter()
    got = ocr.read_image(img)
    ms = (time.perf_counter() - t0) * 1000
    # Order and identifiers exact ("_thin" kept: no autocorrect). OCR drops indentation and
    # may add a stray space ("(pts) :"), so compare without whitespace.
    squash = lambda lines: ["".join(t.split()) for t in lines]  # noqa: E731
    assert squash(got) == squash(CODE), got
    assert ms < 300  # ≈ 50–80 ms warm on an M4; generous for CI


def test_blank_image_reads_nothing():
    assert ocr.read_image(_render([])) == []
    assert ocr.read_image(None) == []
