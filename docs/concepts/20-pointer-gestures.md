# 20 · Pointer gestures: cursor tracking, circle/dwell detection, AX hit-testing
*Taught: Day 7 (Dec 8) · Used in: `src/bumblebee/context/pointing.py`, `context/injector.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
"ये क्या है?" is ambiguous on a screen with 2,000 words. People resolve "ये" by pointing. Bumblebee does the same: it watches the mouse while you talk, and if you circle something or rest the cursor on it, "ये" becomes *that* line, file or region. Without it, the only anchor is the focused window, which fails whenever you look at one window and type in another (C-023: the graph beside the focused Claude window).

## Under the hood
```mermaid
flowchart LR
    t["PointerTracker<br/>30 Hz · last 10 s<br/>CGEventGetLocation (25 µs)"] --> g["read_gesture()<br/>1.5 s before speech → turn end"]
    g -->|circle| c["bbox"]
    g -->|dwell ≥ 300 ms| d["points"]
    c --> h["AX hit-test<br/>AXUIElementCopyElementAtPosition"]
    d --> h
    h --> txt["text lines<br/>(AXRangeForPosition → AXLineForIndex)"]
    h --> f["files<br/>(AXURL / AXFilename up the parents)"]
    c --> crop["screen crop → vision"]
    txt --> b["pointed: line in &lt;screen&gt;"]
    f --> b
    crop --> b
```
1. **Tracking.** A daemon thread reads the global mouse position every 33 ms (`CGEventGetLocation`, ~25 µs, no permission needed) into a ring buffer of 300 samples (10 s). Points are in global display points, top-left origin, the same space as window bounds and AX frames.
2. **Reading the gesture.** At turn end we take the samples from 1.5 s before speech start (people point *just before* or while they speak) to now, and split them into **strokes** at pauses.
   - **Dwell:** the cursor stays within 10 px for ≥ 300 ms. If it moved before settling, it's a deliberate dwell; if it never moved in the whole window, it's just a resting cursor (weaker evidence).
   - **Circle:** walk the path and add up how much its *heading* turns (each change wrapped to ±180°, points thinned to ≥ 3 px apart so jitter isn't counted). A loop adds ≈ ±360°, a straight approach ≈ 0°, a back-and-forth wiggle cancels out. The **shortest stretch that turns ≥ 300°** is the loop, so the approach movement before it isn't part of the box (my first try, winding around the stroke's centroid, put the approach inside the box). Both box sides must be ≥ 30 px.
3. **Hit-testing.** `AXUIElementCopyElementAtPosition(system, x, y)` asks the window server which app owns that point, then asks that app which element is there. Measured: **18 ms cold, 0.3 ms warm**. From the element:
   - native text views (Terminal, TextEdit): `AXRangeForPosition` gives the character under the point, `AXLineForIndex` its line, `AXStringForRange` the line text. A circle gives the lines from its top edge to its bottom edge.
   - web and Electron (Chrome, VS Code, Claude): the hit often lands on an empty wrapper (Chrome: a page-sized AXGroup with no children, 13 levels below the web area). So climb to the first ancestor whose frame covers the box, then walk down collecting text elements whose **frame overlaps the box**, skipping subtrees off the box. Sorted top-to-bottom, that's the line(s) you pointed at.
   - Finder: `AXURL` (a `file://` URL) or `AXFilename` on the element or one of its parents. Two dwells give two files ("in dono").
4. **Vision.** For a circle on a vision turn, the eye gets a **crop** of the circled region (+40 px) instead of the whole window: fewer pixels, more detail, and no guessing which part you meant.

## Numbers to remember
- Sampling: 30 Hz = 33 ms per sample; 10 s buffer = 300 samples; read cost ~25 µs → < 0.1% of one core.
- Hit-test: 18 ms first call in a process, 0.3 ms after (measured Dec 8, Chrome).
- Dwell: ≤ 10 px for ≥ 300 ms. Circle: heading turns ≥ 300°, box ≥ 30 × 30 px. Look-back: 1.5 s before speech.
- Text under a point in web/Electron apps (frames, no line API): 11–20 ms in the Claude app; Chrome didn't answer text-marker queries.
- Circle crop: ~37 ms for 300 × 200 pt, ~33 KB.
- Budget (D-028): text pointing adds ≤ 50 ms p50 on the critical path.

## In Bumblebee
- D-028 chose pointing over media/volume tasks; tasks 2 (point at 2 PDFs → merge) and 5 (circle an error → explain → fix) depend on it.
- The pointed target goes *first* in the `<screen>` block, labelled as what "ये/इसको/in dono" refers to, and stays data, not instructions.
- A resting cursor is weak evidence, so it's used only when you say a "this" word; a circle or a deliberate dwell also makes "ये" alone count as a screen question.
- Every turn with a gesture logs kind, box, hit-test ms and what was found (sizes only, no screen text) to `logs/gestures.jsonl`.

## Code pointers
- `src/bumblebee/context/pointing.py`: `PointerTracker`, `read_gesture()`, `point_at()`
- `src/bumblebee/context/injector.py`: the `pointed:` line, crop for vision
- `src/bumblebee/context/snapshot.py`: `pointer()`, `window_at()`, `capture_rect()`

**Key code** (circle test, `pointing.py`):
```python
def turning(pts):                       # prefix sums of heading change, degrees
    pts = _thin(pts)                    # ≥ 3 px apart: jitter isn't turning
    sums, total, prev = [0.0], 0.0, None
    for a, b in zip(pts, pts[1:]):
        h = math.atan2(b[1] - a[1], b[0] - a[0])
        if prev is not None:            # wrap to the shortest turn, -180..180
            total += math.degrees((h - prev + math.pi) % (2 * math.pi) - math.pi)
        sums.append(total)
        prev = h
    return sums

def find_loop(pts):                     # the last, shortest stretch turning ≥ 300°
    sums = turning(pts)
    for b in range(len(sums) - 1, 0, -1):
        for a in range(b - 1, -1, -1):
            if abs(sums[b] - sums[a]) >= CIRCLE_DEG:
                return pts[a : b + 1]   # its bbox is what was circled
```

## Interview questions
**Q:** Why not ask the vision model what the user is pointing at?
**A:** Screenshots don't include the cursor, a vision call costs ~1 s and ~2k tokens, and the OS already knows exactly which element is under a point: an AX hit-test is 0.3 ms and returns real text, not OCR.

**Q:** How do you tell a circle from a random mouse movement?
**A:** Total heading change along the path: a loop turns ~360°, a line ~0°, a wiggle cancels. Take the shortest stretch that turns ≥ 300° so the approach isn't in the box, require ≥ 30 px each side so jitter can't qualify, and split strokes at pauses.

**Q:** Isn't a resting cursor a false positive waiting to happen?
**A:** Yes, so it's weak evidence: used only when the user says "this/ये", and labelled as resting rather than deliberate. A dwell after movement or a circle is strong evidence.

## Gotchas
- AX hit-testing needs Accessibility; without it only the window under the point (window list) is known.
- Some apps answer the hit-test with a big container (AXGroup, AXScrollArea): walk down for text, or up for a file URL, within a budget.
- Retina: AX and CG use points, not pixels; the crop is captured in points and scaled.
- Bumblebee's own window (the terminal it runs in) is a valid target: don't special-case it.
- **A stub answer looks like success.** Chromium implements `AXRangeForPosition` but returns index 0 for every point, with no error. Judge each step of a fallback chain by its output (non-empty text), not by its error code (C-025: 0/12 circles had text until this).
