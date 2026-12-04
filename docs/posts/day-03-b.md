# Day 3 · evening post (#2)

Midday post (#1) was skipped today, so this one carries the day's headline: barge-in.

## Main
Building Bumblebee — Day 3

You can now talk over my Hinglish voice bot and it shuts up. Once it detects your voice, the speaker goes silent in 5 ms.

Stopping turned out to be the easy part. Knowing you're really talking and not just coughing is where the time goes.

## Alternative
Building Bumblebee — Day 3

Interrupting the bot works now. Say "रुको" mid-sentence and it stops: 5 ms from voice detected to silence.

Also learned an LLM copies its own past replies more than it follows the system prompt. One bad first reply sets the style for the whole chat.

## Attach
A screen recording (10–15 s) of the terminal while you interrupt the bot: the reply streaming, you saying "रुको", and the `✋ barge-in: 5.0 ms VAD→silence` log line. If no recording, a screenshot of `scripts/bargein_report.py` output (5/5, p50 5 ms).

## Numbers check
5 ms = p50 of 5 live barge-ins, VAD start → VPIO player flush (`logs/bargein.jsonl`, Dec 4 20:20 run). Measured, not estimated. From the user's first sound it's ≈ 255 ms (VAD needs 200 ms of speech); don't claim 5 ms as "from when you start talking".
