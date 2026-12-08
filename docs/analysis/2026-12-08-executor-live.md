# Dec 8: executor, first live runs (15:18 and 15:22)

First runs with tools on (D-033): open app, open URL, Google search, trash pointed files (`dry_run = true`, so nothing could be deleted). Same voice stack: Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 · VPIO.

## Run 15:18: apps, websites, search

**Latency** (`latency_report.py --md`, run labelled 15:19):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 186 | 344 | 669 |
| turn detection | 5 | 97 | 309 |
| LLM inference | 577 | 1103 | 1311 |
| sentence aggregation | 23 | 53 | 54 |
| speech synthesis | 90 | 118 | 126 |
| **TOTAL** | **1112** | **1644** | 1896 |

19 turns, 0 Smart Turn stalls, 3/19 resumed < 1.5 s (0 after the bot spoke). Turn detection is back to **5 ms p50** (was 127 ms at 14:51): the C-027 early pointing read is verified live, no "over 150 ms" skips. LLM p50 doubled (255 → 577 ms): tool schemas add ≈ 550 prompt tokens on command turns, and ≈ 7 requests hit Groq 429 → Cerebras.

**Actions:**

| Asked | Result |
|---|---|
| Google search "PipeCat" | ✅ done |
| Open Calendar, open Obsidian | ✅ done |
| Open VS Code | ❌ "not installed": the bundle lives in `~/Downloads`, we only looked in `/Applications` (C-031) |
| Open Docker Desktop | ❌ the bundle is `Docker.app`; "Docker Desktop" matched nothing (C-031) |
| Close Calendar | ❌ no quit tool; the model replied with the fallback line it had learned from history |
| "docs खोल दो" | model refused instead of calling `open_url` |

**Problems:**
1. **Fallback line on every tool turn (C-030):** each tool call was preceded by "हम्म, इसका जवाब नहीं बन पाया। कुछ और पूछो?", which pushed the real reply ≈ 4 s later and got copied by the model.
2. **App lookup (C-031)** as above.
3. **Groq 429 ×≈7:** Cerebras answered twice in a non-Devanagari script (dropped by the script filter). One wrong calendar date (hallucinated, no tool reads the calendar yet).
4. Barge-in fine throughout.

## Run 15:22: trash a pointed file

**Latency:**

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 154 | 182 | 186 |
| turn detection | 154 | 433 | 452 |
| LLM inference | 416 | 755 | 824 |
| sentence aggregation | 17 | 34 | 38 |
| speech synthesis | 92 | 115 | 119 |
| **TOTAL** | **1183** | **1480** | 1490 |

7 turns (1 vision turn without an LLM answer excluded). Turn detection is high because 3/7 turns were "answering the bot's question" holds (+300 ms each, by design) and one pointing read hit the 150 ms cap. Barge-in 0.2 ms VAD → silence.

**What happened:** the user selected an image in Finder's **Recents** view and said "इस file को delete कर दो" four ways. `trash_files` was called 3 times and **refused 3/3**; the readback/confirm step was never reached.

**Root cause (C-029):** in Recents, Finder's `AXURL` is a *file reference URL* (`file:///.file/id=<volume>.<inode>`), not a path. We passed it through as `file: /.file/id=…`. The model then copied it badly each time (dropped `id=`, then sent a bare file name, then added a `file:` prefix), and the allowlist compares exact strings. Two turns had no `file:` line at all (OCR'd text only), while Finder's own selection, which held the right file, was never asked.

**Side effects:**
- The fallback line again on all 3 tool turns (C-030).
- After the first refusal the model said "बढ़िया, ये work कर गया।": a false success claim. The refusal result carried no "nothing was done" note, and the fallback in history muddied it.
- Groq 429 ×2 → Cerebras (one stray-script char dropped each time); Groq vision 429 → Gemini → over 6 s, "couldn't look".

## Applied (same afternoon)

| Fix | Check |
|---|---|
| `EmptyReplyGuard` skips the fallback when a `FunctionCallsStartedFrame` arrives, checked after the 50 ms grace (C-030) | test: a tool-only reply is silent, an empty reply still gets the fallback |
| App list from Spotlight (`mdfind`, 341 apps in 41 ms, cached) + launch by bundle path; "Docker Desktop" → `Docker` by leading-word match (C-031) | VS Code → `~/Downloads/Visual Studio Code.app`, Docker Desktop → `/Applications/Docker.app` |
| `quit_app` tool (AppleScript `quit`: apps still ask to save, so `reversible`); "बंद", "close", "quit" added to the action stems | tests pass |
| File reference URLs resolved with `NSURL.filePathURL()` in the pointing reader (C-029) | live test: a temp file's `/.file/id=…` URL resolves to its real path |
| Executor maps a badly copied path to the pointed file: strips `file:`/`file://`, then accepts a name that matches **exactly one** allowed file. Never a new path; two files with the same name are refused | tests on the strings from this run |
| Finder's selection counts as pointed, read by AppleScript **only when a file tool is called and Finder is in front** (≈ 60 ms, off the voice path) | test with a fake selection |
| Refused/failed results carry "Nothing was done. Tell the user that plainly." | test |

255 tests pass. Not yet verified live: the whole trash flow (readback → "हाँ" → dry run logged; "नहीं" → nothing).

## Run 15:33: trash re-test, first full confirm loop

**Latency** (run labelled 15:34):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 203 | 852 | 1154 |
| turn detection | 210 | 908 | 958 |
| LLM inference | 434 | 997 | 1090 |
| sentence aggregation | 12 | 36 | 44 |
| speech synthesis | 91 | 112 | 119 |
| **TOTAL** | **1679** | **2784** | 3106 |

8 turns, so the percentiles are noisy. The 3.1 s turn is the readback: the tool call and the second LLM call are in series (0.44 + 0.13 + 0.95 s, Groq 429 → Cerebras), plus a 1.15 s Sarvam final. Turn detection: "हाँ डाल दो" waited 816 ms (Smart Turn said INCOMPLETE → 500 ms grace, then the 300 ms "answering the bot's question" hold). A clear yes to a pending readback shouldn't wait at all: open.

**The confirm loop works:** proposed → readback "'testing-graph.webp' को Trash में डाल दूँ?" → "हाँ डाल दो" → `confirmed` → `done` (dry run), all in `actions.jsonl`, and the frozen path is the one that ran. Nothing was moved, because `dry_run = true`.

**What still went wrong:**

| Turn | What happened | Cause |
|---|---|---|
| "file select करी हुई है, इसको delete कर दो" | no tool call; "file का नाम नहीं दिख रहा" | pointing read over 150 ms → no `file:` line, and the model had no name to pass. Finder's selection is only asked once a tool is called |
| "ये screenshot select करा हुआ है" | refused | the `file:` line held macOS's **narrow no-break space** (U+202F) in "3.24.14 PM"; the model typed a plain space |
| after "permission दे दी" | refused | the model sent the name without ".png" |
| after the refusal | "permission मिला नहीं" | model invented a reason; there's no permission involved |
| after the confirmed yes | TTS read "Done: (dry run) would trash_files" aloud, then the model said "dry-run में हूँ… permission मिलेगा तब" | the `<action>` note was English internals, not a line to say |
| before the tool call | "ये screenshot delete कर रहा हूँ" | the model talked before the result, which sounds like it's done |

Also found in the code: the pointed-files allowlist was only set when a turn *had* pointed files, so an earlier turn's files stayed allowed. Harmless here (the readback names the file), but wrong.

Groq 429 ×3 → Cerebras, with broken Hindi from Cerebras twice ("बजह मने", "साइफ िंडरम"). One Groq call hung 5.0 s with no 429 (cancelled by the user's next words).

### Applied
| Fix | Check |
|---|---|
| `trash_files` takes **no paths** by default: the executor uses the Finder selection, else the pointed files, and reads the names back. The model no longer copies paths at all | test: selection beats a hovered file; nothing selected → refused with "ask them to select" |
| Name matching folds Unicode (NFKC: U+202F → space), ignores case, accepts a name without its extension. Still needs **exactly one** match | test on this run's two strings |
| `<action>` notes end with `Say exactly: "<Hinglish line>"`: dry run → "Test mode चालू है, इसलिए confirm हो गया पर असल में कुछ नहीं हुआ।"; trash done → "'x' Trash में डाल दी। Trash से वापस निकाल सकते हो।"; no → "ठीक है, नहीं किया।" | test |
| Allowed files reset every turn | (pointing tests pass) |
| Persona: say nothing before a tool call; say the `<action>` line exactly | — |

258 tests pass. Not yet verified live. Open: skip the hold and grace for a clear yes to a pending readback; Groq token pressure on tool turns.

## Run 15:47: first real delete (dry run off, D-034)

**Latency** (12 turns):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 192 | 581 | 783 |
| turn detection | 6 | 471 | 513 |
| LLM inference | 473 | 1776 | 2533 |
| sentence aggregation | 16 | 43 | 51 |
| speech synthesis | 85 | 101 | 102 |
| **TOTAL** | **1640** | **3065** | 3846 |

Split by turn type, which the report doesn't do yet:

| Turns | n | V2V p50 | range |
|---|---|---|---|
| Talk only | 6 | **≈ 934 ms** | 774–1549 |
| With a tool call | 6 | **≈ 2198 ms** | 1731–3846 |

The run p50 of 1640 ms is just the average of the two kinds of turn. A tool turn costs **two LLM calls in series** (decide on the tool → result → write the reply); the tool itself takes 61–136 ms. Barge-in 0.2 ms VAD → silence (250 ms from speech onset). 1 likely cut-off.

**Actions (`actions.jsonl`):**

| Action | Result |
|---|---|
| Trash the selected file | ✅ readback "'…' को Trash में डाल दूँ?" → "हां हां हां डाल दो" → `confirmed` → `done` in **204 ms**, file in the Trash. The user checked it |
| Google search ×5 | ✅ all ran (61–68 ms each), but 4 were re-asks: a person's name plus a project name, spelt differently each time by the model (STT gives names in Devanagari, the model romanises them by guessing) |

**Verified live:** C-029 (the model passes no path; the Finder selection is used), C-032 (no raw note read aloud), D-034 (a real delete).

**Open:**
1. **Tool turns at ≈ 2.2 s p50**: the biggest gap to the < 1 s target. For tools whose result is fixed (open app, search, trash done), the spoken line can come from a template, which skips the second LLM call.
2. **A yes to a readback waits 437–513 ms** in turn detection (the "answering the bot's question" hold, plus Smart Turn grace). With an action pending and a clear `is_yes`, end the turn at once.
3. **Names in search queries**: the model can't spell a name it only heard. Ask back ("कैसे spell करूँ?") or search the Devanagari as said.
