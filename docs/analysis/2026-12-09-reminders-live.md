# Dec 9 02:55: reminders, first live run (task 3, D-036)

First live run of `add_reminder`. Stack unchanged: Sarvam saaras:v4 · Groq qwen3.8-27b (Cerebras on 429) · Cartesia sonic-3.6 · VPIO. The user checked both reminders in Reminders.app: right title, right time.

## Actions (`actions.jsonl`)

| Said (slots the model filled) | Resolved | Run time |
|---|---|---|
| title "पानी पीना", `in_minutes: 3` | Wed Dec 9 02:58 | **5033 ms**: the first call waits on macOS's Automation prompt ("Terminal wants to control Reminders") until Allow is clicked |
| title "job पे apply करन", `in_minutes: 5` | Wed Dec 9 03:01 | **232 ms** |

2/2 set correctly, as checked by the user. Both used the `in_minutes` slot; the `day` + `time` path (and the after-midnight "कल" rule) is covered by unit tests but not tried live yet.

## Latency

Only 3 talk turns made it into `turns.jsonl` for this run (1054, 936, 1026 ms; LLM 539–589 ms). **The two reminder turns are missing**, so their V2V wasn't measured. Tool turns were logged fine in the 01:50 run. The terminal output is gone, so the cause is unknown; check it on the next run.

## Small issues
- The second title lost its last vowel sign ("करन" for "करना"): either STT or the model. The reminder still reads fine, but the title is spoken back and saved as given.

## Next
- Live check of `day` + `time` ("कल शाम 5 बजे"), and look at whether tool turns reach `turns.jsonl`.
