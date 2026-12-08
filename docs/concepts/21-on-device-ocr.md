# 21 · On-device OCR: reading the pixels the user circled
*Taught: Day 7 (Dec 8) · Used in: `src/bumblebee/context/ocr.py`, `src/bumblebee/context/pointing.py` (C-026, D-032)*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
**OCR** (optical character recognition) turns an image of text back into text. Apple ships an OCR engine in the Vision framework (the same one behind Live Text). It runs **on the Mac's Neural Engine**, so it's free and private, and fast enough to sit on a voice turn's critical path.

**Why we need it:** a circle is drawn on *pixels*, but the text under it came from the **accessibility tree**, which is the app's model of the UI, not a picture of it. In one pane of the Claude app, the AX frames were about 1.5× too big and about 250 pt below the drawn text. Collecting "text whose frame overlaps the circle" then returned the function *above* the one circled (C-026). OCR reads exactly what's inside the circle, in any app: scaled web views, PDFs, screenshots, canvas, video.

## Under the hood
```mermaid
flowchart LR
    box["circle box<br/>(global points)"] --> grab["CGWindowListCreateImage<br/>rect, on-screen only<br/>points ×2 = pixels"]
    grab --> det["text detection<br/>where are the lines?"]
    det --> rec["recognition (accurate)<br/>neural model reads each line"]
    rec --> obs["observations: text + confidence<br/>+ box normalised 0–1, origin bottom-left"]
    obs --> rows["sort top→bottom,<br/>join pieces on one row"]
```
- **Two stages.** Detection finds text regions. Recognition then reads each line. In `accurate` mode it's a neural sequence model that reads the whole line. `fast` reads character by character and is about 5× faster but weaker on code.
- **Language correction** is a language model that "fixes" words. It's **off** for us, because it would turn `_thin` into `thin` and `find_loop` into `find loop`.
- **Coordinates.** Each line's `boundingBox` is normalised to 0–1 with its **origin at the bottom-left**, as in Core Graphics, not the top-left as on screen. Sorting by `1 − (y + h)` gives top-to-bottom order. Pieces whose tops are within half a line height share a row and are joined left to right.
- **Retina.** The crop is requested in points, and the image comes back at 2× pixels: a 420×140 pt circle is 840×280 px.

## Numbers to remember
- Accurate OCR on a circle-sized crop: **53–77 ms warm**, 105–205 ms cold (model load) → warmed up when the pointer tracker starts (191 ms measured).
- Fast OCR: 7–14 ms warm, but it misreads code more.
- Full `point_at` with OCR on live screens: **28–73 ms**, inside the 150 ms pointing cap.
- Round-trip test: 5 lines of rendered Menlo code read back in order with identifiers exact. One stray space ("`(pts) :`"), indentation lost.
- Languages: en and about 30 others, **no Hindi / Devanagari**.

## In Bumblebee
Order of sources for "what's under the gesture" (D-032):
1. **File URL** (Finder, dwell only).
2. **Native line API** (Terminal, TextEdit): exact lines, no OCR errors. Trusted only when it returns text, since Electron answers it with index 0 (C-025).
3. **OCR of the box** (+4 pt padding): the pixel truth (C-026).
4. **AX text by frame** if OCR found nothing, or if that AX text is > 30% Devanagari, which OCR can't read.

A target over 600 chars is now trimmed **around its middle**, not from the end. Keeping the top was what dropped the circled function.

**Fresh selection:** a selection that's new since the last turn becomes the target ("what the user means by ये … (selected in App)"), and it makes the turn a screen turn on its own, like a circle. A circle still wins over it, but it wins over a dwell, because a drag-select ends with the mouse resting on its last line. A selection already seen last turn is only context.

`logs/gestures.jsonl` now records `source` (lines / ocr / frames / selection) and `lines` for each target.

## Code pointers
- `src/bumblebee/context/ocr.py`: `read_image`, `read_rect`, `warm_up`.
- `src/bumblebee/context/pointing.py`: `point_at` (source order), `_trim_middle`, `_devanagari_share`.
- `src/bumblebee/context/injector.py`: fresh selection → `Gesture("selection")`.
- Tests: `tests/test_ocr.py` (rendered code round-trip), `tests/test_pointing.py` (pixels beat misaligned frames, Devanagari fallback, centre trim, selection).

```python
req = Vision.VNRecognizeTextRequest.alloc().init()
req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
req.setUsesLanguageCorrection_(False)          # code stays as written
handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
ok, _ = handler.performRequests_error_([req], None)
for o in req.results() or []:
    bb = o.boundingBox()                       # 0–1, origin bottom-left
    top = 1.0 - (bb.origin.y + bb.size.height) # → top-down for sorting
    text = o.topCandidates_(1)[0].string()
```

## Interview questions
**Q:** You have the accessibility tree. Why OCR at all?
**A:** The tree is a model, not a picture. Its geometry can be stale or scaled (a zoomed web view reported frames 1.5× too big and 250 pt off), so mapping a pixel gesture to the tree can pick the wrong element. OCR reads the pixels the user actually circled. I keep the tree where it's exact (native line APIs) and for scripts OCR can't read.

**Q:** Why not send the crop to the vision LLM?
**A:** About 1 s and a rate-limited budget (about 1–2 images/min on the free tier), against 60 ms locally, for a question that only needs the text. The vision model is for visuals: charts, layout, "कैसा दिख रहा है".

**Q:** Why turn off language correction?
**A:** It's a word-level language model. On code it "corrects" identifiers (`_thin` → `thin`), and the identifier is exactly what the user asks about.

## Gotchas
- **No Devanagari.** Hindi text OCRs to junk, so that case falls back to AX text.
- Indentation is lost and stray spaces appear around punctuation: fine for explaining code, not for copying it.
- The cold first request costs about 200 ms, so warm it up off the critical path.
- The capture needs Screen Recording permission (already granted for vision); without it the image is just the wallpaper.
- The capture is of what's *on screen*: a circle over a window hidden behind another reads the front one, which is what the user sees.
