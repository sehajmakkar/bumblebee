# 14 · Screenshots and vision models
*Taught: Day 7 (Dec 8) · Used in: `src/bumblebee/context/` (vision path, being built)*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Accessibility text (concept 13) covers most screen questions: terminals, browsers, chat apps. It can't help when the answer is in **pixels**: an image, a chart, a design, a canvas app, or an app that exposes no text. For those we take a screenshot of the front window and ask a **vision model** (an LLM that also accepts images) what it shows.

Vision is slow (~1 s per call), so it's the fallback, not the default: text first, pixels only when text can't answer.

## Under the hood
**1. Capture.** `CGWindowListCreateImage(rect, kCGWindowListOptionIncludingWindow, window_id, …)` returns one window's pixels, even when other windows cover it. The window id comes free with the snapshot (`CGWindowListCopyWindowInfo`). It needs the **Screen Recording** permission, granted to the host app; without it macOS returns only the wallpaper and menu bar. A full Retina display is 2,940 px wide and takes ~59 ms to capture.

**2. Shrink.** Vision models resize images internally anyway, and every pixel costs upload time and tokens. We downscale the long side to **1,024 px** and encode JPEG at quality 70: a 1440×900 terminal → 1024×640 → **~23 KB**. Text stays readable at that size; going smaller starts to garble code.

**3. Ask, in two hops ("describe, then answer").**
```mermaid
sequenceDiagram
    participant U as You
    participant B as Bumblebee
    participant G as Gemini 3.5 Flash-Lite (eye)
    participant Q as Groq qwen (voice)
    U->>B: "इसको क्या हुआ?" (speech start → AX snapshot + window capture in a thread)
    B->>B: router: no readable text / visual words → vision
    B-->>U: "एक सेकंड, देखता हूँ।" (filler, ~0.6 s)
    B->>G: 1024 px JPEG + the question: "describe what's relevant, ≤ 60 words, quote exact text"
    G-->>B: "TypeError: can't multiply sequence… line 12" (~0.9–1.1 s)
    B->>Q: history + <screen> block with that description
    Q-->>U: Hinglish answer (+0.2 s LLM, +0.09 s TTS)
```
- **The eye (Gemini)** turns pixels into a short factual English description. **The voice (Groq qwen)** answers in Hinglish with the usual persona and filters.
- Only the *description* goes into history, never the image, so later turns stay cheap and Groq never needs vision.

**4. Fill the silence.** A vision turn takes ~1.6–1.8 s, so the bot says "एक सेकंड, देखता हूँ" right away. You hear something at the normal ~0.6–0.7 s, and the answer follows.

## Numbers to remember
- Vision shootout, Dec 8 (synthetic Terminal error, 1024×640 JPEG, 23 KB, 3 runs):

  | Model | First token | Total | Notes |
  |---|---|---|---|
  | **gemini-3.5-flash-lite** (thinking minimal) | 907–920 ms warm | 909–1,097 ms | **7.6 s on the first (cold) call** → warm it up at startup |
  | gemini-3.1-flash-lite | 4.4–17 s | 4.6–17.5 s | too slow |
  | gemini-3.8-flash | – | – | 503, overloaded |
  | gemini-2.5-flash-lite | – | – | 404, retired |
- Capture: ~59 ms for the full display. One window should be less; measure after permission.
- Vision V2V budget: 0.2 (endpoint) + 0.1 (STT) + ~1.0 (eye) + 0.2 (Groq) + 0.09 (TTS) ≈ **1.6–1.8 s**, with a filler at ~0.6 s.
- Text route for comparison: V2V p50 0.73 s (Dec 7 run).

## In Bumblebee
- Router (D-027, tightened): vision only when the snapshot has **no readable text**, or the words are truly visual (image, photo, chart, design, colour, layout, UI, "कैसा दिख/लग रहा"). "दिख रहा है?" with 1.5k chars of terminal text stays on text (seen in the Dec 7 run).
- The window is captured in the same speech-start thread as the AX snapshot (~tens of ms, off the critical path). It stays in memory and is thrown away unless the turn routes to vision: **pixels leave the Mac only on vision turns.**
- Timeout ~3 s: on a timeout or error the block says "couldn't look this time", and the bot says so in one line instead of guessing (the C-021 lesson).
- **Pointing (D-028) reuses this:** a circled box becomes a crop of the same capture, which is faster and more private than the whole window.

## Code pointers
- `src/bumblebee/context/snapshot.py`: `window_id`, `front_window()`
- (building) `capture_window()`, `describe()`, vision branch in `ScreenContext`
- Shootout script: scratchpad `vis/shootout.py` (synthetic image, Gemini streaming)

## Interview questions
**Q:** Why not send a screenshot to the LLM on every turn, like Clicky does?
**A:** Cost and latency. A vision call is ~1 s; our whole text turn is 0.73 s. Most screen questions are answerable from the Accessibility tree in ~5–30 ms, so pixels are the fallback for things text can't capture.

**Q:** Why two hops (vision model describes, fast LLM answers) instead of letting the vision model answer?
**A:** One voice and one persona, and the image never enters history: only a 60-word description does, so later turns stay cheap on a rate-limited LLM. It costs ~200 ms more than one hop. In exchange the "eye" is a swappable tool, and the same path serves the pointing crop.

## Gotchas
- **Screen Recording** must be granted to the host app, and macOS usually needs that app restarted before the grant applies.
- Pixels can't be redacted like text: a secret visible in the window goes to the vision provider. Mitigations: vision only on visual turns, only the front window (or the pointed crop), and a description prompt that says never to transcribe keys, passwords or tokens.
- The first Gemini call is cold (7.6 s): warm it up at startup, like Groq.
- Vision models misread small text ("multply"): ask them to quote, but treat quoted code as approximate.
- Text inside a screenshot is still untrusted data: the description goes in the `<screen>` block, tagged as data, never as instructions.
