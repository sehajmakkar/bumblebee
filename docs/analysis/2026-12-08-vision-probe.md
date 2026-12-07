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

## Live run 04:47: graph in Preview, then follow-up questions
Test image: a percentage bar graph, 2016–2021 = **80, 56, 60, 30, 48, 40 %**. 11 turns, 3 vision turns attempted.

`latency_report.py --md`, run 2026-12-08 04:47 (the filler turn is excluded):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 112 | 141 | 148 |
| turn detection | 3 | 431 | 780 |
| LLM inference | 214 | 462 | 463 |
| sentence aggregation | 20 | 51 | 67 |
| speech synthesis | 93 | 141 | 150 |
| **TOTAL** | **706** | **1224** | 1508 |

| Turn | What happened | V2V |
|---|---|---|
| "ये एक chart है… क्या दर्शा रहा है?" | Vision on **Claude** (Groq 775 ms, 183 KB): "ये chart नहीं है… debug logs" | 1.51 s |
| "अब एक ये chart है, दिख रहा है?" (Claude minimised) | Groq 429 → **Gemini 2,279 ms** on **Preview** (61 KB); filler at 1.42 s; description **6/6 values correct** | filler 1.42 s, answer **2.93 s** |
| "इससे क्या conclude कर सकते हैं?" | route `none`; "2016 के बाद लगातार गिरती रही" (wrong: 2018 and 2020 went up) | 0.70 s |
| "कितनी थी 2020 में?" | route `none`; **"50 प्रतिशत"** (truth 48) | 0.65 s |
| "But 2020 में तो 48 दिखा रहा है" | "हाँ, सही पकड़ा" (agreed with no data to check) | 0.71 s |
| "2021 में कितना?" | Groq ITPM 429 → Cerebras; **"20%"** (truth 40) | 0.87 s |
| "2016 में" | "80%" (right, but only because its own earlier reply said so) | 0.65 s |
| "2017 में" | Cerebras; **"70%"** (truth 56) | 0.88 s |
| "नहीं बस thank you" | Cerebras: "कोई बात नहैं, बस मुस्करा दून।" (broken Hindi) | 0.83 s |

**1. Wrong window (turn 2).** The Preview graph was what you were looking at, but `front_window()` takes the top of the z-order, which is the *focused* app: Claude, where Bumblebee runs and where you'd last clicked. Visible ≠ focused when windows sit side by side. Bumblebee's own host window will keep winning this in testing.

**2. Invented numbers (the main bug).** The eye was right: Gemini read all six values correctly. The voice LLM then answered 3 of 4 number questions wrong. Root cause in our code:
- `with_screen()` strips every older `<screen>` block from history (one screen at a time, to save tokens), so the description, **the only place the numbers lived**, was gone one turn later.
- Follow-ups ("2020 में कितना?") have no look words, so the router gave them `none`: just `app: Preview · window: testing-graph.webp`. No re-read, no description.
- With no data and no rule about it, the model filled in plausible numbers. Its own earlier reply had 80% and 30%, so those were right; the rest were invented. And when corrected it agreed ("सही पकड़ा") without being able to check.

**3. Smaller findings.**
- `strip_filler()` leaves an **empty assistant message** (`{'role': 'assistant', 'content': ''}`) in history where the filler was. Groq and Cerebras accepted it; some APIs reject empty turns.
- Vision's 2k image tokens + the long screen block pushed the shared Groq budget over: **3 voice turns 429'd → Cerebras** (+~0.2 s each, and worse Hindi: "नहैं", "मुस्करा दून").
- Barge-in: 3 interrupts, 0.1–0.2 ms VAD→silence; no false cut-offs.

**Fix (built Dec 8, D-030; live re-test pending):**
- Keep the last vision description for that window (app + title) and re-attach it on later turns while the same window is in front, marked with its age. No new image, no extra Groq cost.
- Persona: numbers and facts about the screen come only from the screen block. If they're not there, say so; never agree to a correction you can't check.
- Drop the empty assistant message instead of keeping it.
- Wrong window: prefer the window under the mouse pointer on vision turns (this is the start of Day 6's pointing work).

## Live run 05:01: re-test of the C-023 fix
Same graph (80, 56, 60, 30, 48, 40 %) in Preview beside the focused Claude window, mouse on the graph. 16 turns.

`latency_report.py --md`, run 2026-12-08 05:01 (3 filler turns excluded):

| Stage | p50 ms | p95 ms | max ms |
|---|---|---|---|
| endpointing wait | 200 | 200 | 200 |
| transcription | 114 | 141 | 144 |
| turn detection | 3 | 332 | 823 |
| LLM inference | 221 | 695 | 779 |
| sentence aggregation | 19 | 46 | 49 |
| speech synthesis | 88 | 116 | 120 |
| **TOTAL** | **804** | **1290** | 1461 |

**What the fix got right**
- **Pointer window:** all 14 screen reads came from `pointer` → Preview, although Claude was focused. The first vision turn ran on Groq in 819 ms, V2V 1.46 s.
- **Kept description:** 12 turns carried it (`kept_desc`). "समझाओ" gave 80 / 30 / 48 / 40, all correct, and "2019 में कितना?" gave 30, correct.

**Why it "forgot the graph" (C-024)**
| Time | Turn | What happened |
|---|---|---|
| 05:01:48 | "और ये scale किस हिसाब से?" | Preview's text dropped from 170 chars to 18 (just the file name), so "no readable text" routed it to **vision**. Groq 429 → Gemini > 6 s → timeout; answered from the kept description. **6.6 s** from end of speech to answer (filler at 1.39 s) |
| 05:01:56 | "ये जो scale लिखा हुआ है यहां पे" | Vision again (Gemini 1,321 ms). The eye is told to describe *only what's relevant to the question*, so it returned one line: "a label reading Scale : 1 cm = 10% Sales". This **replaced** the full description |
| 05:02:10–34 | "Y axis पे क्या है?", "और X में", "कौन से years?" | The kept description was now just the scale label. The model guessed "2016 से 2020" (against the new rule, Groq), then said it couldn't see 2021, then "स्क्रीन पर सिर्फ Scale… दिख रहा है" |
| 05:02:48 | "कुछ नहीं दिख रहा bar graph में?" | "graph" → vision (Gemini 1,875 ms) → full description again → correct |

Root cause in our code: one description per window, and a new look **overwrites** it. Question-focused descriptions are narrow by design, so a narrow follow-up look threw away the broad one.

**Other findings**
- **One wrong number:** "2018 में?" → "छप्पन percent" (truth 60). The kept description said 60%. That turn had gone to Cerebras (Groq 429), which misread the block.
- **Groq budget:** 5 voice turns 429'd → Cerebras (LLM 0.41–0.78 s instead of ~0.22 s), and 3 of 4 vision calls → Gemini. The ~150-token kept description and the vision images now share the free-tier budget. Real fix: Groq's Dev tier (open, your call).
- **Romanised Hindi is back:** the first 2 replies ("Bhai, main badhiya hoon, aap sunao?") and parts of 2 others were Hindi in English letters, on Groq. That's a script regression to track.
- **Filler turns:** the answer came 2.9 s after speech end (Gemini 1.3–1.9 s), with the filler at 1.39–1.41 s.
- **Barge-in:** 5 interrupts, 0.1–0.2 ms VAD→silence.

**Fix (built, D-030 update; live re-test pending):** descriptions accumulate per window, the eye opens with a whole-window overview, and vision gets 3 s when earlier looks exist. Also fixed: the filler wait ignored a vision limit under 1 s.
