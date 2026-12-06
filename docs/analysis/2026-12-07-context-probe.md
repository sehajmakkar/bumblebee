# Dec 7 · Screen context probe (Terminal, Chrome)

**What:** first runs of `take_snapshot()` on real apps after granting Accessibility to the Claude app (the host of the shell Bumblebee runs from). Probe: `uv run python -m bumblebee.context.snapshot --delay 4 --repeat 3`, plus in-process repeats. Page and terminal content isn't recorded here, only sizes and timings.

## Results
| App | Read # | Path | Snapshot ms | Text chars | Notes |
|---|---|---|---|---|---|
| Terminal | 1 | – | 69 | 0 | `ax_ok=False`: the system-wide query failed, so only the app name came back (window list) |
| Terminal | 2 | system | 50 | 1,455 | window title + `AXTextArea` scrollback tail |
| Terminal | 3 | system | 12 | 1,455 | warm |
| Chrome | 1 | pid (fallback) | 82–90 | 950 | window title + URL + walked web text |
| Chrome | 2–3 | system | 11–15 | 950 | warm |

## What we found
- **The first system-wide Accessibility query in a fresh process fails** with `kAXErrorCannotComplete` (-25204) in ~0.5 ms, even though `AXIsProcessTrusted()` is True. A separate test process failed 4 calls in a row. Asking the front window's app directly (`AXUIElementCreateApplication(pid)`) worked on the first try (34 ms for Chrome) (C-020).
- Warm reads are cheap: **11–15 ms** for Chrome (tree walk included) and 12 ms for Terminal, far under the 150 ms wait budget, so prefetching at speech start costs ~0 on the critical path.
- Terminal returns the whole scrollback as `AXValue`; the tail cut to 1,455 chars of the 1,500 budget works as designed.

## Fixes made
- `take_snapshot()` falls back to the front window's pid when the system-wide query fails; `Snapshot.via` records `system` or `pid`, and `logs/context.jsonl` gets a `via` column.
- `main.py` takes one throwaway snapshot in a daemon thread at startup, so the cold query is spent before the first turn.

## Still to test
- VS Code (Electron: the editor may expose little text), and a live "यह error क्या है?" turn in Terminal, VS Code and Chrome with `context.jsonl` rows and V2V p50.
