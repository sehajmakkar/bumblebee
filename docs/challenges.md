# Challenges

Every real problem we hit, written so it can be retold as an interview story.
Newest first. Mark resolved entries with ✅.

## Template
```
### C-NNN · <short title> (Day N) [open | ✅ resolved]
- **Symptom:** what we saw (with numbers if any)
- **Root cause:** what was actually going on
- **Fix:** what we changed
- **Lesson:** the one-liner you'd say in an interview
```

---

## Known risks (watch list)
- **Bluetooth audio:** avoid in v1 (16 kHz HFP mic plus output latency). Wired only.
- **macOS permissions (TCC):** mic, Accessibility, Screen Recording and Input Monitoring are granted to the *terminal app* running Python, and they fail silently when missing.
- **Pipecat API churn:** fast-moving project, so pin the version and check the source instead of trusting memory or old examples.
- **False barge-ins:** Hinglish backchannels ("haan", "hmm", "accha") while the bot speaks can interrupt it by mistake.
- **Endpointing trade-off:** waiting longer through fillers means higher latency. We need a measured curve, not a guess.
- **Hinglish TTS script:** Roman vs Devanagari input changes pronunciation (D-008).
- **Hinglish WER is ill-defined:** spelling and script variants ("kya"/"kyaa"/"क्या") inflate errors, so we need a normalization step.
- **Free-tier rate limits:** benchmark runs can hit LLM/STT limits, so throttle and cache.

---

<!-- entries go below, newest first -->

### C-041 · The bot read its own planning aloud, then copied it (Dec 15) ✅ fixed in tests, live voice test pending
- **Symptom:** one reply was 959 characters of English planning ("Need concise Hinglish… No tool. Good."). The next two were `[attempt failed]` (silence) and "[tool: do_task]" spoken as words, so a PNG → JPG job never started.
- **Root cause:** all three came from Cerebras, which answered 31 of 36 requests because Groq's input-token limit kept running out (C-034). The planning came as normal text with no `<think>` tags, which is all ThinkFilter looks for. It was then saved to history as a good example: replayed with that history Cerebras called the tool 2/5 times, without history 5/5.
- **Fix:** `ThoughtFilter` between the LLM and the voice. Hindi streams straight through; a piece that is only English so far is held for a moment and checked for planning marks ("the user asks", a tool's name, `[tool: …]`). Once planning starts, the rest of that reply is dropped, because what follows is drafts of the same answer. If nothing was said yet, the model is asked once more. The three live leaks are now unit tests, and all 76 good lines from that call pass unchanged. Cutting tokens so Groq answers more often is still open (C-034).
- **Lesson:** a fallback model is a second product: test it like the first. And one bad reply in history becomes the next reply's example.

### C-040 · The Word file never came: slow is not an error (Dec 15) ✅ fixed in evals, live voice test pending
- **Symptom:** "make a Word file from this PDF" ran 180 s and stopped with nothing. Replay on a made-up PDF: 0/3.
- **Root cause:** Gemini 3.5-flash took 18–33 s per call (1.1–3.9 s on Dec 10) and one fallback call hung for 88 s. We switch models on an error, never on slowness, and only the whole job has a time limit. In one replay a finished, checked file was thrown away because the limit hit before `finish`. The stop line doesn't name the job, so it sounded like another one had failed.
- **Fix:** no answer in 8 s → the next model gets the same request too and the first answer wins (a hedged request), so it's never slower than waiting. Flash-Lite is now second in line, after passing 19/19 agent goals alone. The prompt has a tested PDF → Word recipe, and the stop line names the job. Word eval: 0/3 → 3/3, p50 36.9 s with Gemini still slow. Still open: handing over a finished file when the limit hits.
- **Lesson:** put a timeout on every remote call, not just on the whole job; "slow" needs a fallback as much as "failed" does.

### C-039 · Given a search tool, the model ignored it and invented the news (Dec 10) ✅ resolved in evals, live voice test pending
- **Symptom:** with the tool offered and a prompt rule "never from memory", Groq qwen skipped it on 5 of 10 real questions and made up headlines and a gold price. Once it did search, it read ₹44–78 lakh as "7–8 lakh", and called a 10-month-old Python version the latest.
- **Root cause:** a prompt is a request, not a guarantee. A small model with reasoning off answers fluently rather than calling a tool, and can't be trusted with digits or date arithmetic.
- **Fix:** code decides. Clear live questions offer one tool and name it in `tool_choice`; plain "required" gave garbled calls (1 in 8, vs 0 in 8 named), and the retry now covers both Groq error messages. Code writes rupees as lakh/crore, works out each page's age, sorts newest first, and asks "कौन से शहर का?" itself.
- **Lesson:** if it must happen, enforce it outside the model. And read the answers: 16/16 passed my checks while three were wrong.

### C-038 · The sandboxed script wrote to the real clipboard: the sandbox still let it talk to other apps (Dec 10) ✅ resolved
- **Symptom:** eval goal "draft an email… put it on the clipboard" failed the check (0 clipboard calls recorded), yet the agent said it was done. Its one script ended with `pbcopy` and printed "Copied to clipboard successfully", and the user's real clipboard had the email in it. Sandbox tests had all passed.
- **Root cause:** the Seatbelt profile was `(allow default)` minus network and writes. That still allows **Mach IPC and Apple Events**, which is how macOS processes ask *other* processes to act: `pbcopy` asks the pasteboard server, `open URL` asks LaunchServices (and Chrome then fetches the URL on the network the script can't reach), `osascript` asks Mail to send. Each one bypasses either the no-network rule or the spoken confirm. Measured inside the old sandbox: `pbcopy` worked, `open -a Calculator` worked, `NSPasteboard` read the clipboard.
- **Fix:** `(deny appleevent-send)` and `(deny mach-lookup)` with an allowlist of 9 system services (preferences, logging, user lookup, fonts, CoreServices). Measured after: pbcopy, open, osascript (real events) and pasteboard reads all fail; Python, Pillow, PDFKit with Preview's Quartz filter, sips, textutil, cupsfilter and zip still work. Two new tests. The prompt tells the agent that only its tools reach notes, the clipboard and the Trash.
- **Lesson:** "no network, no writes" is not a sandbox on macOS: a process's real reach is its IPC. Allowlist the services, don't denylist. And the eval found it, not the unit tests: check outcomes through the official effect channels, so a side door shows up as a failure.

### C-037 · The agent's first PDF task took 120 s, and its scripts imported modules that don't exist (Dec 10) ✅ resolved
- **Symptom:** "compress this PDF" worked (1.2 MB → 128 KB) but took 120 s for 6 steps, and its pages came out twice the size. The next run died on a 429 after 4 steps, two of which were `import fitz` and `import PDFKit` (neither exists here).
- **Root cause:** (1) `gemini-3.8-flash`, the newest model, was overloaded: 7–50 s per call, then 503 "high demand"; the tools took 0.6 s of the 120 s. (2) The free tier allows **5 requests/min per model**, and an agent task is 4–6 requests. (3) The model guessed library names from its training data (PyMuPDF, a "PDFKit" module) and didn't check what it changed.
- **Fix:** default model `gemini-3.5-flash` (1.1–3.9 s per call); on a 429/503 the call moves to the next model in `fallback_models`, and that model cools down for the delay Google returns. The prompt lists what is *not* installed plus the working pyobjc lines (open a PDF, Preview's "Reduce File Size" Quartz filter, rotate, text), and says to keep page size, count and aspect ratio. `finish(results=[…])` names the files to deliver, so experiments left in `out/` are dropped. The same PDF then took **13 s**, 1.2 MB → 190 KB, page sizes kept.
- **Lesson:** in an agent loop the model's latency is multiplied by the step count, and rate limits are per request, not per task. Measure model time and tool time separately first: here it was 99% model. And give a coding agent the facts about its environment; it won't discover them cheaply.

### C-035 · "Delete this screenshot" waited 5.5 s for vision (Day 8) 🟡 open
- **Symptom:** "मैंने ना एक screenshot select कर रखा है। इसको delete कर दें" got the "एक सेकंड, देखता हूँ" filler and a readback 5.5 s after speech end.
- **Root cause:** the router treats "screenshot" as a pixel word, so the turn went to vision (4.5 s: Groq vision 429 → Gemini). Here "screenshot" names a *file*, and the trash tool reads Finder's selection itself; no pixels are needed.
- **Fix (planned):** drop "screenshot" from the vision words, or skip vision when the turn is a file command.
- **Lesson:** a keyword router can't tell a noun about the screen from a noun about a file. Check every new tool's commands against the router's trigger words.

### C-034 · Tools doubled the 429s: Cerebras answered half the turns, in broken Hindi (Day 8) 🟡 open
- **Symptom:** 01:50 run: 8 × Groq 429 (ITPM) in 5 minutes; Cerebras served 12 of 26 LLM requests. 3 of its 6 spoken talk replies had broken vowel signs ("दखेंत ह", "हऐ"), and Cerebras turns were 300–1500 ms slower.
- **Root cause:** Groq's free tier allows ≈ 7k input tokens a minute. Since D-033 every request carries ≈ 550 tokens of tool schemas on top of the persona, 16 history messages and up to 2.5k characters of screen text, so 2 requests a minute fit and a normal chat makes 5–10. Requests cancelled when the user keeps talking (4 of 26) still count.
- **Fix (open):** a paid Groq tier, or a token diet (shorter persona, fewer history messages, a screen-text cap). Undecided.
- **Lesson:** every feature that adds to the prompt spends the same per-minute budget. Track input tokens per request next to latency.

### C-033 · "हाँ।" was not a yes (Day 8) ✅ fixed
- **Symptom:** found by a unit test, not live: `is_yes("हाँ।")` returned False.
- **Root cause:** the word regex took the whole Devanagari block (U+0900–U+097F), which includes the danda "।" (U+0964). Sarvam ends most sentences with "।", so "हाँ।" was one word that isn't "हाँ". It passed live only when the yes also had a phrase ("डाल दो"). A bare "हाँ।" to a readback would have been read as no: safe (fail-closed) but annoying.
- **Fix:** the regex skips U+0964–U+0965. Test: "हाँ।", "ठीक है।" are yes; "नहीं।" is no.
- **Lesson:** character classes built from Unicode block ranges pull in punctuation. Test the gate on the exact strings your STT produces, punctuation included.

### C-032 · "Done: (dry run) would trash_files", then "no permission" (Day 7) ✅ fixed, live re-test pending
- **Symptom:** the first full confirm loop worked (readback → "हाँ डाल दो" → confirmed → dry run), but the voice read "Done: (dry run) would trash_files" aloud in English. Asked "क्या किया?", it said it was in dry-run and "permission मिलेगा तब कर पाऊँगा". The user concluded deletion was broken.
- **Root cause:** the `<action>` note was written for a log, not for a voice. The model either copied it word for word or filled the gap with a made-up reason ("permission"). The real reason, test mode, was never something it could say in Hinglish.
- **Fix:** every note now ends with `Say exactly: "<the Hinglish line>"`. For a dry run that's "Test mode चालू है, इसलिए confirm हो गया पर असल में कुछ नहीं हुआ।"; for trash it names the file and says it can be put back.
- **Lesson:** in a voice agent, every message the app sends the model about an action is a script for the speaker. Write the sentence you want heard; don't make the model translate internals.

### C-031 · "VS Code is not installed" (it was) (Day 7) ✅ fixed, live re-test pending
- **Symptom:** "VS Code खोलो" → "no app called VS Code is installed". "Docker Desktop खोलो" failed the same way. Calendar and Obsidian opened fine.
- **Root cause:** `installed_apps()` listed only `/Applications`, `/System/Applications` and `~/Applications`. VS Code was still in `~/Downloads`, where it was unzipped, and `open -a` doesn't search there either. Docker's bundle is `Docker.app`; the user (and the menu bar) call it "Docker Desktop", and none of exact/alias/prefix/fuzzy matched.
- **Fix:** ask Spotlight for every app bundle (`mdfind kMDItemContentType == 'com.apple.application-bundle'`: 341 apps in 41 ms, cached) and launch by full bundle path. Add a leading-word match: if what was said starts with an app's name plus a space, take the longest such name.
- **Lesson:** don't model the user's machine on the default layout. Ask the OS index (Spotlight) the same question the user would ask Finder.

### C-030 · "जवाब नहीं बन पाया" before every action (Day 7) ✅ fixed, live re-test pending
- **Symptom:** every tool call was preceded by "हम्म, इसका जवाब नहीं बन पाया। कुछ और पूछो?", then the real reply came ≈ 4 s later. Later the model started saying that line by itself ("calendar बंद कर दो").
- **Root cause:** `EmptyReplyGuard` (C-011) speaks a fallback when a response ends with no text. A tool-call response has no text **by design**: the words come from the second LLM call after the result. And the assistant aggregator only sends that follow-up after the bot stops speaking, so the fallback's 3–4 s of audio delayed it. The fallback then sat in history, and the model imitated it.
- **Fix:** the guard watches for `FunctionCallsStartedFrame`. It's a system frame, so it can arrive *during* the 50 ms grace sleep; the guard checks again after the sleep and stays silent if a tool was called.
- **Lesson:** a safety net written for one protocol (text replies) misfires when the protocol grows (tool calls). And anything you say goes into the context: a wrong fallback is copied by the model on later turns.

### C-029 · "Delete this file" refused 3/3 though the file was selected (Day 7) ✅ fixed, live re-test pending
- **Symptom:** in Finder's Recents view, with one file selected, "इस file को delete कर दो" → `trash_files` refused three times ("only files the user pointed at"). After the first refusal the bot even said "बढ़िया, ये work कर गया।".
- **Root cause:** three layers. (1) In Recents, Finder's `AXURL` is a *file reference URL* (`file:///.file/id=<volume>.<inode>`), not a path, and we passed it through as is. (2) The model copied that opaque string badly (dropped `id=`, then a bare name, then a `file:` prefix), and the allowlist compares exact strings. (3) Finder's own selection, which named the right file, was never asked. The refusal result also didn't say "nothing was done", so the model filled the gap with a success.
- **Fix:** resolve reference URLs with `NSURL.filePathURL()`. In the executor, strip `file:` prefixes and accept a name that matches **exactly one** allowed file, then freeze the real path for the readback. Two files with the same name are refused, never guessed. Read Finder's selection by AppleScript, only when a file tool runs and only if Finder is in front (≈ 60 ms, off the voice path). Refusals now say "Nothing was done. Tell the user that plainly."
- **Round 2 (15:33):** two more refusals. Screenshot names contain macOS's narrow no-break space (U+202F, "3.24.14 PM") and the model typed a plain space; then it left off ".png". Fix: names are compared after NFKC folding and casefolding, with or without the extension (still exactly one match). And `trash_files` now takes **no paths** by default: the executor uses the Finder selection, else the pointed files. Also, the allowlist now resets every turn; before, an earlier turn's files stayed allowed.
- **Lesson:** never make an LLM copy an opaque ID. Give it a human handle (a file name) and resolve it back in code against a closed set. The safety check stays strict (only pointed or selected files), while the matching gets forgiving.

### C-028 · A selection made while talking wasn't "ये" until the next turn (Day 7) 🟡 open
- **Symptom:** the user selected a new function and asked "और जैसे ये function है ये"; the bot answered about the *previous* selection. Only after "नहीं नहीं, ये जो मैंने select किया हुआ है अब" did it pick up the new one.
- **Root cause (from the log):** the AX snapshot, selection included, is taken when you *start* speaking (14:54:09.2), so it's off the critical path. The user selected while saying "ये", after the snapshot. The turn saw the old selection (not fresh → only context), and the next turn saw the new one as fresh.
- **Fix (planned):** re-read only `AXSelectedText` of the focused element when the VAD hears you stop (≈ 2–5 ms, the same early start as C-027), and use that for the fresh-selection check.
- **Lesson:** "prefetch at speech start" assumes the world is frozen while the user talks. With deictic speech it isn't: people point, select and circle *while* saying "ये", so the read has to happen at the end of speech, not the start.

### C-027 · OCR pointing ran over its 150 ms cap and slowed 7/13 replies (Day 7) ✅ fixed, live re-test pending
- **Symptom:** in the 14:51 run, 6 of 8 routed gestures logged "pointing hit-test over 150 ms: skipped", and those turns showed ≈ 155 ms of "turn detection" in the latency breakdown. V2V p50 went from 856 to 968 ms; without that wait it's 845 ms.
- **Root cause:** D-032 added OCR to every pointed spot, and the read still started when the transcript landed, on the critical path. Isolated, OCR takes 33 ms for a dwell line and 49–61 ms for a circle, but a dwell has 3–4 spots (≈ 130 ms), and live, with the voice pipeline busy, one circle took 124 ms. Before OCR, hits took 3–14 ms.
- **Fix:** start the pointing read when the VAD hears you stop (`VADUserStoppedSpeakingFrame`), ≈ 300–600 ms before the STT final arrives; at turn end, reuse it if the gesture is the same (kind, box, points), otherwise read again. Test: a 120 ms read finishes under the 150 ms cap only when it starts early, and a gesture that changed after the pause is read again (fails on the old code).
- **Lesson:** adding a stage that's 50 ms in isolation can still cost 150 ms in the loop: it multiplies (one read per spot) and it's slower under load. Anything that depends only on what happened *before* the user stopped talking should start the moment they stop.

### C-026 · Circling a function got an answer about the one above it (Day 7) ✅ fixed, verified live 14:51
- **Symptom:** after C-025, circles delivered text, but the bot explained the function *above* the circled one; the user corrected it three times ("ये वाला कह रहा हूँ मैं, ये वाला").
- **Root cause (two):** (1) frame-overlap collection gathered about twice the circled area (≥ 17 lines for a ≈ 9-line box), and the 600-char cap kept the *top* of it: 7/7 targets were cut at exactly 600, losing the bottom, which is often the function actually circled. (2) AX frames aren't pixel truth everywhere. Drawn over a window capture, the Claude app's main UI matches exactly, but its embedded, scaled browser preview reports frames ≈ 1.5× larger and ≈ 250 pt lower than the drawn text, and one target came back in non-reading order.
- **Fix:** the circled crop is read with on-device OCR (Apple Vision, accurate: 53–77 ms warm, warmed at start); the AX line API stays for native text views; AX text by frame only when OCR finds nothing or the text is Devanagari; over-long targets are trimmed around their centre; `gestures.jsonl` logs each target's `source` and `lines` (D-032). Tests: rendered code reads back exact (bar whitespace); pixels beat misaligned frames; centre trim.
- **Lesson:** the accessibility tree is a model of the UI, not a picture of it. When the user's input is pixels (a circle drawn on screen), the ground truth is the pixels; trust geometry from the tree only after checking it against them.

### C-025 · Circling a function never told the bot which one (Day 7) ✅ fixed, live re-test pending
- **Symptom:** first live pointing test in the Claude app's file pane: 11 circles detected with sensible boxes, hit-test in 2–10 ms, but every target had 0 chars. The bot explained whichever function came first in the nearby text, and the user corrected it five times ("नहीं नहीं, इस function का मतलब").
- **Root cause:** `point_at` tries the native line API first (`AXRangeForPosition` → lines) and only falls back to collecting text by frame overlap if that fails. On Chromium/Electron the query doesn't fail: it returns index 0 for every point, the lines come back as `""`, and the code `continue`d as if it had found the line. The fallback, which finds 87–466 chars in ≤ 10 ms at the same points, never ran. Tests missed it because the live check called `_text_near` directly and the end-to-end test monkeypatched `point_at`.
- **Fix:** accept the line-API result only when it has text; otherwise fall through to frame overlap. A test runs the real `point_at` with a fake element that answers index 0 and empty lines (it fails on the old code with `''`). Re-probe of the Claude app: circles 8/8 with text (77–303 chars, 2–21 ms), dwells 7/8.
- **Lesson:** "no error" isn't "it worked". Chromium implements the native text API as a stub that returns a plausible zero. A fallback chain has to judge each step by its output, not its status, and the integration test must run the real chooser, not a mock of it.

### C-024 · A follow-up look about the scale made the bot forget the graph (Day 7) ✅ fixed, live re-test pending
- **Symptom:** with the C-023 fix, number follow-ups were right. Then two questions about the scale label ran vision again. Afterwards "Y axis / X axis / years?" got "2016 से 2020" (truth 2021), then "स्क्रीन पर सिर्फ Scale… दिख रहा है".
- **Root cause:** one kept description per window, and each new look overwrote it. The eye is prompted to describe only what's relevant to the question, so the scale look returned one line, which replaced the full description of the bars, axes and years.
- **Fix:** descriptions of the same window accumulate, oldest first, capped at 1,200 chars (oldest dropped). The eye's prompt now starts with one sentence on the whole window (title, axes, every value) before the question's detail (≤ 80 words). With earlier looks on hand, vision gets 3 s instead of 6 s. The test for that found a second bug: the 1 s filler wait ignored a shorter limit; now capped.
- **Lesson:** a cache of answers to *narrow questions* is not a model of the screen. When each look is question-shaped, memory has to accumulate, or every new question erases what the earlier ones learned.

### C-023 · The eye read the graph right, then the bot invented the numbers (Day 7) ✅ fixed, live re-test pending
- **Symptom:** a bar graph of 80, 56, 60, 30, 48, 40 %. Vision described all six correctly; the next turns answered "2020: 50%", "2021: 20%", "2017: 70%", and "conclude" got "it kept falling" (it rose twice). Corrected to 48, it said "हाँ, सही पकड़ा".
- **Root cause:** history keeps one screen at a time: older `<screen>` blocks, and the vision description inside them, are stripped. Follow-ups like "2020 में कितना?" have no look words, so they routed to `none` and got only the app name. The model had no numbers and no rule against making them up.
- **Fix:** the last description is re-attached (with its age, up to 180 s) while the same window (id + title) is focused or under the pointer; persona rule: screen values come only from the block, and a correction it can't check is not agreed to. Also: vision captures the window under the pointer (the graph beside the focused Claude window had been missed), and the filler-only empty assistant message is dropped (D-030).
- **Lesson:** grounding has to survive the turn. Perception was correct, and the system still lied, because the memory policy (save tokens, drop old screens) threw away the evidence the follow-up needed. Test follow-ups, not just the first question.

### C-022 · Vision never saw the Chrome graph: one slow read blanked the screen for every later turn (Day 7) ✅ fixed, live re-test pending
- **Symptom:** asking about a graph in Chrome got no vision at all. `context.jsonl`: 6 of 9 turns had no snapshot (`wait_ms` = the full 150 ms budget, then `None`), including all 3 vision turns.
- **Root cause:** Chrome was answering Accessibility very slowly (a probe script hung > 60 s at the same moment). Two design flaws turned that into a total outage: the screenshot was taken *inside* the AX snapshot, so slow AX blocked the pixels too; and the prefetcher reused an in-flight read, so one stuck read was what every later turn waited on.
- **Fix:** the screenshot runs in its own thread via the window list (no Accessibility); a read stuck for > 2 s is abandoned and a fresh one started; reads over 300 ms are logged with per-stage timing.
- **Lesson:** independent inputs need independent failure paths. A single "snapshot" bundling text and pixels meant the weakest source (a busy app's AX tree) decided whether vision worked. And "reuse the in-flight request" is only safe with a staleness limit.

### C-021 · "इसको क्या हुआ?" got an invented answer: the Claude app read as empty (Day 6) ✅ resolved (verified Dec 8: 1,489 chars)
- **Symptom:** with the Claude app in front, "इसको क्या हुआ?" got "3 December को कोई खास event नहीं दिखा…". `context.jsonl`: route vision, 0 chars. The `<screen>` block held only the app name.
- **Root cause (two):** (1) the text walk was breadth-first with a 400-node budget, and Electron/web text sits at depth ~15 under ~400 `AXGroup` wrappers (the Claude app's tree: 2,054 nodes, 32k chars), so the budget ran out on wrappers. The app wasn't in our hard-coded list of lazy Electron apps either. (2) An empty read looked like a normal screen block, so the model filled the gap.
- **Fix:** depth-first walk (last child first for chat apps and editors, so the newest messages come first and the sidebar last; top-down for browsers), stopping at 1,500 chars; `AXManualAccessibility` set on every app once; an explicit "nothing readable, don't guess" line when the router wanted the screen but got nothing. Claude app 0 → 1,516 chars in 10–19 ms.
- **Lesson:** tree shape decides the traversal. UI trees are deep and wide at the top, so BFS with a node budget measures wrappers, not content. And the model treats "no data" as permission to guess unless "no data" is said out loud.

### C-020 · The first Accessibility query in a process fails, even with permission (Day 6) ✅ resolved
- **Symptom:** the first probe read of Terminal returned only the app name (`ax_ok=False`); the next two read 1,455 chars. From the Claude app's shell, `AXIsProcessTrusted()` was True but `AXFocusedApplication` on the system-wide element failed every time in a fresh process.
- **Root cause:** the system-wide element returns `kAXErrorCannotComplete` (-25204) in ~0.5 ms on its first use in a process (and sometimes right after an app switch). It isn't a permission problem: an application element made from the front window's pid answers at once. Our code treated any failure as "no permission".
- **Fix:** when the system-wide query fails, build `AXUIElementCreateApplication(pid)` from the front window (the window list needs no permission) and read through it; only if that fails too is it "no permission". `Snapshot.via` logs which path served the read. One throwaway snapshot at startup spends the cold query before the first turn.
- **Lesson:** an error code is not a diagnosis. "Failed" and "not allowed" are different states; check the actual code (-25204 vs -25211 `APIDisabled`) and try a second route before telling the user to change a setting.

### C-019 · Bot goes silent: ScriptFilter overwrote Pipecat's `_prev` link (Day 5) ✅ resolved
- **Symptom:** Dec 6 03:58, right after the markdown filter shipped: hundreds of `ScriptFilter#0 exception: 'str' object has no attribute 'queue_frame'` per second, then `maximum recursion depth exceeded`; replies were generated but never spoken.
- **Root cause:** I stored the last streamed character in `self._prev`. `FrameProcessor` uses `_prev` as its link to the processor before it, so the first frame pushed upstream went to a string. The error frame it raised is also pushed upstream, which failed again: the recursion. The unit tests only pushed downstream, so they passed.
- **Fix:** renamed to `_last_char`. `tests/test_processor_attrs.py` now fails if any of our processors assigns to an attribute `FrameProcessor` itself uses (it fails on the old code).
- **Lesson:** subclassing a framework class shares its namespace. Private-looking names (`_prev`, `_next`) are the most likely to collide, and a test that only exercises one direction of a bidirectional pipe can't see it.

### C-018 · Replies collapse to "Arrow" during a quiz (Day 5) [fix built, live test pending]
- **Symptom:** after one interrupted answer, the bot said "ठीक है, अगला सवाल है।" and stopped. Then it said "Arrow functions … में कौन सा अंतर" and stopped mid-question, then "Arrow", "Arrow functions", "Arrow" while you asked "क्या कह रहे हो?" three times.
- **Root cause:** qwen on Groq ended replies early (`finish_reason=stop`; replay 4/5 at that turn, the same with raw reasoning output, so nothing was hidden). Each fragment went into history, and the model copies its own past shape (C-015), so every reply got shorter. The spiral started from a teaser sentence saved after an interruption (heard-only history: 2/4 cut-short replies vs 0/4 with the generated text).
- **Fix:** replies that don't end in । ? ! . stay out of history; the two user turns merge, so the model answers fresh (7de884d).
- **Lesson:** in a chat loop the model's output is also its next input. One bad reply is a glitch; the same reply saved in history becomes a few-shot example of how to behave. Guard what goes *into* history, not only what comes out of the model.

### C-017 · Loud backchannels still kill the reply (Day 5) ✅ resolved (Dec 6: a loud "हाँ" no longer stops the bot, tested by hand)
- **Symptom:** while the bot explained something, saying "हाँ" or "अच्छा" a little louder cut it off mid-sentence and it started answering "हाँ". Dec 6 02:32: 1 of 10 backchannels.
- **Root cause:** two paths start a turn while the bot talks. The transcript path was already filtered (D-020). The VAD path wasn't: VAD only knows "speech started", and starting the turn broadcasts an InterruptionFrame that cancels the LLM and TTS and drops the queued audio. Once that's done there's nothing left to resume.
- **Fix:** split "go silent" from "throw the reply away". VAD now only pauses the speaker (the scheduled audio and Pipecat's queue are kept). The transcript, a 0.8 s speech limit or a 1.0 s no-words timeout then decides between resume and interrupt (D-026).
- **Lesson:** barge-in is two decisions with different deadlines. *Silence* must be instant (≤ 200 ms), but *cancel* can wait for the words, as long as nothing irreversible happens in between. Make the first step reversible.

### C-016 · Cuts you off while you think aloud (Day 5) [fix built, live test pending]
- **Symptom:** Dec 6 02:32 mock interview: ~10 times in 30 turns you started talking again 0.03–0.9 s after the bot closed your turn ("war जो होता है।" … "वो, block scoped…"; "नहीं नहीं रुको मैं बता रहा हूँ"). The bot replied to half a thought, and once said "हाँ, वो सवाल पूछा था" about a question you never heard.
- **Root cause:** three things together. (1) Smart Turn called 7 of them COMPLETE after 200 ms of silence: answers to a quiz have thinking pauses at sentence boundaries. (2) Our own transcript override (C-006 era) ended 3 INCOMPLETE turns 0.25 s after a "।", but Sarvam ends almost every final with "।", so it isn't evidence. (3) When you resumed before the bot's first word, history still saved its unheard reply (C-015 "first" case), so your two halves never merged.
- **Fix:** unheard replies are dropped and your halves merge (`reply_history.py`); the override waits 0.8 s after "।" (0.25 s after "?"); when the bot just asked you something and your answer is 3+ words, the turn waits 0.6 s more (`answer_hold_secs`). Each wait is cancelled the moment you speak. `cutoff_meter.py` now counts resumes < 1.5 s after a turn ends, and whether the bot had started talking, into `logs/cutoffs.jsonl` and the latency report.
- **Lesson:** endpointing's failure mode you don't see in latency numbers is cutting people off: measure it as "resumed within 1.5 s" and spend latency only where pauses are likely (answers, trailing fillers), not on every turn.

### C-015 · Replies end mid-word ("Fort" for "Forty") after barge-in fragments pile up (Day 3) ✅ resolved (heard whole sentences)
- **Symptom:** Dec 4 23:20: asked for 40 in English, the bot said "Fort" and stopped. You heard it as the bot "eating" English words.
- **Root cause:** the LLM's whole output was "Fort": its stream ended 2 ms after the first token, and the TTS spoke exactly that. Replaying on Cerebras: logged history → 2/4 replies cut mid-word ("fort", "Che"); no history → 0/4. The history opens with a barge-in fragment ("बताओ,") and then one-word replies, and qwen-3.8-27b copies that shape: its turns end abruptly. Same family as C-011 (empty) and C-013 (Roman).
- **Update (23:47 Groq / 23:49 Cerebras):** same spiral live on both providers, starting right after the first barge-in ("मैं सिर्फ Bumblebee" → "मैं B" → "त"). `scripts/spiral_check.py` on that context: qwen with fragments as saved **5/5** collapsed, with the full LLM text **0/5**, with fragments dropped 3/5; Gemini 3.5 flash-lite **0/15** in all three.
- **Fix candidates:** save the full LLM text for interrupted replies, or move to a stronger live model if its V2V stays < 1 s.
- **Gemini live (Dec 5 01:55):** 0/9 collapsed with two fragments in history, but LLM p50 1,087 ms and max 5.4 s (V2V p50 1.70 s). Too slow for the live loop.
- **Fix (built Dec 5):** `pipeline/reply_history.py`. A `ReplyRecorder` after the LLM's filters keeps each reply's generated text. On an interrupted turn, `fix_context` replaces the heard fragment with whole sentences from what the LLM wrote: all of it if it ends on a sentence (the LLM had finished, the usual case), up to the last full sentence if it was cut mid-stream, nothing if there's no full sentence yet. `UserTurnMerger` before the LLM joins the back-to-back user turns that leaves. The case is decided from punctuation, not from `LLMFullResponseEndFrame`, because a cancelled LLM still pushes End. Config `save_generated_on_interrupt`. 11 unit tests.
- **Live check (Dec 5 02:10, qwen):** 6/6 interrupted replies saved whole, no length spiral over 16 turns. But reply 2 drifted Roman in its unheard tail, history saved it, and the next 7 replies were Roman. Replay at that turn (6 calls each): heard fragment 6/6 collapsed; full text 0/6 collapsed but 4/6 Roman; **whole sentences heard 0/6 and 0/6**. **Changed (Dec 5):** history now keeps the whole sentences you heard, cut from the exact LLM text; if none was heard, the first generated sentence; if the LLM hadn't finished one, nothing. 13 unit tests. **Live (Dec 5 02:25):** 15 turns, 4 barge-ins, 0 collapsed, 0 Roman.
- **Lesson:** "store only what was heard" is right for honesty, but the fragments become few-shot examples. What you put in the context is a prompt, whether you meant it to be or not.

### C-014 · Barge-in meter logged a fake empty barge-in before every real one (Day 3) ✅ resolved
- **Symptom:** first live barge-in run (Dec 4 20:20): `logs/bargein.jsonl` had 10 rows for 5 interruptions. Each real row (2–5 ms, with words) came right after a row with `measured_ms: null, words: false`, which the report would count as a false barge-in.
- **Root cause:** Pipecat's `VADProcessor` calls `broadcast_frame(VADUserStartedSpeakingFrame)`, which creates **two** frame instances, one upstream and one downstream. Both are a `first_push` to an observer. The second one closed the first as "a new turn started, no flush, no words".
- **Fix:** the meter only counts downstream frames. Regression test with an upstream copy. The 5 artifact rows were dropped from the log.
- **Lesson:** an observer sees every hop of every frame. Know how the framework fans frames out (broadcast = two frames) before you count events, and sanity-check a new meter's first output by hand.

### C-013 · Replies drift into Roman Hinglish and stay there (Day 3) [mitigated]
- **Symptom:** Dec 4 03:52 live run: all 4 replies were Roman ("Sahi hain bhai", "Main Bumblebee hoon…"), against D-008 (mixed script, 98% vs 95% Roman recovered through Cartesia → STT). `persona_check` scored 34/36 because it had no script rule.
- **Root cause:** in-context **pattern copying**. On Cerebras qwen-3.8-27b: a fresh opener ("क्या हाल है भाई?") goes Roman 1/6. With 4 Roman assistant replies in the history, the next reply is Roman **6/6**. The history outweighs the system prompt. A reminder appended to the user message gets 1/6; a trailing system message is rejected by qwen's chat template ("System message must be at the beginning").
- **Fix:** stop the *first* Roman reply. Persona v4: "even a two-word greeting: 'सब बढ़िया भाई…', never 'Sab badhiya bhai…'", plus "if earlier replies were Roman, switch back". Opener 6/6 mixed. Full `persona_check` (42 replies, Cerebras): v3 **31/42**, Roman on single messages 6/39 → v4 **34/42**, Roman 3/39. The Roman-history case stays 3/3 Roman for both. `persona_check` gained a `roman_hindi` rule and both cases. A history that is already Roman can't be fixed by prompting a 27B model: revisit with the Day 4–5 LLM comparison.
- **Lesson:** an LLM's own past turns are the strongest prompt it gets. One bad first reply sets the style for the whole conversation, so guard the first reply, and eval multi-turn, not just single messages.

### C-012 · Groq free tier: uncapped requests rejected, daily token cap hit by testing (Day 3) [mitigated]
- **Symptom:** while verifying C-011 at 03:28, every call through the real Groq service failed with `429 Request too large … output tokens per minute (OTPM): Limit 1000, Requested 2048`. Minutes later: `tokens per day (TPD): Limit 200000, Used 199555`.
- **Root cause:** Pipecat sends no `max_completion_tokens`, so Groq reserves the default 2,048 output tokens per request, which is more than the free tier's 1,000/min, and rejects it before generating. The live run at 03:04 wasn't affected, so the limit is enforced at least some of the time. Separately, each request is ~1,000 input tokens (the persona alone is ~600) and the free tier allows 200k tokens/day, which is ~200 turns. Tonight's replay tests used it up.
- **Fix:** `max_completion_tokens = 256` in `[llm.groq]` (routed by `openai_extra`, warm-up uses 1). A burst of 10 capped requests, 3 s apart, all returned 200. Daily cap: open. Options are Groq Dev tier (pay as you go), Cerebras as the test-time LLM, and running bulk evals against a cache.
- **Dec 5 follow-up (03:00 run):** the per-minute limits came back as 5–7 s "LLM" turns late in a long chat, because the OpenAI SDK waits and retries a 429 without saying so. Fix in D-024: history capped at 16 messages, no SDK retries, a 429 turn goes to Cerebras. Live Dec 6: p95 5,869 → 1,016 ms over 30 turns; 4 × 429, all **ITPM**, answered by Cerebras in 426–904 ms. Cerebras replies are lower quality (1 of 3 with broken vowel signs).
- **Lesson:** read the provider's rate-limit *dimensions* (RPM, ITPM, OTPM, TPD), not just "free tier". A default you never set (max tokens) can be what trips a limit. And budget eval traffic separately from live traffic.

### C-011 · Bot goes silent for several turns after a vulgar message (Day 3) ✅ resolved (guard), persona effect not yet measured
- **Symptom:** Dec 4 03:04 live run. After one vulgar line, 4 turns in a row got no reply. The Groq call succeeded (TTFB 100–190 ms) but no text came out, so nothing was spoken. The user's repeats ("Hello.", "चुप क्यों हो गया?") stacked up as consecutive user turns.
- **Root cause:** replaying the exact context against Groq gives `finish_reason=stop` after **1–3 tokens**, with raw and with hidden `reasoning_format` alike, so nothing was hidden. qwen3.8-27b "refuses" by ending its turn at once. Controlled test, 6 calls each: logged history + "गाली दे सकता है?" → **4/6 empty**. A neutral question on the same history → 0/6. Cleaned history (vulgar line removed, cut replies whole, user turns merged) → 0/6 ("नहीं, मैं गाली नहीं देता।"). Reasoning on → **6/6 empty**. No assistant message gets saved, so the context gets messier and the silence cascades.
- **Fix (D-016):** `EmptyReplyGuard` after `ThinkFilter` speaks a fallback line when a response has no speakable text, unless the user barged in. The line is saved to history, which breaks the cascade. Persona: "always say something", a swear-request line, "क्या?" means repeat, never say "garbled". `persona_check` now replays the live context (`scripts/fixtures/c011_context.json`).
- **Verified:** 4 unit tests through Pipecat's `run_test` (normal reply untouched, empty → fallback, whitespace → fallback, barge-in → silent). On the real path (GroqLLMService → ThinkFilter → guard, live context, persona v2): the first 4 calls were **genuine empty completions** (the bug, reproduced end to end) and the guard spoke the fallback 4/4. The next 16 were 429s from the daily cap and also got the fallback. 0/20 silent. Groq's daily cap (C-012) blocked the old-vs-new persona measurement; run `persona_check.py --prompt HEAD~N` vs current once quota is back.
- **Update (Dec 4 23:08):** reproduced on Cerebras too (2/6 empty, 4/6 one word on that run's context): a model trait, not a Groq one. The guard itself had a bug: on a barge-in, the LLM's `finally` pushes End *before* the InterruptionFrame arrives, so the fallback was spoken over the user. Fixed with a 50 ms grace that Pipecat's interruption cancel kills.
- **Lesson:** in voice, *no answer* is the worst answer, because the user can't tell a refusal from a crash. Guard the output contract ("every turn speaks") in code, don't trust the model to keep it. And replay the exact production context to reproduce LLM bugs: the same question was fine on a clean history.

### C-010 · Every LLM call failed: SDK rejected a Groq-only parameter (Day 3) ✅ resolved
- **Symptom:** first live run after the C-009 fix. The bot never replied: `AsyncCompletions.create() got an unexpected keyword argument 'reasoning_format'` on every turn, and unanswered user turns piled up in the context.
- **Root cause:** Pipecat's Groq service runs on the OpenAI Python SDK and merges `Settings.extra` straight into `chat.completions.create(**params)`. `reasoning_effort` is an SDK kwarg, but `reasoning_format` is Groq-only, so the SDK raised TypeError **before sending**. The warm-up used `extra_body` and worked, which hid the bug. Tests only *built* the pipeline and never made a call through Pipecat.
- **Fix:** `openai_extra()` keeps known SDK kwargs at top level and puts everything else in `extra_body`. Regression test: every top-level extra must be a parameter of `AsyncCompletions.create`. Verified with a real streamed call through the service (320 ms first token).
- **Lesson:** "builds" ≠ "works". When you pass provider-specific options through a generic SDK, use its escape hatch (`extra_body`), and test the exact call path, not a parallel one.

### C-009 · Reasoning text leaks into speech (`</think>`) (Day 3) ✅ resolved
- **Symptom:** the bot said a draft reply, then the TTS got the literal text `</think>`, then it said the real reply.
- **Root cause:** Groq qwen3.8 with `reasoning_effort: "none"` still sometimes emits its thinking inline in `content`, closed by `</think>`. Pipecat streams every token to TTS, so the thinking gets spoken.
- **Fix:** Groq `reasoning_format: "hidden"` (the provider strips reasoning), plus a small stream filter after the LLM that drops anything inside `<think>…</think>` as a backstop.
- **Lesson:** "reasoning off" is a request, not a guarantee. A voice pipeline needs an output filter between LLM and TTS, because anything that reaches TTS is said out loud.

### C-008 · With Cartesia, the bot's spoken replies are saved truncated in its own history (Day 3) [open]
- **Symptom:** after switching TTS to Cartesia, two of the bot's replies appear in the LLM history cut off at a comma (`Short में, List flexible,`), even though the bot wasn't interrupted and the user heard the whole sentence.
- **Likely cause:** Pipecat's assistant aggregator records only *spoken* text, using the TTS word timestamps so that barge-ins store only what the user actually heard. If Cartesia's last word-timestamp messages arrive after the TTS context closes, the tail of the reply never makes it into the context. Not seen with Sarvam TTS.
- **Next:** log the full LLM text per turn next to the recorded assistant message to confirm, then check Pipecat's Cartesia timestamp handling (or record full text when a turn ends without interruption).
- **Update (03:04 run):** not reproduced in two runs. 8/8 uninterrupted replies were saved whole, and interrupted ones were cut at what was heard (correct).
- **Lesson:** "store only what was spoken" is the right design for barge-in, but it depends on the TTS's word-timing stream being complete. Validate the bot's *memory*, not just its audio.

### C-007 · Network drop freezes the whole input chain (Day 2) [open]
- **Symptom:** mid-session, `VADController: no audio received while speaking`, then Deepgram keepalive failures, Cartesia `nodename nor servname provided` (DNS), and Ctrl+C took ~30 s.
- **Root cause:** the Wi-Fi/DNS dropped. The STT service sits *before* the VAD in the pipeline, and its websocket send blocked on the dead connection, so mic frames stopped reaching the VAD. One network dependency stalled local audio processing.
- **Next:** reconnect handling + send timeouts, and maybe fork mic audio to the VAD in parallel to the STT so local turn-taking survives network trouble. Say something like "net nahi chal raha" instead of going silent.
- **Lesson:** in a streaming pipeline, a blocked network stage back-pressures everything upstream of it. Put timeouts on sends, not just connects.

### C-006 · VPIO path: garbled STT (Persian/Telugu) and 2.7 s turn detection (Day 2) [investigating]
- **Symptom:** after switching to VPIO, echo was gone (no self-interruption), but Deepgram transcribed Hindi as `'حله و کحل نباید'` / `'మరి మనం పేరు మీ'`, and Smart Turn said `INCOMPLETE` on 3 of 4 turns, so turns ended only on its 3 s fallback (turn detection 2.6–2.8 s). PyAudio runs had correct Hindi and ~10–30 ms turn detection.
- **Ruled out by measurement:** sample-rate mismatch (tap delivers 48,052–48,065 frames/s vs 48 kHz declared, including after the self-test restart), the resampler (1 kHz tone, 3.000 s in → 3.000 s out, 1000 Hz, level unchanged), and channel choice (all 7 channels identical).
- **Hypothesis:** VPIO's own processing, mainly **AGC** pumping room noise up in pauses (noise → hallucinated text, and Smart Turn sees "still speaking"). Noise suppression artifacts come second.
- **Changes:** AGC off by default (`audio.vpio_agc`), and `BUMBLEBEE_DUMP_AUDIO=1` saves exactly what the pipeline hears to `logs/input_<transport>.wav` for an A/B listen. Pending: a live test.
- **Lesson:** "it builds and starts" isn't "it works". Verify the *signal* at each stage (rate, level, pitch), and keep a way to hear what the model hears.

### C-005 · VPIO engine fails to start: -10875 on the output node (Day 2) ✅ resolved
- **Symptom:** first live run of the VPIO transport. `AVAudioEngine failed to start: Code=-10875 … PerformCommand(*outputNode, kAUInitialize…)` (= `kAudioUnitErr_FailedInitialization`). No mic, no speaker.
- **Root cause:** **init order**. Earlier probes only used the input side, so they passed. A 6-variant repro showed every graph fails when voice processing is enabled *before* `mainMixerNode` is first accessed, and succeeds when the mixer (and so its link to the output node) exists first. Enabling VP reconfigures the output unit, and a mixer→output link created afterwards can't initialize against it.
- **Fix:** touch `engine.mainMixerNode()` before `setVoiceProcessingEnabled`. Added a start/stop **self-test** in the transport: if VPIO can't start, Bumblebee logs it and falls back to PyAudio with the echo guard forced on, instead of running deaf.
- **Lesson:** when probing a framework, probe the *whole* graph you'll ship, not just the part you're unsure about. Build an automatic fallback for anything that depends on the user's audio hardware.

### C-004 · AVAudioEngine delivers mic audio in 100 ms blocks (Day 1) [open, accepted for now]
- **Symptom:** VPIO capture through `installTap` gave 4,800-frame buffers (100 ms at 48 kHz) whether we asked for 10 ms or 20 ms (measured, 15 callbacks in 1.5 s).
- **Impact:** captured audio arrives up to 100 ms late (~50 ms on average), which adds to endpointing and barge-in latency.
- **Tried:** `AVAudioSinkNode` gives 512-frame (10.7 ms) callbacks, but pyobjc's `AudioBufferList` bridging has no buffer access and **segfaulted** (exit 139) on indexing.
- **Next:** the raw `kAudioUnitSubType_VoiceProcessingIO` AudioUnit via ctypes (10–20 ms render callbacks), or native capture in the Swift app.
- **Lesson:** high-level audio APIs trade latency for convenience. Measure the buffer size you actually get, not the one you asked for.

### C-003 · Bot interrupts itself, then answers its own echo (Day 1) [AEC shipped, needs live test]
- **Symptom:** the first live run. Bumblebee says "अरे यार," and stops, then says "अरे यार," again, in a loop.
- **Root cause:** echo. The bot's audio leaked from the earphones into the headset's inline mic. ~0.8 s after `Bot started speaking`, Silero VAD fired `User started speaking` → an interruption broadcast → the bot stopped. Deepgram then transcribed the leaked audio as `'अरे यार'` (the bot's own first words), which became a "user" turn, and the LLM answered it again. Headphones reduce echo but don't remove it, and v1 has no AEC (D-003).
- **Fix:** an echo-guard turn-start strategy (`src/bumblebee/pipeline/echo_guard.py`). With the bot silent, VAD starts turns as before. With the bot speaking (+1 s tail), only a transcript with ≥ 2 words and < 60% overlap with the bot's current reply can interrupt. Echo transcripts get dropped from aggregation. Unit-tested on the real Day 1 strings.
- **Trade-off:** barge-in now waits for an interim transcript (~0.3–0.6 s) instead of VAD (~0.2 s). Proper fix = acoustic echo cancellation, so barge-in can use VAD again (P2 tuning / post-ship AEC).
- **Round 2:** the guard held for reply 1, then 6 of 8 "barge-ins" in the next replies were echo. Cause: **script mismatch**. Gemini drifted to Roman Hinglish ("bilkul sahi") while Deepgram transcribes the echo in Devanagari ("बिल्कुल सही"). Spelling variants (हाँ/हां) also counted as new words. Fix: compare **phonetic consonant skeletons** (बिल्कुल → blkl ← bilkul), plus a new rule (≥ 2 new words that outnumber the echo words, or ≥ 3 new words). All 7 real echo strings are now ignored. Limit: the user's "रुको" and the bot's "रुके" share the skeleton `rk`, so text alone can't separate them.
- **Real fix (D-012):** signal-level AEC through Apple Voice Processing I/O: one AVAudioEngine owns mic + speaker, so macOS has the reference signal and subtracts the echo. `audio.transport = "vpio"`. The echo guard became an optional backstop (`echo_guard.enabled`), so barge-in goes back to fast VAD. `scripts/echo_check.py` measures the echo, A/B.
- **Lesson:** in full-duplex voice, the mic hears the speaker. The options are AEC (signal level), half-duplex muting (kills barge-in), or semantic echo rejection (text level, what we did). Assistant context only contains what was actually *spoken*, which is why "अरे यार," shows up truncated in the LLM history.

### C-002 · Gemini free tier: one model hangs, the rest blow the TTFT budget (Day 1) [open]
- **Symptom:** the provider smoke test hung. `gemini-3.6-flash` (Pipecat's default) returned no response headers within 15 s, over both the SDK and raw HTTP.
- **Root cause:** a provider/model-side issue (the free tier is likely capacity-limited for that model), not our code. Warm TTFT for the models that did respond: 3.5-flash-lite 772 ms, 3.1-flash-lite 1461 ms, 3.8-flash 3426 ms. The budget is 300 ms.
- **Fix (so far):** switched to `gemini-3.5-flash-lite` to unblock testing. Next is the Groq/Cerebras shootout (Day 2).
- **Lesson:** always put a timeout on every network call, and isolate the layer (SDK vs raw HTTP vs model) before blaming your code. The LLM is the biggest latency lever, and "free" has a latency cost.

### C-001 · Round-trip latency lab reported negative latency (Day 1) ✅ resolved
- **Symptom:** the headset round-trip runs gave `[42.9, 662.2, 631.4, -49.1, 17.1] ms`. One was negative (sound recorded before it was played) and others were 600+ ms.
- **Root cause:** three things together. (1) A weak signal: a 10 ms chirp, with very little sound leaking from a closed earcup into the mic. (2) A lenient validity check: peak > 20× the *median* correlation, which any click or breath passes. (3) No physical bounds on the search, so impossible lags were accepted.
- **Fix:** a 30 ms chirp at 0.8 amplitude, 6 chirps per duplex stream, a search window of 0–240 ms *after* each chirp, and a peak that must beat 5× the window's 90th percentile. Simulated test (37 ms, −30 dB echo + fake click) → 37.0 ms on 6/6.
- **Round 2:** still noisy (spreads of 100–230 ms in one stream). The saved WAV showed the true echo at a constant 18.1 ms (low) / 72.2 ms (high) on every chirp. But earcup handling noise (−25 to −12 dBFS, clipping) produced bigger *raw* correlation peaks, because raw correlation rewards loudness.
- **Final fix:** **normalized cross-correlation**: divide by the local 30 ms energy so only the chirp's *shape* scores (threshold 0.5). Re-scoring the same WAVs gave 72.2 ms 6/6 and 18.1 ms 6/6.
- **Lesson:** sanity-bound every measurement, because a negative latency is a bug in the ruler, not a fact about the system. Save raw data so you can debug the ruler. Match shape, not loudness: the same idea shows up again in VAD (energy vs. a voice model) and in barge-in false triggers.
