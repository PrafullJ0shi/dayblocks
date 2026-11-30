"""Place tasks into free working time, earliest deadline first, with focus breaks.

Earliest-deadline-first ordering minimises the maximum lateness of a set of tasks on one
worker (Jackson's rule, 1955), so if any order meets every deadline, this one does.
Priority only breaks ties between equal deadlines; tasks with no deadline come last.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .tasks import PRIORITY, Task

MIN_CHUNK = 15  # minutes; do not leave fragments shorter than this unless the task is done


@dataclass
class Block:
    start: datetime
    end: datetime
    kind: str          # "task" or "break"
    task: Task | None = None
    part: int = 1
    parts: int = 1

    @property
    def minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)


@dataclass
class Plan:
    blocks: list[Block]
    late: list[tuple[Task, int]]        # task, minutes after its deadline it finishes
    unplaced: list[tuple[Task, int]]    # task, minutes that did not fit in the horizon


@dataclass
class Settings:
    day_start: time = time(9, 0)
    day_end: time = time(17, 0)
    days: tuple[int, ...] = (0, 1, 2, 3, 4, 5, 6)   # weekday numbers, Monday = 0
    focus: int = 50
    brk: int = 10
    horizon_days: int = 7


def order_key(policy: str):
    far = datetime.max
    if policy == "deadline":
        return lambda t: (t.due or far, PRIORITY[t.priority], t.order)
    if policy == "priority":
        return lambda t: (PRIORITY[t.priority], t.due or far, t.order)
    if policy == "listed":
        return lambda t: t.order
    raise ValueError(f"unknown policy {policy!r}")


def free_windows(now: datetime, s: Settings, busy: list[tuple[datetime, datetime]]):
    """Working windows from now over the horizon, minus busy intervals, in order."""
    out = []
    for d in range(s.horizon_days):
        day: date = (now + timedelta(days=d)).date()
        if day.weekday() not in s.days:
            continue
        a, b = datetime.combine(day, s.day_start), datetime.combine(day, s.day_end)
        a = max(a, now)
        if a >= b:
            continue
        pieces = [(a, b)]
        for bs, be in sorted(busy):
            nxt = []
            for ps, pe in pieces:
                if be <= ps or bs >= pe:
                    nxt.append((ps, pe))
                    continue
                if bs > ps:
                    nxt.append((ps, bs))
                if be < pe:
                    nxt.append((be, pe))
            pieces = nxt
        out.extend(p for p in pieces if p[1] > p[0])
    return out


def plan(tasks: list[Task], now: datetime, s: Settings | None = None,
         busy: list[tuple[datetime, datetime]] | None = None, policy: str = "deadline") -> Plan:
    s = s or Settings()
    if s.focus < MIN_CHUNK or s.brk < 0:
        raise ValueError(f"focus must be at least {MIN_CHUNK} minutes and breaks not negative")
    now = now.replace(second=0, microsecond=0)
    queue = [[t, t.minutes] for t in sorted(tasks, key=order_key(policy))]
    windows = free_windows(now, s, busy or [])
    blocks: list[Block] = []
    worked = 0              # minutes of work since the last break
    last_end = None
    qi = 0
    for ws, we in windows:
        t = ws
        if last_end is not None and (t - last_end) >= timedelta(minutes=s.brk):
            worked = 0      # a gap (meeting, night) counts as a break
        while qi < len(queue) and t < we:
            if worked >= s.focus:
                if s.brk:
                    be = min(we, t + timedelta(minutes=s.brk))
                    blocks.append(Block(t, be, "break"))
                    t = be
                worked = 0
                continue
            task, left = queue[qi]
            room = int((we - t).total_seconds() // 60)
            n = min(left, s.focus - worked, room)
            if n < left and n < MIN_CHUNK:
                if room < MIN_CHUNK:
                    break                       # window too short; try the next one
                if s.focus - worked < MIN_CHUNK:  # take the break early rather than a sliver
                    worked = s.focus
                    continue
            end = t + timedelta(minutes=n)
            blocks.append(Block(t, end, "task", task))
            queue[qi][1] -= n
            t, worked = end, worked + n
            if queue[qi][1] == 0:
                qi += 1
        last_end = t
    # number the parts of split tasks and collect lateness
    done_at: dict[int, datetime] = {}
    counts: dict[int, int] = {}
    for b in blocks:
        if b.task:
            counts[id(b.task)] = counts.get(id(b.task), 0) + 1
            b.part = counts[id(b.task)]
            done_at[id(b.task)] = b.end
    for b in blocks:
        if b.task:
            b.parts = counts[id(b.task)]
    late, unplaced = [], []
    for task, left in queue:
        if left > 0:
            unplaced.append((task, left))
        elif task.due and done_at[id(task)] > task.due:
            late.append((task, int((done_at[id(task)] - task.due).total_seconds() // 60)))
    while blocks and blocks[-1].kind == "break":
        blocks.pop()
    return Plan(blocks, late, unplaced)


def next_block(p: Plan, now: datetime) -> Block | None:
    for b in p.blocks:
        if b.kind == "task" and b.end > now:
            return b
    return None
