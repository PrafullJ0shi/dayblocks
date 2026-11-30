"""Read busy times from, and write a plan to, iCalendar (.ics) files (RFC 5545).

Reading handles what calendar exports usually contain: VEVENTs with DTSTART/DTEND as
local "floating" times, UTC times (ending in Z, converted to this computer's time zone), or
all-day dates (treated as busy all day). Recurring events (RRULE) are not expanded.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from .schedule import Plan


def _unfold(text: str) -> list[str]:
    out: list[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def _when(prop: str, value: str):
    v = value.strip()
    if "VALUE=DATE" in prop.upper() or (len(v) == 8 and v.isdigit()):
        return date(int(v[:4]), int(v[4:6]), int(v[6:8]))
    dt = datetime.strptime(v.rstrip("Z"), "%Y%m%dT%H%M%S")
    if v.endswith("Z"):
        dt = dt.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
    return dt


def read_busy(text: str) -> tuple[list[tuple[datetime, datetime]], int]:
    """Return busy intervals and the number of recurring events that were skipped."""
    busy, skipped, ev = [], 0, None
    for line in _unfold(text):
        if line.upper() == "BEGIN:VEVENT":
            ev = {}
        elif line.upper() == "END:VEVENT" and ev is not None:
            if "RRULE" in ev:
                skipped += 1
            elif "DTSTART" in ev:
                a = ev["DTSTART"]
                b = ev.get("DTEND", a)
                if isinstance(a, date) and not isinstance(a, datetime):
                    end = b if isinstance(b, date) and b > a else a + timedelta(days=1)
                    a, b = datetime.combine(a, datetime.min.time()), datetime.combine(end, datetime.min.time())
                if b > a:
                    busy.append((a, b))
            ev = None
        elif ev is not None and ":" in line:
            prop, value = line.split(":", 1)
            name = prop.split(";", 1)[0].upper()
            if name in ("DTSTART", "DTEND"):
                ev[name] = _when(prop, value)
            elif name == "RRULE":
                ev["RRULE"] = value
    return busy, skipped


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def write(p: Plan, stamp: datetime, include_breaks: bool = False) -> str:
    fmt = "%Y%m%dT%H%M%S"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//dayblocks//EN", "CALSCALE:GREGORIAN"]
    for i, b in enumerate(p.blocks):
        if b.kind == "break" and not include_breaks:
            continue
        title = "Break" if b.kind == "break" else b.task.title + (f" ({b.part}/{b.parts})" if b.parts > 1 else "")
        lines += ["BEGIN:VEVENT", f"UID:{b.start.strftime(fmt)}-{i}@dayblocks",
                  f"DTSTAMP:{stamp.astimezone(timezone.utc).strftime(fmt)}Z",
                  f"DTSTART:{b.start.strftime(fmt)}", f"DTEND:{b.end.strftime(fmt)}",
                  f"SUMMARY:{_esc(title)}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
