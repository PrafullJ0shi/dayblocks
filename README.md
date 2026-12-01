<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png">
    <img alt="dayblocks: turn a task list into a calm, time-blocked plan with breaks" src="docs/assets/banner-light.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3F5E8C"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3F5E8C">
  <img alt="Tests: 17 passed" src="https://img.shields.io/badge/pytest-17%20passed-3F5E8C">
  <a href="docs/RESULTS.md"><img alt="Deadlines met in benchmark: 97.8%" src="https://img.shields.io/badge/deadlines%20met-97.8%25-3F5E8C"></a>
  <img alt="Dependencies: none" src="https://img.shields.io/badge/dependencies-none-3F5E8C">
</p>

# dayblocks: a time blocking planner that turns a to-do list into a daily schedule with breaks and deadline warnings

**dayblocks** turns a plain-text task list into a time-blocked plan. Write each task with a
rough duration and, if it has one, a deadline. dayblocks fits the work into your free hours
around your classes or meetings, earliest deadline first, with a break after every focus
block. If something will not fit before its deadline, it says so first, by how many
minutes. `dayblocks next` shows only the one thing to do now. The plan can be imported into
any calendar app.

**Project page:** [prafullj0shi.github.io/dayblocks](https://prafullj0shi.github.io/dayblocks/)

## Who it is for

A student with five deadlines this week, or anyone for whom a long list turns into
paralysis. The usual advice is "make a schedule", which is itself a task. dayblocks makes the
schedule from the list you already have and is honest when the week is overbooked, so the
choice of what to drop is made on Monday instead of on Thursday night.

## Status

Version 0.1.0. On 2,000 synthetic weeks ([full results](docs/RESULTS.md)):

| Order | Deadlines met | Weeks with every deadline met |
|---|---|---|
| Earliest deadline first (dayblocks) | 97.8% | 91.4% |
| Highest priority first | 86.5% | 52.9% |
| As written in the list | 80.9% | 38.6% |

The weeks are synthetic, so this tests the planning logic, not how well people estimate or
follow a plan. Repeating calendar events are not read yet.

| A week that fits | A tighter week with a warning |
|---|---|
| ![The example week planned around three classes](docs/assets/demo-plan.png) | ![With 09:00-13:00 hours, the quiz revision is flagged as 30 minutes late](docs/assets/demo-tight.png) |

## Install

Python 3.10 or newer, no other packages. On Windows (PowerShell):

```powershell
git clone https://github.com/PrafullJ0shi/dayblocks
cd dayblocks
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` instead.

## Quick start

Write a task list, one task per line (this is [examples/week.txt](examples/week.txt)):

```text
Physics lab report 3h due thu 17:00 !high #physics
Revise thermodynamics for the quiz 2h due wed 09:00 #physics
Read chapter 4 of the economics text 1h30m #econ
- [ ] Email the lab TA about the missing data 10m due today
- [ ] Group project slides 2h due fri 12:00 #project
- [x] Submit the library form 5m
Practise two past papers 4h due sat !high
Tidy notes 45m !low
```

Then:

```powershell
dayblocks plan examples\week.txt --busy examples\classes.ics --now 2026-12-01T09:00
dayblocks plan examples\week.txt --days mon-fri --hours 10:00-18:00 --ics week.ics
dayblocks next examples\week.txt --now 2026-12-01T09:05
```

```text
Email the lab TA about the missing data, now, for 10m.
```

`--busy` takes a calendar export (.ics) and is repeatable. `--ics` writes the plan as a
calendar file to import into Google Calendar, Outlook or Apple Calendar. Leave out `--now` to
plan from the current time. `dayblocks plan --help` lists every option, including
`--focus`, `--break`, `--horizon`, `--show-breaks` and `--strict`.

## Task format

| Part | Examples | Notes |
|---|---|---|
| Duration (required) | `45m`, `2h`, `1h30m`, `1.5h` | your estimate |
| Deadline | `due today`, `due fri 12:00`, `due 2026-12-24` | no time = end of the working day |
| Priority | `!high`, `!low` | breaks ties between equal deadlines |
| Tags | `#physics` | kept for your reference |
| Checkbox | `- [ ]`, `- [x]` | ticked tasks are skipped |

## How it works

Free time is your working hours minus busy calendar events. Tasks are placed earliest
deadline first, which minimises the worst lateness for one person doing one thing at a time
(Jackson's rule). Work is split into focus blocks with breaks, and blocks under 15 minutes are
not created unless they finish a task. Details: [docs/METHOD.md](docs/METHOD.md).

```mermaid
flowchart LR
  T["task list .txt"] --> P["parse: duration,<br/>deadline, priority"]
  C["busy calendar .ics"] --> F["free windows"]
  P --> S["earliest deadline first<br/>focus blocks + breaks"]
  F --> S
  S --> O["plan, late warnings,<br/>next task, .ics export"]
```

## Tests

```powershell
pytest                           # 17 tests
python scripts/benchmark.py      # the order comparison in docs/RESULTS.md
```

Result on 1 December 2026: 17 passed, 0 failed.

## Project layout

```text
src/dayblocks/tasks.py      task-list parser
src/dayblocks/schedule.py   free windows, ordering, blocks and breaks
src/dayblocks/ics.py        calendar reading and writing (RFC 5545)
src/dayblocks/cli.py        the dayblocks command
examples/                   a sample week and class timetable
scripts/benchmark.py        2,000-week order comparison
docs/                       method, results, roadmap, benchmark.json
tests/                      pytest suite
```

## Documentation

[Method](docs/METHOD.md) · [Results](docs/RESULTS.md) · [Roadmap](docs/ROADMAP.md) ·
[Changelog](CHANGELOG.md) · [Design notes](DESIGN.md)

## Roadmap

- Expand repeating calendar events (RRULE) for a weekly timetable.
- `dayblocks done "task"` to tick a task off and re-plan from now.
- Compare planned and actual time and suggest a personal estimate multiplier.

Full list: [docs/ROADMAP.md](docs/ROADMAP.md).

## Limits

- The benchmark uses 2,000 synthetic weeks, so it tests the planning logic, not how well people estimate or follow a plan.
- Repeating calendar events in `--busy` files are not expanded yet.
- One person doing one thing at a time; no task dependencies.

## Credits

Fonts in the banner: Bitter and JetBrains Mono (SIL Open Font License). This project was
built with AI-assisted coding. Every number in it comes from a script in this repository and
can be re-run.

## Licence

MIT. See [LICENSE](LICENSE).
