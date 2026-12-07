# 14 · Screenshots and vision models
*Taught: Day 7 (Dec 8) · Used in: `src/bumblebee/context/vision.py`, `snapshot.py` (`capture_window`), `injector.py` (`_look`)*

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
    participant G as Eye: Groq qwen3.8 (Gemini on 429)
    participant Q as Voice: Groq qwen
    U->>B: "इसको क्या हुआ?" (speech start → AX snapshot + window capture in a thread, ~40 ms)
    B->>B: router: pixel words, or no readable text → vision
    B->>G: 1024 px JPEG (~150 KB) + the question: "describe what's relevant, ≤ 60 words"
    Note over B,U: only if no answer after 1.0 s: "एक सेकंड, देखता हूँ।"
    G-->>B: "TypeError: can't multiply sequence… line 12" (Groq 0.65–0.92 s)
    B->>Q: history + <screen> block with that description
    Q-->>U: Hinglish answer (+0.2 s LLM, +0.09 s TTS)
```
- **The eye** turns pixels into a short factual English description. Surprise of the day: the voice model itself (qwen3.8 on Groq) reads images, in ~0.7–0.9 s steady, so it's the eye too; Gemini is the fallback when Groq's per-minute token budget runs out. **The voice (Groq qwen)** answers in Hinglish with the usual persona and filters.
- Only the *description* goes into history, never the image, so later turns stay cheap and Groq never needs vision.

**4. Fill the silence, only when it helps.** "एक सेकंड, देखता हूँ" is ~1.2 s of audio. On Groq's ~0.7 s answer it would *delay* the real answer, so it's said only if the eye hasn't answered after 1.0 s (the Gemini fallback, 1.3–6.8 s).

## Numbers to remember
- Capture + scale + JPEG of the front window: **34–48 ms warm** (~110 ms cold); a real 1024 px window ≈ **150 KB** (a flat synthetic one: 23 KB).
- Eye on a real window (Dec 8):

  | Model | Time | Notes |
  |---|---|---|
  | **Groq qwen3.8-27b** | **654–921 ms, steady** | ~1,900 input tokens/image vs 7,000/min free tier shared with the voice → 3rd call in a minute got a 429 |
  | Gemini 3.5 Flash-Lite | 1.3–6.8 s (median ~2 s) | time is all before the first token (queueing); 1,217 → 398 image tokens didn't help; 3.9–7.6 s cold |
  | Gemini 3.1 Flash-Lite | 4.6–17 s | too slow |
  | Gemini 3.8 Flash / 2.5 Flash-Lite | 503 / 404 | overloaded / retired |
- Vision turn V2V ≈ 0.2 (endpoint) + 0.1 (STT) + ~0.8 (eye) + 0.2 (voice LLM) + 0.09 (TTS) ≈ **1.4 s** on Groq. Text route p50: 0.73 s.
- Lesson in measuring: a synthetic test image said Gemini takes ~1 s; real windows said 1.3–6.8 s. Measure on real inputs.

## In Bumblebee
- Router (D-027, tightened): vision only when the snapshot has **no readable text**, or the words are truly visual (image, photo, chart, design, colour, layout, UI, "कैसा दिख/लग रहा"). "दिख रहा है?" with 1.5k chars of terminal text stays on text (seen in the Dec 7 run).
- The window is captured in the same speech-start thread as the AX snapshot (~tens of ms, off the critical path). It stays in memory and is thrown away unless the turn routes to vision: **pixels leave the Mac only on vision turns.**
- Timeout 4 s: on a timeout or error the block says "couldn't look this time", and the bot says so in one line instead of guessing (the C-021 lesson). D-029 has the full decision.
- **Pointing (D-028) reuses this:** a circled box becomes a crop of the same capture, which is faster and more private than the whole window.

## Code pointers
- `src/bumblebee/context/snapshot.py`: `window_id`, `front_window()`
- `snapshot.py`: `capture_window()` (CGWindowListCreateImage → scale by drawing → JPEG), `take_snapshot(capture=True)`
- `vision.py`: `Vision.describe()` (Groq → Gemini on 429), `warm_up()`
- `injector.py`: `ScreenContext._look()` (timeout, conditional filler), `strip_filler()`
- Try it: `uv run --env-file .env python -m bumblebee.context.snapshot --delay 3 --ask "इसको क्या हुआ?"`

## Grounding across turns, and which window (Dec 8, C-023)
**What and why.** "Describe, then answer" puts the evidence (the description) in one turn's `<screen>` block. History keeps one screen at a time, so that block is stripped the next turn. Follow-ups like "2020 में कितना?" have no look words, so they don't trigger a new look. The model then had **no numbers** and filled in plausible ones (50, 20, 70 for a true 48, 40, 56). The eye was right 6/6; the *memory policy* threw the evidence away.

**How it works now.**
```mermaid
flowchart LR
    v["vision turn<br/>describe screenshot"] --> m["Seen: (window id, title) keys<br/>+ description + time"]
    f["later turn<br/>route none/text"] --> c{"same window focused<br/>or under the pointer?<br/>age ≤ 180 s"}
    m --> c
    c -->|yes| b["block gets: what Preview · graph.webp<br/>showed N s ago: …"]
    c -->|no| h["header only"]
```
- **Cost:** ~100 tokens of text per follow-up; no new image, no Groq image budget. The pointer check reuses the capture the prefetcher already took at speech start (~90 ms in its thread, 0 ms on the critical path).
- **Staleness guard:** the window id *and* title must match (a new Chrome tab or document changes the title), and the description is labelled with its age and dropped after 180 s (`vision_keep_secs`).
- **Persona rule:** values about the screen come only from the block. If one isn't there, say so. Agree with a correction only if the block shows it ("हाँ, सही पकड़ा" with no data was sycophancy).

**Which window: pointer before focus.** `front_window()` = top of the z-order = the *focused* app. With two windows side by side, the one you're looking at is often not the focused one (the graph in Preview, focus in Claude, where Bumblebee runs). Vision turns now capture the window under the mouse (`CGEventGetLocation` in the same top-left global points as `kCGWindowBounds`, first hit front to back), falling back to the front window. If that's a different window from the focused one, the focused app's AX text is left out of the block so the two don't mix. This is the first step of pointing (concept 20).

**Then C-024 (05:01 re-test):** one description per window, and each new look overwrote it. The eye answers the *question* ("what's the scale?"), so a narrow look replaced the broad one and the bars were "forgotten". Now looks **accumulate** per window (oldest first, capped at 1,200 chars), and every description starts with a one-sentence overview of the whole window. Rule of thumb: when each observation is question-shaped, memory has to be additive.

**Check:** why not just keep every old `<screen>` block in history? *Tokens and staleness: each block is up to ~1,500 chars of AX text, and the screen changes. Keeping the one short description, only while its window is still there, gets the grounding without either cost.*

**Interview line:** "Perception was right and the answer was still wrong, because the context policy dropped the evidence after one turn. I made the evidence sticky, keyed to the window it came from, with an age label and an expiry, and told the model that screen facts come only from that evidence."

**Key code** (`context/injector.py`):
```python
def recall(self, now, keep_secs, *cands) -> str:
    age = now - self.t
    if age > keep_secs:
        return ""                       # too old: the screen may have changed
    if not any(c and c.window_id and (c.window_id, c.window) in self.keys for c in cands):
        return ""                       # not the same window (focused or pointed at)
    return f"what {self.where} showed when you looked {age:.0f} s ago …:\n{self.text}"
```

## Interview questions
**Q:** Why not send a screenshot to the LLM on every turn, like Clicky does?
**A:** Cost and latency. A vision call is ~1 s; our whole text turn is 0.73 s. Most screen questions are answerable from the Accessibility tree in ~5–30 ms, so pixels are the fallback for things text can't capture.

**Q:** Why two hops (vision model describes, fast LLM answers) instead of letting the vision model answer?
**A:** One voice and one persona, and the image never enters history: only a 60-word description does, so later turns stay cheap on a rate-limited LLM. It costs ~200 ms more than one hop. In exchange the "eye" is a swappable tool (Groq first, Gemini on a 429), and the same path serves the pointing crop.

**Q:** Why not always play a "let me look" filler?
**A:** Because it's ~1.2 s of audio and the fast eye answers in ~0.7 s: the filler would make the answer later. It only plays if the eye hasn't answered after 1 s.

## Gotchas
- **Screen Recording** must be granted to the host app, and macOS usually needs that app restarted before the grant applies.
- Pixels can't be redacted like text: a secret visible in the window goes to the vision provider. Mitigations: vision only on visual turns, only the front window (or the pointed crop), and a description prompt that says never to transcribe keys, passwords or tokens.
- The first Gemini call is cold (3.9–7.6 s): warm it up at startup, like Groq.
- `CGWindowListCreateImage` ignores the JPEG encoder's max-size option: scale by drawing into a smaller bitmap context.
- A focused system alert or Spotlight owns no normal window: fall back to the front-most window id.
- Vision models misread small text ("multply"): ask them to quote, but treat quoted code as approximate.
- Text inside a screenshot is still untrusted data: the description goes in the `<screen>` block, tagged as data, never as instructions.
