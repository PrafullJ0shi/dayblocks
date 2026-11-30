from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest

from dayblocks import cli
from dayblocks.ics import read_busy, write
from dayblocks.schedule import Settings, free_windows, next_block, plan
from dayblocks.tasks import ParseError, Task, parse, parse_line

TUE = date(2026, 12, 1)  # a Tuesday
NOW = datetime(2026, 12, 1, 9, 0)
EX = Path(__file__).parents[1] / "examples"


def test_parse_fields():
    t = parse_line("Physics lab report 1h30m due thu 17:00 !high #physics", TUE, time(17))
    assert (t.title, t.minutes, t.priority, t.tags) == ("Physics lab report", 90, "high", ["physics"])
    assert t.due == datetime(2026, 12, 3, 17, 0)


@pytest.mark.parametrize("text,minutes", [("a 45m", 45), ("a 2h", 120), ("a 1.5h", 90), ("a 1h05m", 65)])
def test_durations(text, minutes):
    assert parse_line(text, TUE, time(17)).minutes == minutes


def test_due_words():
    end = time(17)
    assert parse_line("a 5m due today", TUE, end).due == datetime(2026, 12, 1, 17)
    assert parse_line("a 5m due tomorrow 08:30", TUE, end).due == datetime(2026, 12, 2, 8, 30)
    assert parse_line("a 5m due tue", TUE, end).due.date() == TUE          # today counts
    assert parse_line("a 5m due mon", TUE, end).due.date() == date(2026, 12, 7)
    assert parse_line("a 5m due 2026-12-25", TUE, end).due.date() == date(2026, 12, 25)


def test_checkboxes_comments_and_errors():
    tasks = parse("# note\n\n- [ ] open 10m\n- [x] done 10m\n* bullet 5m\n", TUE)
    assert [t.title for t in tasks] == ["open", "bullet"]
    with pytest.raises(ParseError, match="line 1"):
        parse("no duration here", TUE)
    with pytest.raises(ParseError):
        parse("a 10m due 2026-13-40", TUE)


def test_free_windows_cut_out_busy_time():
    w = free_windows(NOW, Settings(horizon_days=1), [(NOW.replace(hour=10), NOW.replace(hour=12))])
    assert w == [(NOW, NOW.replace(hour=10)), (NOW.replace(hour=12), NOW.replace(hour=17))]


def test_breaks_after_each_focus_block():
    p = plan([Task("long", 120)], NOW, Settings(horizon_days=1))
    kinds = [(b.kind, b.minutes) for b in p.blocks]
    assert kinds == [("task", 50), ("break", 10), ("task", 50), ("break", 10), ("task", 20)]
    assert [b.part for b in p.blocks if b.task] == [1, 2, 3]


def test_earliest_deadline_first_meets_what_listed_order_misses():
    tasks = [Task("later", 240, NOW + timedelta(days=2), order=0),
             Task("soon", 120, NOW.replace(hour=12), order=1)]
    assert plan(tasks, NOW).late == []
    late = plan(tasks, NOW, policy="listed").late
    assert [t.title for t, _ in late] == ["soon"]


def test_overload_is_reported():
    p = plan([Task("huge", 3000)], NOW, Settings(horizon_days=1))
    (t, left), = p.unplaced
    assert t.title == "huge" and left == 3000 - sum(b.minutes for b in p.blocks if b.task)


def test_no_tiny_fragments_before_a_meeting():
    busy = [(NOW.replace(hour=9, minute=10), NOW.replace(hour=12))]  # only 10 free minutes first
    p = plan([Task("essay", 60)], NOW, Settings(horizon_days=1), busy)
    assert p.blocks[0].start == NOW.replace(hour=12)


def test_zero_break_does_not_hang():
    p = plan([Task("x", 200)], NOW, Settings(horizon_days=1, brk=0))
    assert sum(b.minutes for b in p.blocks if b.task) == 200


def test_next_block():
    p = plan(parse("a 30m\nb 30m", TUE), NOW)
    assert next_block(p, NOW + timedelta(minutes=40)).task.title == "b"


def test_ics_round_trip_and_reading_exports():
    p = plan(parse("Essay, part one 30m", TUE), NOW)
    text = write(p, datetime(2026, 12, 1, 3, 30).astimezone())
    assert "SUMMARY:Essay\\, part one" in text and text.endswith("END:VCALENDAR\r\n")
    busy, skipped = read_busy(text)
    assert busy == [(NOW, NOW + timedelta(minutes=30))] and skipped == 0
    busy, _ = read_busy((EX / "classes.ics").read_text())
    assert len(busy) == 3
    allday = "BEGIN:VEVENT\nDTSTART;VALUE=DATE:20261205\nEND:VEVENT\nBEGIN:VEVENT\nDTSTART:20261201T090000\nRRULE:FREQ=WEEKLY\nEND:VEVENT"
    busy, skipped = read_busy(allday)
    assert busy == [(datetime(2026, 12, 5), datetime(2026, 12, 6))] and skipped == 1


def test_cli_plan_and_next(capsys, tmp_path):
    out_ics = tmp_path / "plan.ics"
    args = [str(EX / "week.txt"), "--busy", str(EX / "classes.ics"), "--now", "2026-12-01T09:00"]
    assert cli.main(["plan", *args, "--ics", str(out_ics)]) == 0
    text = capsys.readouterr().out
    assert "7 tasks" in text and "Physics lab report" in text and out_ics.exists()
    assert cli.main(["next", *args]) == 0
    assert capsys.readouterr().out.startswith("Email the lab TA")


def test_cli_strict_exit_code(tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("too much 30h due today\n")
    assert cli.main(["plan", str(f), "--now", "2026-12-01T09:00", "--strict"]) == 1
