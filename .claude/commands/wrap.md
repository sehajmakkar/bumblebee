---
description: End a Bumblebee build day: devlog, concept notes, post draft
argument-hint: "[clip]  (add 'clip' to also get a 30–60 s clip suggestion)"
---

Wrap up today's session. **Do not commit or push anything.**

## 1. Gather (read-only)
- This conversation, `git status --short` and `git diff --stat`.
- Today's `docs/devlog/day-NN.md` (its Plan section).
- Real numbers: run whichever reports exist (latency report, benchmark, evals). **Never invent or estimate a number.** If something wasn't measured, write "not measured".

## 2. Devlog
Fill in `docs/devlog/day-NN.md`: **Built**, **Learned**, **Broke** (and how it was fixed), **Numbers** (a table that says how each was measured), **Next** (2–3 bullets that `/day` will pick up). Plain and factual.

## 3. Concept notes
For each concept taught today:
1. Create or update `docs/concepts/NN-slug.md` from `docs/concepts/_template.md`: explanation, under the hood, numbers to remember, code pointers, interview Q&A, gotchas.
2. Ask me to explain it back in 2–4 lines. Paste my answer **verbatim** under "In my words". If anything is wrong, add a short "Correction:" under it. If I skip, leave the TODO.
3. Tick it off in `docs/concepts/README.md`.

## 4. Bookkeeping
- New decisions → `docs/decisions.md`. New or resolved problems → `docs/challenges.md` (symptom → root cause → fix → lesson).
- Tick finished items in `docs/plan.md`. If the plan changed, update it and say why.

## 5. Evening X post (post #2 of the day)
Write `docs/posts/day-NN-b.md`. It must show something **different** from today's midday post (`day-NN-a.md`):
- Starts with "Building Bumblebee — Day N"
- **≤ 280 characters**, casual, first person, **exactly one concrete number or demo moment**, no hype or buzzwords (see CLAUDE.md post style)
- One alternative version
- **Attach:** what to screenshot or record

Show both versions in chat with their character counts.

## 6. Clip (only if `$ARGUMENTS` contains "clip")
Suggest one 30–60 s clip: what's on screen, what I say (in Hinglish), what overlay to show (e.g. the latency breakdown), and a 3–5 step shot list.

## 7. Close
- A suggested commit message for me to use myself: plain, **no Co-Authored-By or AI attribution**.
- The single first thing to do next session, and days left to Dec 10 (on track or behind, and what to cut if behind).
