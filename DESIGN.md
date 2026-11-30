# Design

dayblocks is for someone whose task list has become a wall: a student with five deadlines
this week, or anyone who finds a long list paralysing. It turns the list into a calm,
time-blocked plan with breaks, tells them honestly what will not fit, and can show just the
one next thing to do.

## Principles

1. One next step. `dayblocks next` prints a single task and a time, nothing else.
2. Honest about overload. If the work does not fit before a deadline, say so early, with
   the number of minutes missing, instead of silently overbooking.
3. Breaks are part of the plan, not an afterthought.
4. Plain text in, plain text and calendar files out. No account, no app to install beyond
   Python.

## Terminal output

- Times in 24-hour `HH:MM`, aligned in columns.
- Warnings start with `!` and come before the plan so they are not missed.
- No colour is required to read the output; colour is never the only signal.

## README and page tokens

| Role | Light | Dark |
|---|---|---|
| paper | `#FAF9F6` | `#14161A` |
| ink | `#1B1D22` | `#ECEAE5` |
| muted | `#5B606B` | `#A2A6AF` |
| accent | `#3F5E8C` | `#93B1DE` |

Fonts: **Bitter** for headings, **JetBrains Mono** for plans and code. No gradients, glows
or emoji.
