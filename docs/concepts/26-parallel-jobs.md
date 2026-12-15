# 26 · Parallel jobs: many tasks, one voice
*Taught: Dec 15 · Used in: `src/bumblebee/agent/worker.py` · D-041*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
Until Dec 15 `do_task` ran one job and refused the rest ("one task is already running"). But a job is almost all **waiting**: the Word job ran 180 s, of which our scripts used ≈ 0.5 s. The rest was waiting for Gemini. While job 1 waits, jobs 2 and 3 can move. That is **concurrency for I/O-bound work**: we don't need more CPU, only to stop standing in line for nothing.

## Under the hood
```mermaid
flowchart LR
    you([you]) --> brain["Voice brain<br/>always free to talk"]
    brain -->|do_task| line["Waiting line<br/>semaphore, 3 places"]
    line --> a["Job 1: Word file<br/>own folder, sandbox, timer"]
    line --> b["Job 2: LinkedIn post<br/>own folder, sandbox, timer"]
    line --> c["Job 3: photos<br/>own folder, sandbox, timer"]
    a & b & c <--> gem["Gemini<br/>writes the scripts"]
    a & b & c --> mouth["One mouth: a lock<br/>one question at a time"]
    mouth --> you
```
- **Each job is an `asyncio.Task`.** One thread, one event loop: when a job hits `await`, Python runs another. The scripts are separate processes, so they can use other CPU cores.
- **`asyncio.Semaphore(3)`** = three places. The fourth job waits in line, and its time limit starts only when it gets a place.
- **Isolate what you can, lock what you can't.** Folder, sandbox, history with Gemini, time limit and name are per job. Shared, so guarded:

| Shared thing | What could go wrong | Guard |
|---|---|---|
| your attention | two "delete कर दूँ?" open, your "हाँ" reaches the wrong one | `_mouth` lock: one question at a time, results wait too |
| the results folder | two jobs both pick "report 2.pdf" | `_delivering` lock |
| Gemini's limits | 5 requests/min per model | cooldowns shared by all jobs, and the cap of 3 |

- **Voice control is in code, not in the model:** "कब तक होगा?" reads the real job list; "LinkedIn वाला रोक दो" stops the job with that name; "रुको" stops all. A stopped job's open question is closed, so a late "हाँ" runs nothing.

### Slow needs a fallback too (hedged requests, C-040)
We switched model on an *error*, but the Word job died of *slowness*. Now, if a model hasn't answered in 8 s, the same request also goes to the next model and the **first answer wins**. The slow one isn't cancelled until then, so this is never slower than waiting. Cost: one extra request. Google calls this a *hedged request*.

## Numbers to remember
- 180 s job, ≈ 0.5 s of scripts: > 99 % waiting
- three real jobs: 62.8 s one by one, 43.5 s together (Dec 15, one run each)
- 3 at once; 5 Gemini requests/min per model; a job takes 2–6 requests

## Key code
```python
async def _in_turn(self, job):
    async with self._slots:              # one of the 3 places, or wait
        job.t0 = time.monotonic()        # the clock starts now, not in the line
        await self.run(job.goal, job.files, job.label)

async def _say(self, line):
    async with self._mouth:              # held while any question is open
        await self._quiet()              # …the voice side's questions too
        await self._speak(line)
```

## Interview questions
**Q:** Why asyncio and not threads or processes?
**A:** The jobs are I/O-bound, so they wait at the same time on one thread. Cancelling a task is clean too, which the kill switch needs. The CPU-heavy part, the scripts, already runs in separate processes.

**Q:** Why cap it at 3?
**A:** The bottleneck is the API's rate limit, not the Mac. More jobs would only queue up inside 429s, where I can't tell the user what's happening.

## Gotchas
- Every lock must be released when a job is cancelled: `async with` and `finally` do that. A "रुको" during a question must also clear the question.
- `asyncio.timeout` around the job must start after the semaphore, or a job can time out while still in line.
