# 22 · Slot filling: the LLM extracts, code does the date math
*Taught: Day 8 · Used in: `src/bumblebee/agent/tools.py` (`resolve_when`, `add_reminder`)*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
"कल शाम 5 बजे पानी पीना याद दिलाना" holds three **slots**: *what* (पानी पीना), *which day* (कल), *what time* (शाम 5 बजे). Slot filling means pulling those out of free speech into fixed fields.

The LLM is great at the language part: it knows that "शाम 5" means 17:00, that "परसों" means the day after tomorrow, and that "पानी पीना" is the title. It is **bad at arithmetic on calendars**: what date is "next Friday" from Wednesday Dec 9, and does December have 31 days? It also doesn't know today's date unless we tell it. So the work is split:

- **LLM:** words → slots, in a small fixed vocabulary (`day: "tomorrow"`, `time: "17:00"`).
- **Code:** slots → an exact `datetime`, validated (in the future, within a year), plus the line we say back.

## Under the hood
```mermaid
flowchart LR
    u["'कल शाम 5 बजे<br/>पानी पीना याद दिलाना'"] --> llm["LLM tool call<br/>add_reminder"]
    llm -->|"title='पानी पीना'<br/>day='tomorrow'<br/>time='17:00'"| r["resolve_when()<br/>pure function, unit-tested"]
    r -->|"2026-12-10 17:00"| as["osascript argv<br/>→ Reminders.app"]
    r --> say["'कल, 10 December, शाम 5 बजे<br/>पानी पीना याद दिला दूँगा।'"]
```

**The slot vocabulary** (what the tool schema allows):
| Slot | Values | Example speech |
|---|---|---|
| `day` | `today`, `tomorrow`, `day after tomorrow`, a weekday (`friday`), a day of the month (`15`), or `YYYY-MM-DD` | आज, कल, परसों, शुक्रवार को, 15 तारीख को |
| `time` | `HH:MM`, 24-hour | शाम 5 बजे → `17:00`, सुबह साढ़े 7 → `07:30` |
| `in_minutes` | an integer, instead of day + time | 10 मिनट बाद → `10`, 2 घंटे बाद → `120` |

**Resolving** (all in code, against the Mac's clock):
- A weekday means its next occurrence (never today). A day of the month means this month if it's still ahead, else next month.
- No day and the time has already passed today → tomorrow ("5 बजे" said at 6 pm).
- **After midnight, "कल" means today's date.** At 01:55 on Dec 9, "कल शाम 5 बजे" means Dec 9 evening: the speaker hasn't slept yet. Before 4 am, `tomorrow` resolves to today's calendar date.
- The result must be in the future and within 366 days, or the tool fails and the model says so.

**Talking to Reminders:** AppleScript sends an **Apple Event** to Reminders.app: `make new reminder with properties {name:…, remind me date:…}`. The title goes in as an `argv` argument, never pasted into the script text, so a title with quotes in it can't change the script (script injection is impossible by construction). The first call triggers macOS's **Automation** prompt ("… wants to control Reminders"). That's TCC again (concept 13); denied gives error −1743.

**Readback without confirmation:** a reminder is `reversible` (delete it, nobody else is affected), so it runs at once. But the spoken line says back the **resolved** date ("कल, 10 December, शाम 5 बजे"), not the words the user said. If the model or the resolver got it wrong, the user hears it immediately.

## Numbers to remember
- One LLM call per reminder (template line, D-035); the AppleScript call is ≈ 100–200 ms.
- 4 slots, about 6 `day` forms: small enough that the model rarely invents a format, and the resolver rejects anything else.

## In Bumblebee
- D-036: the slot design, the after-midnight rule, `reversible` with a spoken resolved date.
- Task 3 of the 6 graded tasks.

## Code pointers
- `src/bumblebee/agent/tools.py`: `resolve_when` (pure), `spoken_when`, `add_reminder`.
- `tests/test_reminders.py`.

## Interview questions
**Q:** Why not let the LLM output an ISO datetime directly?
**A:** It doesn't know "now" unless you inject it, and even then calendar arithmetic (next Friday, month ends, after midnight) is where models slip. A tiny slot vocabulary plus a pure resolver is deterministic and unit-testable, and the spoken readback of the resolved date catches whatever is left.

**Q:** How do you pass user text to AppleScript safely?
**A:** As `argv` to `on run argv`, never by string formatting into the script. Same idea as parameterised SQL.

## Gotchas
- "कल" is both yesterday and tomorrow in Hindi; for a reminder it's always the future.
- "5 बजे" with no शाम/सुबह: the model picks 24-hour; if it's already past, the resolver moves it to tomorrow, and the readback says so.
- The Mac's timezone is the one used; no timezone slot.
