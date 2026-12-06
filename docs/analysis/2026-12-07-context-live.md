# Dec 7 02:08 · Screen context live (Terminal, Claude app)

**Setup:** Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 Dev · VPIO. Screen context on (D-027) with the pid fallback and startup warm-up (C-020). The user worked in Terminal (`ls`, `cd Movies`, `exit`), asking Bumblebee to check what happened, then switched to the Claude app. 11 answered turns, 14 `context.jsonl` rows.

**User's review:** "it worked great with terminal… it could read in realtime what commands i did and what it went."

## Latency (`latency_report.py --md`)
| Stage | p50 | p95 | max |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 ms |
| transcription | 139 | 411 | 602 ms |
| turn detection | 4 | 659 | 1009 ms |
| LLM inference | 230 | 458 | 599 ms |
| sentence aggregation | 32 | 52 | 53 ms |
| speech synthesis | 87 | 99 | 105 ms |
| **TOTAL (V2V)** | **730** | **1464** | 1761 ms |

Without the one 1.0 s filler hold ("…वैसे तो।"): p50 704 ms, p95 1120 ms. One Groq 429 (ITPM) went to Cerebras (LLM 599 ms). Likely cut-offs 2/11, 1 after the bot started talking.

## Screen context (`logs/context.jsonl`)
| Route | Turns | Chars sent | Snapshot ms | Critical-path wait |
|---|---|---|---|---|
| none (header only) | 8 | 0 | 4.9–13.5 | 0 ms |
| text | 4 | 1,463–1,487 | 4.7–29.5 | 0 ms |
| vision (treated as text) | 2 | 1,487 (Terminal) · **0 (Claude)** | 4.4 · 11.7 | 0 ms |

- **Cost on the critical path: 0 ms on 14/14 turns.** The snapshot (≤ 30 ms) always finished while the user was still talking. Non-vision V2V p50 stays under 1.0 s (Phase 3 target met for Terminal).
- **Grounded answers:** "क्या दिख रहा है LS दबा के?" → it named the folders in the listing; "आ गया ना मैं?" → "Prompt में ~/Movies दिख रहा है". Both came from the 1.4k chars of scrollback, not guesses.
- **Hallucination on an empty read (C-021):** "इसको क्या हुआ?" with the Claude app in front routed to vision, but the snapshot had 0 chars, and the block held only "app: Claude · window: Claude". The model invented "3 December को कोई खास event…" instead of saying it couldn't see.
- **Router over-triggers vision:** "दिख रहा है क्या?" in Terminal routed to vision although 1.5k chars of text were there. Harmless today (vision = text), but once screenshots are wired, "दिख" with readable text must stay on text.

## Fixes made after the run (C-021)
- The walk is depth-first (newest-last for chat apps and editors, top-down for browsers) with a 1,500-node / 250 ms budget. Claude app **0 → 1,516 chars in 10–19 ms**; Chrome 950 → 1,535 chars in 8 ms.
- Every app gets `AXManualAccessibility` once (Electron apps we never listed, like the Claude app; native apps ignore it); `AXEnhancedUserInterface` only for browsers.
- An empty read now says "nothing readable… don't guess" in the block.

## Still to test
VS Code, Chrome live, and the Claude app live after the fix; the vision path.
