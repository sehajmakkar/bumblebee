# 13 · macOS Accessibility API + TCC permissions
*Taught: Day 6 (Dec 6) · Used in: `src/bumblebee/context/snapshot.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Every Mac app exposes a tree of UI elements (windows, buttons, text areas, web areas) so screen readers like VoiceOver can work. Any process the user trusts can read that tree, which is how Bumblebee reads another app's text without screenshots or OCR. On Day 7 the same elements become things the agent can press and type into.

**TCC** (Transparency, Consent and Control) is the macOS permission system that guards this. Reading the AX tree needs *Accessibility*; screenshots need *Screen Recording*; the global hotkey needs *Input Monitoring*.

## Under the hood
```mermaid
flowchart TB
    sys["AXUIElementCreateSystemWide()"] -->|AXFocusedApplication| app["App element (pid 812, Terminal)"]
    app -->|AXFocusedWindow| win["Window · AXTitle = 'zsh — 120×40'"]
    win -->|AXFocusedUIElement| ta["AXTextArea · AXValue = whole scrollback<br/>AXSelectedText = what you highlighted"]
    win -->|AXChildren| kids["buttons, static text, web areas…"]
```
- An element is an opaque handle (`AXUIElementRef`) to a node in *another process*. Each attribute read (`AXUIElementCopyAttributeValue`) is a **synchronous IPC round trip** (a Mach message), typically 0.1–5 ms.
- A busy or hung app can block that call for seconds. `AXUIElementSetMessagingTimeout(el, 0.1)` caps it. Read the focused element first; walk children only with a node and time budget.
- **Lazy trees:** Chrome and Electron apps (VS Code, Slack) only build the web-content part of the tree when an assistive app asks. Setting `AXManualAccessibility` (Electron) or `AXEnhancedUserInterface` (Chrome) to true on the app element is that request.
- **Which app is in front:** in a process without an AppKit run loop, `NSWorkspace.frontmostApplication()` can be stale. The system-wide element's `AXFocusedApplication` (or the front-most on-screen window from `CGWindowListCopyWindowInfo`) is always current.
- **TCC grants go to the host,** not to Python: the terminal app that runs `uv run bumblebee` (Terminal, iTerm, VS Code, the Claude app's terminal). `AXIsProcessTrustedWithOptions({AXTrustedCheckOptionPrompt: True})` opens the system prompt; the switch lives in System Settings → Privacy & Security → Accessibility. A signed Swift app would get its own entry (post-ship).

## Numbers to remember
- One AX attribute read: ~0.1–5 ms (IPC); our timeout 100 ms per call.
- Walk budget: ≤ 400 nodes, ≤ 150 ms. Text kept: ≤ 1,500 characters.
- You speak for 1–3 s; the snapshot needs tens of ms: prefetching at speech start costs ~0 on the critical path.

## In Bumblebee
- D-007: context in Python via pyobjc first; a Swift app can take over AX and ScreenCaptureKit later behind the same interface.
- Screen text is untrusted data (prompt-injection defence) and secrets are redacted before anything leaves the Mac.

## Code pointers
- `src/bumblebee/context/snapshot.py`: `take_snapshot()`, `focused_app()`, `_attr()`
- `uv run python -m bumblebee.context.snapshot --delay 3`: probe the app you switch to

## Interview questions
**Q:** How do you read another app's content on macOS without OCR?
**A:** Through the Accessibility tree, the API VoiceOver uses: system-wide element → focused app → focused window → focused element, then its value or selected text. Each read is an IPC call into that app, so I cap it at 100 ms and run the whole snapshot in a thread started at speech start, which takes it off the critical path.

**Q:** Why does reading VS Code or Chrome return almost nothing at first?
**A:** They build their accessibility tree lazily for performance. You have to set `AXManualAccessibility` / `AXEnhancedUserInterface` on the app to tell it an assistive client is present, and then the web content shows up.

## Gotchas
- Permission is per host app: switching from Terminal to iTerm means granting again.
- A terminal's `AXValue` is the *whole* scrollback: take the tail.
- `AXEnhancedUserInterface` can slow window animations in some apps; set it only on the app being read.
