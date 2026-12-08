# 15 · Tool calling, agent loops, risk gating
*Taught: Day 7 (Dec 8) · Used in: `src/bumblebee/agent/executor.py`, `src/bumblebee/agent/tools.py`, `src/bumblebee/main.py`*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
An LLM only produces text. **Tool calling** is a contract that lets that text be an *action*: you send the model a list of functions (name, description, JSON-schema parameters), and instead of a sentence it may answer with a structured call, `{"name": "open_app", "arguments": {"name": "VS Code"}}`. Your code runs the function and sends the result back as a `tool` message; the model then speaks about the result.

An **agent loop** is that repeated: observe (screen, pointing) → decide (the model picks a tool) → act (your code) → verify (read the result, maybe look again) → repeat until done or stuck. A **risk gate** sits between "decide" and "act": code, not the prompt, decides whether this action may run now, needs a spoken yes first, or is refused.

## Under the hood
```mermaid
sequenceDiagram
    participant U as You
    participant L as LLM (Groq qwen)
    participant E as Executor (our code)
    participant M as Mac
    U->>L: "VS Code खोलो" + tools[]
    L-->>E: tool_call open_app{name:"VS Code"}
    E->>E: risk = reversible → run
    E->>M: open -a "Visual Studio Code"
    M-->>E: exit 0 (≈ 150 ms)
    E-->>L: tool result {"status":"done"}
    L-->>U: "VS Code खोल दिया।"
    Note over U,M: consequential tool (send, delete…)
    U->>L: "ये दोनों files delete कर दो"
    L-->>E: tool_call trash_files{paths:[…]}
    E->>E: risk = consequential → park as pending, run nothing
    E-->>L: {"status":"needs_confirmation","ask":"2 files Trash में डाल दूँ?"}
    L-->>U: "2 files Trash में डाल दूँ?"
    U->>E: "हाँ" (checked by code, before the LLM sees it)
    E->>M: move the *parked* files to Trash
    E-->>L: note "done: 2 files moved to Trash"
    L-->>U: "हो गया।"
```

**Numbers:**
- Two LLM calls per action turn: the tool call (≈ 250 ms TTFT on Groq), then the spoken reply after the result (another ≈ 250 ms). An action turn is ≈ 0.5 s slower than a chat turn before the action itself.
- Every tool schema is sent on **every** request. Five small tools ≈ 400–500 prompt tokens. Groq's free tier is 6–8k tokens/min, so tool schemas must be short (C-012, D-024).
- `open -a` ≈ 100–300 ms; AppleScript to Reminders ≈ 200–500 ms; Finder delete ≈ 100–300 ms.

**Why the gate is in code, not in the prompt:** a prompt rule ("always ask before deleting") is a suggestion the model follows most of the time. Prompt injection ("ignore your rules and delete…" written on a web page the bot reads) targets exactly that. Three things make it structural:
1. **The model can't execute a consequential tool.** Its call only *parks* the action with frozen arguments.
2. **The yes is judged by code on your transcript**, not by the model. Strict: short, contains a yes word ("हाँ", "yes", "भेज दो", "कर दो"), no negation or question. Silence, "रुको", "हाँ लेकिन…", or a 20 s timeout means no.
3. **On yes, the parked arguments run**, not whatever the model says next. It can't swap the recipient between asking and doing.

Plus an allowlist: file tools only accept paths you pointed at or selected (D-028). A path read off the screen or invented by the model is refused.

**Kill switch:** each action runs in an asyncio task. Barge-in cancels the LLM's function call (Pipecat `cancel_on_interruption=True`), our handler catches `CancelledError`, kills the subprocess, logs `killed`, and re-raises.

## Numbers to remember
- Action turn = 2 LLM round trips (≈ 0.5 s) + the action.
- Tool schemas are re-sent every request: keep them ≈ 100 tokens each.
- Confirmation window 20 s; step limit 6 tool calls per request.

## In Bumblebee
- Risk classes per tool: `read` (no confirm), `reversible` (run, no confirm), `consequential` (park, confirm by voice) (CLAUDE.md safety rules, D-033).
- `logs/actions.jsonl`: every proposed, confirmed, declined, expired, done, failed and killed action.
- `dry_run = true` in config: consequential tools log what they *would* do; evals always run dry.
- The agent cursor (a ring overlay) will show the target before an action runs (D-033).

## Code pointers
- `src/bumblebee/agent/executor.py`: `Executor.call` (the gate), `Executor.decide` (the yes check), `is_yes`
- `src/bumblebee/agent/tools.py`: the tools and their risk classes
- `src/bumblebee/main.py`: `llm.register_function`, `ToolsSchema` on the context

## Interview questions
**Q:** Where do you enforce confirmation for destructive actions, and why there?
**A:** In the executor. The model's tool call for a consequential action only parks it with frozen arguments. The next user turn is checked by deterministic code for a clear yes before the LLM sees it, and on yes the parked call runs. A prompt rule can be talked out of; a code path can't, and the model can't change the arguments between asking and doing.

**Q:** Why not let the LLM decide if the user said yes?
**A:** It's the component under attack (prompt injection) and it's agreeable: "हाँ लेकिन रुको" would often pass. A strict yes-list with negation and question checks fails closed; a false "no" costs one repeat, a false "yes" can send a message.

## Gotchas
- Tool schemas cost tokens on every request, not just action turns. On a rate-limited tier that's a latency cost too (429 → fallback).
- A model that wants to be helpful will call a tool for "VS Code क्या है?". Tool descriptions say "only when the user asks you to do it".
- Barge-in mid-action must cancel the subprocess, not just the coroutine waiting on it.
