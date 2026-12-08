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
