"""Parse a plain-text task list.

One task per line:

    Write lab report 1h30m due thu 17:00 !high #bio
    Read chapter 4 45m
    - [ ] Email the lab TA 10m due today
    - [x] Already done 20m          (skipped)

Duration: 45m, 2h, 1h30m or 1.5h (required). Deadline: "due" followed by today, tomorrow,
a weekday (mon..sun, the next one including today) or a date (2026-12-04), optionally a
time (17:00); without a time the deadline is the end of that working day. Priority: !high
or !low (default normal). Tags: #word. Blank lines and lines starting with "#" are ignored.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
PRIORITY = {"high": 0, "normal": 1, "low": 2}

_DUR = re.compile(r"(?<!\S)(?:(\d+(?:\.\d+)?)h)?(?:(\d+)m(?:in)?)?(?!\S)", re.I)
_DUE = re.compile(r"(?<!\S)due\s+(today|tomorrow|mon|tue|wed|thu|fri|sat|sun|\d{4}-\d{2}-\d{2})"
                  r"(?:\s+(\d{1,2}):(\d{2}))?(?!\S)", re.I)
_PRI = re.compile(r"(?<!\S)!(high|low|normal)(?!\S)", re.I)
_TAG = re.compile(r"(?<!\S)#(\w[\w-]*)")
_BOX = re.compile(r"^\s*(?:[-*]\s*)?\[( |x|X)\]\s*")


class ParseError(ValueError):
    def __init__(self, line_no: int, text: str, why: str):
        super().__init__(f"line {line_no}: {why}: {text.strip()!r}")
        self.line_no = line_no


@dataclass
class Task:
    title: str
    minutes: int
    due: datetime | None = None
    priority: str = "normal"
    tags: list[str] = field(default_factory=list)
    order: int = 0  # position in the file, used to break ties


def _day(word: str, today: date) -> date:
    w = word.lower()
    if w == "today":
        return today
    if w == "tomorrow":
        return today + timedelta(days=1)
    if w in DAYS:
        return today + timedelta(days=(DAYS.index(w) - today.weekday()) % 7)
    return date.fromisoformat(w)


def parse_line(line: str, today: date, day_end: time, line_no: int = 1) -> Task | None:
    raw = line
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    m = _BOX.match(s)
    if m:
        if m.group(1).lower() == "x":
            return None
        s = s[m.end():]
    elif s[:2] in ("- ", "* "):
        s = s[2:]
    due = None
    m = _DUE.search(s)
    if m:
        try:
            d = _day(m.group(1), today)
        except ValueError:
            raise ParseError(line_no, raw, "bad date") from None
        if m.group(2):
            hh, mm = int(m.group(2)), int(m.group(3))
            if hh > 23 or mm > 59:
                raise ParseError(line_no, raw, "bad time")
            due = datetime.combine(d, time(hh, mm))
        else:
            due = datetime.combine(d, day_end)
        s = s[:m.start()] + s[m.end():]
    pri = "normal"
    m = _PRI.search(s)
    if m:
        pri = m.group(1).lower()
        s = s[:m.start()] + s[m.end():]
    tags = _TAG.findall(s)
    s = _TAG.sub("", s)
    minutes = None
    for m in _DUR.finditer(s):
        if m.group(0).strip() and (m.group(1) or m.group(2)):
            minutes = round(float(m.group(1) or 0) * 60) + int(m.group(2) or 0)
            s = s[:m.start()] + s[m.end():]
            break
    if not minutes:
        raise ParseError(line_no, raw, "no duration (write e.g. 45m or 1h30m)")
    title = re.sub(r"\s+", " ", s).strip(" -")
    if not title:
        raise ParseError(line_no, raw, "no task name")
    return Task(title, minutes, due, pri, tags)


def parse(text: str, today: date, day_end: time = time(17, 0)) -> list[Task]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        t = parse_line(line, today, day_end, i)
        if t:
            t.order = len(out)
            out.append(t)
    return out
