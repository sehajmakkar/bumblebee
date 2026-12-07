# Dec 8 · Vision probe (Claude app)

**What:** `snapshot --delay 3 --ask "ये क्या दिखा रहा है?"`, run by the user from the Claude app's terminal panel, 2 snapshots in one process, after D-029. The front window was the Claude app itself.

| Read | Path | Snapshot (incl. capture) | Text chars | Image | Vision (Groq qwen3.8-27b) |
|---|---|---|---|---|---|
| 1 (cold) | pid | 169 ms (capture 55 ms of it) | 1,496 | 104 KB | 718 ms |
| 2 (warm) | system | **82 ms** (capture 26 ms of it) | 1,489 | 156 KB | **622 ms** |

- **C-021 fix confirmed live:** the Claude app gives ~1,490 chars of text (0 before the depth-first walk).
- **Vision is accurate and fast:** both descriptions named the project, the "184 tests pass" message, the commit id and the terminal panel, with no invented details. 622–718 ms is in line with the 654–921 ms measured in D-029; no Gemini fallback was needed.
- Snapshot + capture run at speech start, so the 82–169 ms stays off the critical path; only the ~0.7 s vision call is on it.

**Still to test:** a live voice run with real vision turns (vision V2V, filler rate, Groq 429 → Gemini under load) and the router on "दिख रहा है?" over text.

## Run 2 (04:43): Chrome, and Groq's image budget
| Read | App | Image | Vision |
|---|---|---|---|
| 1 | Chrome (Google results) | **10 KB** | Groq 429 (retry-after 10 s) → Gemini **5,143 ms**: "a web link to a GeeksforGeeks page" |
| 2 | Claude | 197 KB | Groq 429 (retry-after 4 s) → Gemini **4,203 ms**, accurate |

- **Wrong window captured:** on the pid path the window id came from the first layer-0 window in the list, which was Chrome's link-hover bubble, not the page (10 KB, and Gemini described "a web link"). Fix: both window pickers skip windows under 200×120 px or with alpha 0 (test added).
- **Groq pre-charges images:** a 1024 px image cost 1,927 real tokens (4,849 of 8,000/min left after it), yet a 768 px image was refused with **3,119 still left**. Groq reserves more than an image's real cost before running it, so the free tier fits only ~1–2 vision calls a minute, and the rest go to Gemini.
- **Gemini at 4.2–5.1 s would have timed out** under the 4 s cap: timeout raised to 6 s (filler still at 1 s).

**Options for the rate limit (open):** Groq's paid Dev tier (pay per token, much higher per-minute limits) would keep vision on the ~0.7 s path. Without it, expect ~1.4 s for the first vision turn in a minute and ~3–6 s (with a filler) for later ones.

## Live runs 04:44 and 04:46: vision in the voice loop
**04:44:30 (graph in Chrome, before the fixes):** 9 turns, but **6/9 got no snapshot at all** (`wait_ms` 151 = the full 150 ms budget, then nothing), including all 3 vision turns, so the graph was never captured. At the same moment a probe script of mine hung for > 60 s snapshotting, so Chrome was answering Accessibility very slowly. Root cause in our code: the screenshot was taken inside the AX snapshot, so slow AX blocked the pixels too, and `ContextPrefetcher.start()` reused the still-running read, so **one stuck read blanked every later turn**.

**04:46:58 (after the window-size fix):** vision worked end to end: `🖥️ screen → vision … vision 775 ms (183 KB)` on Groq, V2V **1.51 s** (Pipecat counts the 0.78 s vision call under "turn detection"). But the front window was the Claude app (Bumblebee runs in its terminal panel), so it correctly said "ये chart नहीं है… debug logs". The screenshot is of the window in front **when you start speaking**: click into Chrome first and use the global hotkey.

**Fixes:**
- The screenshot is its own thread (`capture_front()`: window list + capture, no Accessibility), so a slow app can't hold up vision. Measured: AX 46 ms and capture 91 ms in parallel, 0 ms critical-path wait.
- A read still running after 2 s is abandoned and a new one started (it can't blank later turns).
- Reads over 300 ms are logged (`🐢 slow screen read`) with per-stage timing, to catch the Chrome slowness next time.

**Noticed, not fixed:** when the focused element holds ≥ 40 chars (a draft in a chat box), the snapshot keeps only that and skips the window walk (Claude app: 40 chars instead of ~1,490).

**From the full 04:44 log:** with a failed read (`<screen note="not read this turn"></screen>`, empty), "ये Claude का दिख रहा है कुछ।" got **"हाँ, दिख रहा है।"**: a claim to see with no data (the C-021 pattern again; the "don't guess" line existed only for an empty read, not a failed one). Fixed: a failed read on a screen turn now says "couldn't be read… never claim to see anything". Also: reading its own logs, the model turned "0.756s" into "साढ़े सात सेकंड"; Bumblebee looking at its own terminal is a test artefact.
