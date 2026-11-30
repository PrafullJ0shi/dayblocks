# Method

## Reading the list

Each line is one task. dayblocks pulls out, in this order: a deadline (`due` plus today,
tomorrow, a weekday or an ISO date, and an optional `HH:MM`), a priority (`!high`, `!low`),
tags (`#word`) and a duration (`45m`, `2h`, `1h30m`, `1.5h`). What is left is the task name.
Markdown checkboxes work: `- [ ]` is a task, `- [x]` is skipped. A deadline without a time
means the end of that working day. A line it cannot read stops the run with its line number,
rather than being silently dropped.

## Free time

Working hours (default 09:00-17:00) on the chosen days, from now until the horizon (default
7 days), minus every busy interval read from `--busy` calendar files. Calendar files are read
for single events with local or UTC times and all-day events. Repeating events are counted
and reported but not expanded, so add them another way (for example, export a single week
from the calendar app).

## Order

Tasks are sorted by deadline, earliest first; priority breaks ties, and tasks without a
deadline go last in the order written. For one person doing one task at a time, this
earliest-deadline-first order minimises the worst lateness (Jackson's rule, 1955): if some
order meets every deadline, this one does. Breaks and the minimum block length mean the
guarantee is close rather than exact here; the [benchmark](RESULTS.md) measures it.

## Blocks and breaks

Work is placed in the free windows in that order. After `--focus` minutes of continuous work
(default 50) comes a `--break` (default 10). A gap of at least a break's length, such as a
class or the night, also resets the focus counter. Blocks shorter than 15 minutes are not
created unless they finish a task, so a 10-minute gap before a lecture is left free instead
of being filled with a fragment of an essay.

## Warnings

After planning, every task that finishes after its deadline is listed with the number of
minutes it is late, and every task that does not fit inside the horizon is listed with the
minutes left over. Both come before the plan. `--strict` turns them into exit code 1 for
scripts.

## Calendar output

`--ics FILE` writes one event per block (optionally breaks too) as an RFC 5545 calendar
with local "floating" times, which Google Calendar, Outlook and Apple Calendar import as
times in the calendar's own zone.
