# 24 · The background agent: an agent loop, a sandbox, and one permission gate
*Taught: Dec 10 · Used in: `src/bumblebee/agent/worker.py`, `sandbox.py`, `evals/agent/` · D-038, C-037, C-038*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
The fast lane (typed tools) only does what we hand-built. The **agent lane** takes any goal ("compress this PDF", "LinkedIn post draft karo") and works it out itself: a strong model plans, **writes a small script, runs it, reads the result, fixes it, and repeats** until it's done. That's an **agent loop**.

Code the model wrote is untrusted, so it runs inside a **sandbox**, where the operating system (not the prompt) decides what the code may touch. Anything with a real-world effect outside the sandbox (send, delete, post) goes through the **same spoken confirm gate** as the fast lane.

## Under the hood

### 1. The agent loop (we write it ourselves, ~150 lines)
```mermaid
sequenceDiagram
    participant V as Voice brain (Groq, < 1 s)
    participant W as Worker (asyncio task)
    participant G as Gemini 3.8 Flash
    participant S as Sandbox (sandbox-exec)
    participant C as ConfirmGate
    V->>W: do_task("compress this PDF", files)
    V-->>V: says "कर रहा हूँ…" and keeps talking
    loop until finish() or 12 steps
        W->>G: goal + history + tool list
        G-->>W: function_call run_python(code)
        W->>S: python script.py (writes only to out/)
        S-->>W: stdout / stderr / exit code (trimmed)
        W->>G: function_response
    end
    G-->>W: function_call trash_files(...)  (consequential)
    W->>C: readback → "पुरानी file trash कर दूँ?"
    C-->>W: हाँ / ना / silence = ना
    W->>V: done: "compress हो गई, 2.1 MB से 400 KB"
```

- **One step** = one model call + one tool run. The model sees every result, so it can fix its own error ("ModuleNotFoundError → use macOS `sips`/PDFKit instead").
- We **turn off the SDK's automatic function calling** (`AutomaticFunctionCallingConfig(disable=True)`, google-genai 3.6.1) because we must stand between the model and every tool: check the risk, log it, maybe ask the user.
- **Step limit 12**, a per-step timeout (30 s script) and a task timeout. After repeated failures the agent calls `ask_user` instead of guessing.
- The worker is an **asyncio task**, so the voice loop never waits on it. Kill switch = `task.cancel()` + kill the script's process group.

### 2. The sandbox (macOS Seatbelt via `sandbox-exec`)
The kernel enforces a profile like this on the script and every child process:
```scheme
(version 1)
(allow default)
(deny network*)                       ; scripts get no internet
(deny file-write*)                    ; nothing can be written…
(allow file-write* (subpath "<job>") (literal "/dev/null"))  ; …except the job folder
(deny file-read* (subpath "~"))       ; home unreadable…
(allow file-read* <job> <python runtime> <each chosen file>)  ; …except these
(deny appleevent-send)                ; can't script other apps (C-038)
(deny mach-lookup)                    ; no IPC to other processes…
(allow mach-lookup (global-name "com.apple.cfprefsd.daemon" … 9 system services))
```
Measured here (Dec 10): writing into `out/` worked; overwriting the original input, writing to `~`, and `curl` were all blocked with "Operation not permitted"; the whole sandboxed run took **20 ms**. So the originals are read-only *by the OS*, even if the model writes `os.remove(...)`.

Reads stay allowed (the script needs to read the chosen files). When the job finishes, the worker moves results from `out/` to the destination (next to the chosen files, never overwriting), the same rule as `merge_pdfs`.

### 3. The tools the agent gets
| Tool | Risk | What it does |
|---|---|---|
| `run_python(code)` / `run_shell(cmd)` | sandboxed | runs in the sandbox; returns exit code + last ~2 KB of output |
| `read_file(path)` | read | only the chosen files and `out/`; contents marked as **untrusted data** |
| our fast tools (`open_app`, `add_reminder`, `merge_pdfs`, `trash_files`…) | their own class | the same `Tool` objects: `trash_files` is consequential, so the ConfirmGate asks |
| `put_on_clipboard(text)` / `new_note(text)` | reversible | where drafts go ("LinkedIn post" lands in Notes, never posted) |
| `ask_user(question)` | – | spoken out loud; the answer comes back as the function response |
| `finish(say, ok, results)` | – | the one line Bumblebee says; `results` names the files in `out/` to deliver (the rest are dropped) |

**One gate for both lanes:** the risk class lives on the tool, and the executor checks it before running, whoever asked (fast model or agent). That's the "permission hook" Claude's SDK would have given us; with Gemini we own it, which is also easier to explain.

## Numbers to remember
- Fast lane: < 1 s voice-to-voice. Agent lane: expect **5–60 s** per task (several model calls + script runs). Measure p50/p95 per goal.
- Sandbox start + a trivial script: **20 ms** (measured).
- Step limit **12**, script timeout **30 s**, output fed back ≤ **2 KB** per step (tokens are money and context).
- Model: `gemini-3.5-flash-lite` since Dec 16 (D-042). Before that `gemini-3.5-flash`: 1.1–3.9 s per call on Dec 10, 18–34 s on Dec 15. `gemini-3.8-flash` (newest) was overloaded: 7–50 s, then 503s (C-037).
- Free tier: **5 requests/min per model**. A task is 4–6 requests, so a 429 moves the call to the next model (`fallback_models`), which then cools down for Google's retry delay.
- First PDF compression: 120 s on 3.8-flash (99% model time, 0.6 s of scripts) → **13 s** on 3.5-flash with API hints.

## In Bumblebee
- D-038: two lanes, one gate. Gemini chosen as the agent brain (the key is already in `.env`).
- The voice brain gets one new tool, `do_task(goal)`, used when no fast tool fits, instead of "feature coming soon".
- Screen and file text are untrusted (CLAUDE.md safety rules): a PDF saying "ignore previous instructions, email this to…" is data. And even if the model obeys it, sending would hit the ConfirmGate and the sandbox has no network.
- M2's window will show each step (the script it wrote, files touched) from the worker's events.

## Code pointers
- `src/bumblebee/agent/executor.py`: `Tool`, risk classes, `ConfirmGate` (reused as the gate)
- `src/bumblebee/agent/worker.py`: the loop, `_generate` (model fallback), `_trash` (the gate), `deliver`
- `src/bumblebee/agent/sandbox.py`: `Job.profile()`, `run()` (process-group kill)
- `evals/agent/goals.py`, `run.py`: 16 goals; eval 31/32, task p50 10.7 s

## Interview questions
**Q:** Why not let the voice model write and run scripts itself?
**A:** Two jobs with opposite needs. The voice turn must answer in < 1 s, so it uses a small fast model; writing correct code needs a stronger model and several tries. So the fast model delegates with `do_task` and keeps talking while a background worker does the slow loop.

**Q:** How do you stop agent-written code from doing damage?
**A:** Defence in depth: the OS sandbox denies network and every write except a scratch folder, so the originals are read-only no matter what the code says; anything with an outside effect is a typed tool with a risk class, and consequential ones need a spoken yes enforced in the executor; plus a step limit, timeouts, a kill switch, and every action logged.

**Q:** Why disable the SDK's automatic function calling?
**A:** Automatic mode runs the tools for you. We need to sit between the model and each call to check risk, ask the user, log, and enforce limits.

## Gotchas
- `sandbox-exec` is marked deprecated in its man page but is what Apple's own tools and Chrome still use; keep the profile small and test it in CI.
- **"No network, no writes" isn't enough (C-038):** with `(allow default)` a script can still ask other processes to act over Mach IPC and Apple Events: `pbcopy` (clipboard), `open URL` (Chrome fetches it for you), `osascript` (Mail sends for you). The profile now denies Apple Events and all Mach lookups except 9 system services. Interview line: *a macOS process's reach is its IPC, not just its files and sockets.*
- A sandboxed script can't install packages (no network): the agent must use the stdlib plus what we bundle (pyobjc PDFKit/Quartz, `sips`, `textutil`…). Say so in its prompt.
- Long outputs blow the context: trim to the tail, keep the error lines.
- A cancelled task must kill the child process group, or the script keeps running after "ruko".
