"""Command line interface: `dayblocks plan`, `dayblocks next`."""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, time
from pathlib import Path

from . import __version__
from .ics import read_busy, write
from .schedule import Settings, next_block, plan
from .tasks import DAYS, ParseError, parse


def _hhmm(s: str) -> time:
    try:
        h, m = s.split(":")
        return time(int(h), int(m))
    except ValueError:
        raise argparse.ArgumentTypeError("use HH:MM, e.g. 09:00") from None


def _hours(s: str) -> tuple[time, time]:
    try:
        a, b = s.split("-")
    except ValueError:
        raise argparse.ArgumentTypeError("use START-END, e.g. 09:00-17:00") from None
    a, b = _hhmm(a), _hhmm(b)
    if b <= a:
        raise argparse.ArgumentTypeError("the end must be after the start")
    return a, b


def _days(s: str) -> tuple[int, ...]:
    out = set()
    for part in s.lower().split(","):
        if "-" in part:
            a, b = part.split("-")
            i, j = DAYS.index(a), DAYS.index(b)
            out.update(range(i, j + 1) if i <= j else list(range(i, 7)) + list(range(0, j + 1)))
        elif part in DAYS:
            out.add(DAYS.index(part))
        else:
            raise argparse.ArgumentTypeError("use day names like mon-fri or mon,wed,sat")
    return tuple(sorted(out))


def _now(s: str | None) -> datetime:
    return datetime.fromisoformat(s) if s else datetime.now()


def fmt_minutes(n: int) -> str:
    h, m = divmod(n, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m"


def _build(a):
    now = _now(a.now)
    st = Settings(day_start=a.hours[0], day_end=a.hours[1], days=a.days, focus=a.focus,
                  brk=a.brk, horizon_days=a.horizon)
    text = Path(a.tasks).read_text(encoding="utf-8") if a.tasks != "-" else sys.stdin.read()
    tasks = parse(text, now.date(), st.day_end)
    busy, skipped = [], 0
    for f in a.busy or []:
        b, k = read_busy(Path(f).read_text(encoding="utf-8"))
        busy += b
        skipped += k
    return now, tasks, plan(tasks, now, st, busy), skipped


def cmd_plan(a) -> int:
    now, tasks, p, skipped = _build(a)
    total = sum(t.minutes for t in tasks)
    print(f"{len(tasks)} tasks, {fmt_minutes(total)} of work, planned from {now:%a %d %b %H:%M}")
    if skipped:
        print(f"! {skipped} repeating calendar events were not read; add them as busy time another way")
    for t, n in p.late:
        print(f"! {t.title}: finishes {fmt_minutes(n)} after its deadline ({t.due:%a %H:%M})")
    for t, n in p.unplaced:
        print(f"! {t.title}: {fmt_minutes(n)} does not fit in the next {a.horizon} days")
    if not p.late and not p.unplaced:
        print("Everything fits before its deadline.")
    day = None
    for b in p.blocks:
        if b.start.date() != day:
            day = b.start.date()
            print(f"\n{day:%A %d %B}")
        if b.kind == "break":
            if a.show_breaks:
                print(f"  {b.start:%H:%M}-{b.end:%H:%M}  break")
            continue
        part = f" ({b.part}/{b.parts})" if b.parts > 1 else ""
        due = f"  due {b.task.due:%a %H:%M}" if b.task.due else ""
        print(f"  {b.start:%H:%M}-{b.end:%H:%M}  {b.task.title}{part}{due}")
    if a.ics:
        Path(a.ics).write_text(write(p, datetime.now().astimezone(), a.show_breaks), encoding="utf-8", newline="")
        print(f"\nCalendar file written: {a.ics}")
    return 1 if (p.late or p.unplaced) and a.strict else 0


def cmd_next(a) -> int:
    now, _, p, _ = _build(a)
    b = next_block(p, now)
    if not b:
        print("Nothing left to plan.")
        return 0
    when = "now" if b.start <= now else f"at {b.start:%H:%M}" + ("" if b.start.date() == now.date() else f" on {b.start:%a}")
    left = int((b.end - max(b.start, now)).total_seconds() // 60)
    print(f"{b.task.title}, {when}, for {fmt_minutes(left)}.")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dayblocks", description="Turn a plain-text task list into a time-blocked plan with breaks.")
    p.add_argument("--version", action="version", version=f"dayblocks {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, hlp in [("plan", cmd_plan, "print the plan, optionally as a calendar file"),
                          ("next", cmd_next, "print only the one next thing to do")]:
        s = sub.add_parser(name, help=hlp)
        s.add_argument("tasks", help="task list file (or - for standard input)")
        s.add_argument("--hours", type=_hours, default=(time(9), time(17)), help="working hours, default 09:00-17:00")
        s.add_argument("--days", type=_days, default=tuple(range(7)), help="working days, e.g. mon-fri (default every day)")
        s.add_argument("--focus", type=int, default=50, help="minutes of work before a break (default 50)")
        s.add_argument("--break", dest="brk", type=int, default=10, help="break length in minutes (default 10)")
        s.add_argument("--horizon", type=int, default=7, help="days to plan ahead (default 7)")
        s.add_argument("--busy", action="append", help="an .ics calendar export of times you are not free (repeatable)")
        s.add_argument("--now", help="plan as if it were this time (YYYY-MM-DDTHH:MM)")
        s.set_defaults(func=fn)
        if name == "plan":
            s.add_argument("--ics", help="write the plan to this .ics file")
            s.add_argument("--show-breaks", action="store_true", help="list breaks too")
            s.add_argument("--strict", action="store_true", help="exit with 1 if anything is late or does not fit")
    return p


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        return a.func(a)
    except (ParseError, ValueError, OSError) as err:
        print(f"dayblocks: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
