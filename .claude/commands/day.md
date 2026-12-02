---
description: Start a Bumblebee build day: recap, today's concepts, 2–4 tasks
argument-hint: "[optional focus, e.g. 'barge-in' or a day number]"
---

Start a new Bumblebee build session. Follow CLAUDE.md, especially **learning mode**.

## 1. Gather state (read-only)
- `docs/plan.md`: the current phase and its unchecked items.
- The newest file in `docs/devlog/` (highest `day-NN.md`), especially its **Next** section.
- Open items in `docs/challenges.md` and `Open`/`Proposed` decisions in `docs/decisions.md`.
- `docs/concepts/README.md`: which concepts are done and which come next.
- If `logs/turns.jsonl` exists, run the latency report and note the latest p50/p95 V2V and each stage.
- `git status --short` and `git log --oneline -5`. Read only, never commit.

## 2. Work out the day number
Day N = the highest devlog day + 1, or Day 1 if there are no devlogs. If `$ARGUMENTS` contains a number, use that instead.

## 3. Recap (≤ 6 bullets)
Where the project stands, the last session's real numbers, what broke or is still open, and what the plan says comes next.

## 4. Propose today (a full-day session in a 9-day sprint to Dec 10)
- **Deadline check:** days left to Dec 10, and whether we're on track for the plan. If we're behind, say which stretch item to cut.
- **Concepts:** the ones `docs/concepts/README.md` lists for today, each with one line on why today. They're crash lessons; only 🧪 ones get a lab.
- **Tasks (2–4):** take them from today's entry in `docs/plan.md`. Each one gets a concrete *done when* and the **number it should produce** (ms, WER, success rate…). Order them so each concept is taught right before the task that needs it, and so something postable is done **by midday**.
- **Post hooks:** the midday (`/post`) and evening (`/wrap`) number or demo moment.
- If `$ARGUMENTS` names a focus, plan around it.

Then ask me to OK or adjust. **Don't write any code until I say go.**

## 5. After my OK
1. Create `docs/devlog/day-NN.md` from `docs/devlog/_template.md` and fill in only the **Plan** section.
2. Start with concept #1 as a crash lesson (CLAUDE.md learning mode), then build.
3. When the midday milestone lands, remind me to run `/post`.
4. Keep the task list current as we go. Log decisions and challenges as they happen, not only at wrap time.
