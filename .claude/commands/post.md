---
description: Draft the midday X post from what's been built since the last post
argument-hint: "[clip]  (add 'clip' to also get a 30–60 s clip suggestion)"
---

Draft X post #1 of today (the midday post). **Do not commit, push or post anything.**

1. **Find what's new:** read today's `docs/devlog/day-NN.md` (its Plan and the post hooks), the last file in `docs/posts/`, this conversation, and `git status --short`. Pick the **single most showable thing** built since the last post. It must be different from what the last post showed.
2. **Get a real number:** run whichever report or lab produced it. Never invent or round optimistically. If nothing is measured yet, use a demo moment instead (e.g. "it heard 'matlab…' and waited").
3. **Write `docs/posts/day-NN-a.md`:**
   - Starts with "Building Bumblebee — Day N"
   - ≤ 280 characters total, casual, first person, exactly one number or demo moment, no hype or buzzwords (see CLAUDE.md post style)
   - One alternative version
   - **Attach:** what to screenshot or screen-record (e.g. the terminal showing the latency table)
4. **If `$ARGUMENTS` contains "clip":** a 30–60 s clip plan covering what's on screen, what to say in Hinglish, any overlay, and 3–5 shots.
5. Show both versions in chat with their character counts, then get back to building.
