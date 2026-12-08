# Live run 05:18 (Dec 8): first pointing test

**Setup:** Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 Dev · VPIO. Pointing on (`config [context] pointing = true`).
**What the user did:** small talk, then opened `pointing.py` in the Claude app's file pane and circled or rested on one function at a time, asking "इस function का मतलब?", "ये जो if लगाया है?", "ये @ में लिखा है?".
**Verdict:** gestures were **detected correctly on 13 of 14 screen turns** (11 circles, 3 dwells). But **0 of 12 hit-tests returned any text**, so the bot never knew what was circled. It explained whichever function happened to be first in the 1.5k-char window of nearby text, and the user had to correct it five times.

## Latency (`scripts/latency_report.py --md`)

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 121 | 142 | 142 |
| turn detection | 6 | 1011 | 1012 |
| LLM inference | 284 | 607 | 749 |
| sentence aggregation | 27 | 90 | 98 |
| speech synthesis | 86 | 92 | 99 |
| **TOTAL** | **872** | **1707** | 1870 |

16 turns. Two filler holds (below) take p95 to 1.7 s. Without them, p50 is 827 ms and p95 1,164 ms. LLM p95 comes from Cerebras: Groq returned 429 (tokens-per-minute limit) on 6 of the 13 turns that carried a screen block. Cerebras took 434–749 ms, against Groq's 195–338 ms.

## Pointing, turn by turn (`logs/gestures.jsonl`, `logs/context.jsonl`)

| Turns | Gesture | Route | Hit-test | Pointed text | Result |
|---|---|---|---|---|---|
| 1–5 (small talk) | rest | none | – | – | correct: no screen |
| 6 | dwell 0.8 s | none | – | – | correct: no screen question |
| 7–19 (13 screen turns) | 11 circles (box 143×62 to 385×302 px, 2.0–4.4 s), 2 dwells | text ×12, none ×1 | 1.7–10.5 ms, role `AXStaticText` ×9 / `AXGroup` ×3 | **0 chars ×12** | bot explained the wrong function on 5 turns; user corrected each one |

The only right target came from **selection**: "क्या है ये लिखा हुआ?" with `@dataclass` selected got a correct decorator answer. Selection uses another path (`AXSelectedText`).

### Root cause: on Electron, the line API returns a fake index of 0 and short-circuits the fallback

I probed the same app after the run, hit-testing the Claude window at 30 grid points:

| Step | Native view (Terminal, TextEdit) | Claude app (Electron), all 30 points |
|---|---|---|
| `AXRangeForPosition` → index | the real character index | **0** everywhere (not an error) |
| `_lines(top, bottom)` | the lines | `""` |
| `_text_near(el, box)` (frame overlap) | – | **87–466 chars in 0.5–9.5 ms** |

In `point_at`, a circle tries the line API first, and if both indexes are not `None` it appends `_lines(...)` and `continue`s. Chromium answers the query with `{0, 0}` instead of an error, so the line path "succeeds" with an empty string, and the frame-text fallback, which works, never runs. Chrome gives the same: `idx 0 0 → lines 0`.

How it got past testing: the frame-text path was validated live in the Claude app by calling `_text_near` directly, and the end-to-end unit test monkeypatches `point_at`. No test covered the step that chooses between the two paths. Logged as **C-025**.

### Second miss: a circle without "ये" routed to `none`
"नहीं strong sign मतलब।" (the user said "@ sign का मतलब") came 2 s after a circle. It has no deictic word, so `route()` returned `none` and the bot said it couldn't see the code. A circle is deliberate on its own; it shouldn't also need "ये / इस".

## Other findings

| # | Finding | Evidence | Fix idea |
|---|---|---|---|
| 1 | **"का मतलब" held as a filler, +1.0 s.** In "इस function का मतलब।", मतलब is the noun "meaning", not the trailing "matlab…" | 2 turns: V2V 1,870 and 1,653 ms; `turn detection` 1,011 ms | treat मतलब as a filler only when it's not after का/की/के |
| 2 | **Groq 429 on screen turns.** About 1.5k chars of screen text plus Devanagari history crosses the free-tier tokens-per-minute limit | 6/13 screen turns → Cerebras (+150–400 ms) | send the pointed target with a shorter nearby window (≈ 600 chars) when a gesture hit; Dev tier is still your call |
| 3 | **Cerebras answers drift.** Turn 7 ("इस line का मतलब") answered about its own earlier joke and ignored the screen; turn 15 explained the wrong line for "@" | 2 of 6 Cerebras turns ungrounded | pointing fixes the "which one" part; Cerebras quality is still a known weakness |
| 4 | **Romanised Hindi came back.** It started on "Hello." (an English-only turn → "sab badhiya, how can I help?") and the history then snowballed | 9 of 18 replies mostly romanised, from both Groq and Cerebras | open (romanised regression); a per-turn reminder when the last reply was romanised is the cheap fix |
| 5 | **The bot said "Sale"** (साले, a mild slur) to "क्या हाल है साहब के?" | 1 reply | persona line: never use slurs or गाली, even as banter |
| 6 | STT errors: "बढ़िया" → "बुढ़िया" (the bot then joked about the user's "name"); "@ sign" → "strong sign" | 2 turns | none needed; note for the benchmark set |
| 7 | Barge-in held up: 9 interruptions, 0.0–0.3 ms VAD→silence, interrupted replies trimmed to what was heard | `bargein.jsonl` | – |

## Fix plan
1. **C-025:** in `point_at`, take the line-API text only if it's non-empty, otherwise fall through to `_text_near`. Add a test with a fake element that returns index 0 and empty lines, expecting the frame text.
2. Make a circle route to the screen without a deictic word. A dwell still needs one, since the mouse rests on things by accident.
3. Make "का/की/के मतलब" at the end of a turn not count as a filler.
4. When there's a pointed target, cap the nearby text at about 600 chars to cut tokens and 429s.
5. Add a persona line against slurs.

### Applied (same day)
| Fix | Check |
|---|---|
| 1. C-025 line-API fallback | new test fails on old code (`''`), passes now; real `point_at` on the Claude app: circles **8/8** with text (77–303 chars, 2–21 ms), dwells 7/8 (was 0/12 live) |
| 2. Circle alone routes | "नहीं strong sign मतलब।" + circle → `text`; resting cursor or dwell without "ये" still `none` |
| 3. का/की/के मतलब | "इस function का मतलब।" no longer held; "हाँ तो मतलब" still held. "strong sign मतलब" (STT dropped का) still holds 1 s |
| 4. Nearby text 600 chars when pointed | block ≈ 1k chars shorter on pointed turns |
| 5. No slurs | persona line; check on the next run |

213 tests pass, 1 xfailed. Not yet verified live: the voice-loop re-test below.

Re-test the same flow: circle a function in the Claude file pane and ask "इस function का मतलब?". Expect `pointed (circle, N ms)` in the log and `chars > 0`, `used: true` in `gestures.jsonl`.

## Live run 14:35: re-test, and "it answers the function above"

**Latency** (9 turns): p50 **856** / p95 1363 ms; endpointing 200, STT 149 / 235, turn detection 7 / 508, LLM 257 / 503, TTS 89 / 97. The two slow turns were Smart Turn INCOMPLETE fallbacks (+0.5 s grace), not filler holds.

**What improved:**
- Pointing now delivers: **7/7 circles** returned text (`used: true`, hit-test 2.6–14.4 ms).
- Groq 429 on **1 of 7** screen turns (was 6/13), since the pointed block is shorter.
- **0 romanised replies** (was 9/18). One Cerebras reply used odd forms ("ढूँढत आ", "करत आ").
- No slurs.

**What the user saw:** circling a function got an answer about **the function above it**. The evidence confirms it:

| Check | Finding |
|---|---|
| Target size | **7/7 targets were exactly 600 chars**, the `MAX_TARGET_CHARS` cap. Lines are sorted top-down and cut from the end, so the cap keeps the lines *above* and drops the bottom of the circle |
| Lines vs box | Last circle was 178 pt tall (≈ 9 code lines), but its target held ≥ 17 lines before the cut. Collecting by frame overlap gathers about 2× the circled area |
| Example | Turn 2: end of `_lines`, all of `_file`, then `_frame` cut mid-line. Bot: "`_file`". User: "ये function जिसपे मैं hover कर रहा हूँ" (the circled one was lower) |
| Order | One target began with a `def _param` line followed by the *end* of `_lines`: some elements report frames that don't match where they're drawn |
| Frames vs pixels (probe) | Drew every AX text frame over a capture of the Claude window: the main UI (sidebar, chat, todo list) matches the pixels exactly; the **embedded browser preview** (a scaled page) reports frames ≈ 1.5× larger and ≈ 250 pt lower than the text on screen. I couldn't re-check the code pane; it wasn't on screen |

So there are two causes: the cap trims from the wrong end, and AX frames aren't pixel truth in every pane. Logged as **C-026**.

**Pixel truth is cheap:** Apple's on-device text recognition (Vision `VNRecognizeTextRequest`) on circle-sized crops of the Claude window took **7–14 ms (fast) / 53–77 ms (accurate)** warm, 105–205 ms cold. That's well inside the 150 ms pointing cap.

**Fix plan (proposed):**
1. A circle reads its own crop with local OCR, which gives the text actually inside the circle in any app (scaled panes, PDFs, images, canvas). AX stays for native text views, where the line API is exact.
2. If a target is over the cap, trim around the box centre instead of keeping the top.
3. Log the collected span against the box (`span_y`, `n_lines`) in `gestures.jsonl` so drift is measurable.

### Applied (same evening)
| Fix | Check |
|---|---|
| OCR the circled crop (D-032) | `tests/test_ocr.py`: 5 rendered code lines read back in order, identifiers exact (one stray space, indentation lost); live `point_at` 28–73 ms; warm-up 191 ms at tracker start |
| Trim around the centre | test: 40 lines → the middle ≈ 15, whole and in order |
| Fresh selection = "ये" | tests: selected-then-asked gets the "selected in Claude" target without "ये"; same selection next turn is only context; a circle beats it |
| Log `source`, `lines` | in `gestures.jsonl` |

220 tests pass. Not yet verified live: circling in the Claude code pane, and selecting then asking.

## Live run 14:51: OCR circles and selection, verified

**Setup:** same stack (Sarvam · Groq qwen · Cartesia · VPIO), Claude app with `pointing.py` open in the code pane; circles, dwells and selections, 13 turns.

**Latency:**

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 175 | 363 | 397 |
| turn detection | 127 | 156 | 156 |
| LLM inference | 255 | 488 | 636 |
| sentence aggregation | 60 | 184 | 214 |
| speech synthesis | 96 | 135 | 147 |
| **TOTAL** | **968** | **1168** | 1186 |

Smart Turn stalls 0/13 · resumed < 1.5 s after the turn ended 3/13 (all merged into one turn, 0 after the bot spoke). The `turn detection` p50 of 127 ms isn't Smart Turn: it's the pointing wait (below). Without it: **p50 845 / p95 1036 ms**.

**Pointing (`gestures.jsonl`, 12 gestures, 8 routed):**

| Source | Delivered | Notes |
|---|---|---|
| Circle, OCR | 1/2 | `find_loop` circled → 7 lines, 138 chars, `source: "ocr"`, 124 ms. Answer named `find_loop` correctly (C-026 fix works live). OCR noise (`ptsla`, `sums[al`) didn't hurt |
| Selection | 2/2 + 1 late | "pid", "AXUIElementCreateSystemWide", `_devanagari_share`: each answered right, 0 ms |
| Dwell / rest | 0/5 | all hit the 150 ms cap |

**Problems:**
1. **Pointing over its cap (C-027):** 6/8 routed gestures timed out, each adding ≈ 150 ms to the reply and returning nothing. The first circle was one of them, so the bot answered from nearby text of a web page ("Claude बनाम Deepgram") and the user barged in. Cause: OCR per spot, started at turn end. Isolated OCR: 33 ms per dwell line, 49–61 ms per circle; live circle 124 ms; dwell 3–4 spots ≈ 130 ms. Before OCR: 3–14 ms.
2. **Selection made while talking (C-028):** the snapshot is taken at speech start, so a selection made while saying "ये" shows up a turn late. The user had to say "ये जो मैंने select किया हुआ है अब".
3. **Answer quality:** "इसका क्या use है?" about `find_loop` got a generic "handwriting या signature verification" before the user asked "इस file के context में"; one Marathi word ("किती"). 0 romanised replies, 0 Groq 429.

### Applied (same evening)
| Fix | Check |
|---|---|
| Start pointing at the VAD stop, reuse it at turn end if the gesture is the same (C-027) | test: a 120 ms read fits the 150 ms cap only when started early; a changed gesture is read again. Fails on the old code. 221 tests pass |
| C-028 | logged, fix deferred (user's call): re-read the selection at the VAD stop |

Not yet verified live: the early start (expect `turn detection` back to ≈ 5 ms and dwells delivering text).
