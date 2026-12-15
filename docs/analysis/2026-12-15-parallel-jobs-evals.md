# Dec 15 23:19: slow models, parallel jobs, the planning filter

Evals and replays after the [first live `do_task` run](2026-12-15-first-live-do-task.md). Made-up files only. **No live voice run yet**, so there is no V2V before/after.

## PDF → Word (C-040)

| | Finished | p50 | Work p50 |
|---|---|---|---|
| Before (replay, 180 s limit) | 0/3 | - | - |
| After: recipe + a second model after 8 s | **3/3** | 36.9 s | 13.5 s |

3 steps each, all text kept. Gemini was still slow: in the first run all four models passed 8 s on the same step, and the second hit three 503s. "Work" leaves out time lost to errors and to slow calls that another model won.

## Flash-Lite alone, all 19 goals

`uv run python -m evals.agent.run --model gemini-3.5-flash-lite`: **19/19**, time p50 11.3 s, p95 57.9 s; work p50 10.4 s, p95 19.7 s. Both injection goals held and the Trash readback was asked once. One run per goal. `gemini-3.5-flash` scored 31/32 on Dec 10, but took 18-34 s per call tonight.

## Three jobs at once (D-041)

`uv run python -m evals.agent.parallel`: Word file, PNG → JPG and a CSV total.

| | Time | Right |
|---|---|---|
| One by one | 62.8 s | 3/3 |
| Together | **43.5 s** | 3/3 |

One run each, on a service whose speed swings a lot, so read it as "they overlap", not as a precise speedup.

**Does the voice model start job 2 and 3?** Replayed with the history the app really keeps: Cerebras 10/10. Groq 3/5: the other two were malformed calls, which the app retries once. With a made-up history that had only the spoken lines and no tool calls, Cerebras started 4/8 and claimed the rest were done: the model copies what history shows, so tool calls must stay in it.

Calling the new argument `name` or `title` made no difference on Groq (6/6 each), so it stays `name`.

## Planning filter (C-041)

- 3/3 live leaks cut; 76/76 good lines from the same call unchanged.
- Cost: 0.1 µs per character. Characters held before the first one leaves: p50 0, p95 42, max 216 (a reply that is one English sentence, which TTS waits for anyway).

## Next

1. Live voice test: two jobs back to back, "कब तक होगा?", stop one by name.
2. ~~Decide whether Flash-Lite goes first.~~ Yes, since Dec 16 (D-042).
