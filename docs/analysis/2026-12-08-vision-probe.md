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
