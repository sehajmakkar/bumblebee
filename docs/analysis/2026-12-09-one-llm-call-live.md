# Dec 9 01:50: one LLM call per action, first live run (D-035)

First live run after D-035: fixed action outcomes are spoken from a template (`run_llm=False`), a confirmed yes runs with no LLM call, and a clear yes/no ends the turn at once. Stack unchanged: Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 · VPIO. `dry_run = false` (D-034). About 5 minutes, 23 turns logged.

## Latency

`latency_report.py --md`, run 01:50 (20 turns; 3 turns without an LLM answer excluded: 2 vision fillers and the confirmed yes):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 128 | 152 | 162 |
| turn detection | 6 | 1015 | 1061 |
| LLM inference | 368 | 1022 | 1899 |
| sentence aggregation | 21 | 83 | 84 |
| speech synthesis | 80 | 88 | 169 |
| **TOTAL** | **989** | **2342** | 3321 |

Smart Turn stalls 2/20 · without stalls p50 911 ms, p95 1380 ms · likely cut-offs 6/20 (5 resumed before the bot spoke: long spoken instructions with pauses; 1 after).

Split by turn type (by hand from `turns.jsonl`, the report doesn't split yet):

| Turns | n | V2V p50 | range | 15:47 (before D-035) |
|---|---|---|---|---|
| Talk only, Groq | 11 | **871 ms** | 723–1164 | ≈ 934 ms |
| Talk only, Cerebras (429) | 5 | 1410 ms | 1047–3321 | |
| **With a tool call** | 4 | **1294 ms** | 1157–1374 | **≈ 2198 ms** (1731–3846) |
| **Yes to a readback** | 1 | **619 ms** | | LLM reply after a 437–513 ms hold |

**Tool turns: 2198 → 1294 ms p50 (−904 ms, −41%).** The second LLM call is gone: every tool turn now has one `LLM inference` stage, then the template goes straight to TTS.

The yes turn ("हाँ, होगा।") is now the fastest turn of the run: Smart Turn said INCOMPLETE, but `answer_now` ended the turn at once (turn detection 0 ms). 619 ms = 200 endpoint + 100 STT + 319 pipeline, where the pipeline is the trash itself (181 ms) plus Cartesia's first byte (132 ms). No LLM in the path.

Where a tool turn's time goes (`open_app`, the one tool turn that ran on Groq):

| Stage | ms |
|---|---|
| endpointing wait | 200 |
| transcription | 129 |
| turn detection | 310 (the "answering the bot's question" hold: the bot had just asked "तुम बताओ?") |
| LLM inference (first token) | 354 |
| LLM tool call (rest of the call JSON) | 90 |
| function handler | 117 |
| pipeline (TTS first byte) | 146 |
| **total** | **1347** |

Without the hold that's ≈ 1040 ms. The other 3 tool turns ran on Cerebras (Groq was cooling down after a 429), with LLM 649–800 ms. So on Groq a tool turn is ≈ 150–200 ms slower than a talk turn: a tool call can't be streamed (the whole JSON has to arrive), and the handler runs before any audio.

## Actions (`actions.jsonl`)

| Asked | Result | Spoken |
|---|---|---|
| "notes app खोलना" | ✅ `open_app` Notes | "Notes खोल दिया।" (template) |
| "इसको बंद कर दे यार notes app को" | ✅ `quit_app` Notes | "Notes बंद कर दिया।" |
| Search Node.js event loop docs | ✅ `web_search` "Node.js documentation event loop" | "'…' Google पे search कर दिया।" |
| "ये website खोल सकता है जो दिख रही है?" | ✅ `open_url` to the docs page seen in the results | "Chrome में खोल दिया।" |
| Selected screenshot → "इसको delete कर दें" | ✅ `trash_files` with no paths → Finder selection → readback → "हाँ, होगा।" → confirmed → done in 181 ms | readback + "Trash में डाल दी।" (templates) |

5/5 actions did what was asked. All template lines landed in history as assistant messages, right after their tool result, and the next turns read them correctly (no fallback line, no made-up result). Verified live: C-030, C-031 (quit), C-032, C-033 (bare "हाँ।" counted as yes).

## Other turns

- **Vision:** "ये chart explain करियो" with a circle → vision described the event-loop diagram (5.5 s: Groq vision 429 → Gemini; the next look took 669 ms). "कितने phase?" → six, correct.
- **Barge-in:** 7 interruptions, 0.0–0.2 ms VAD → silence. One "ठीक है।" during a reply was a backchannel: paused 397 ms, resumed.
- Capability questions ("नया tab खोल सकता है?", "scroll कर सकता है?") were answered honestly: not yet.

## Problems

1. **Groq 429 ITPM on ≈ 1 in 2 requests (C-034).** 8 × 429 in 5 minutes. With the cooldown, Cerebras served 12 of 26 LLM requests. 4 of the 26 were cancelled because the user kept talking, but their input tokens still count against the limit. Cerebras cost +300–1500 ms per turn, and 3 of its 6 spoken talk replies had broken Hindi ("दखेंत ह", "हऐ … बटाने कहे", "सकतता"), plus one markdown list (16 symbols dropped by the script filter). Every request carries the system prompt, ≈ 550 tokens of tool schemas, 16 history messages and up to 2.5k characters of screen text; the free tier allows ≈ 7k input tokens a minute, so 2 requests a minute fit.
2. **Vision on a delete (C-035).** "मैंने ना एक screenshot select कर रखा है। इसको delete कर दें" went to vision because "screenshot" is a pixel word in the router. The readback came 5.5 s after speech end (vision 4.5 s, Groq vision 429 → Gemini), after the "एक सेकंड, देखता हूँ" filler. The trash tool reads the Finder selection itself and needs no pixels.
3. **File-name lines are long.** The readback took 7.9 s of audio and the done line 9.4 s: the full macOS screenshot name ("Screenshot 2026-12-08 at 3.24.14 PM.png") is read digit by digit, twice. The done line could drop the name (it was just confirmed) and the readback could drop the extension.
4. "दिख रहा है क्या notes पे?" got the text under the mouse, which was resting over another app's window, as "ये". Minor.

## Next

- Decide the Groq tier (paid Dev tier vs. a token diet: shorter persona, fewer history messages, screen text cap). This is the main quality risk for the demo.
- Drop "screenshot" from the vision words, or skip vision on file commands (C-035).
- Shorter file-name lines in the trash templates.
