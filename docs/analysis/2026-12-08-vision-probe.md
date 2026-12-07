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
