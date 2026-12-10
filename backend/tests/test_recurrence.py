from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.errors import AppError
from app.models import Occurrence, Task, Team
from app.services.occurrences import ensure_occurrences, run_scheduler, team_today
from app.services.recurrence import due_dates, validate_schedule

MON, TUE, WED, FRI = 0, 1, 2, 4


def test_one_time_is_just_its_date():
    assert due_dates("one_time", date(2026, 12, 20), None, [], date(2026, 12, 1)) == [date(2026, 12, 20)]


def test_weekdays_only():
    got = due_dates("permanent", date(2026, 12, 7), None, [MON, FRI], date(2026, 12, 20))
    assert got == [date(2026, 12, 7), date(2026, 12, 11), date(2026, 12, 14), date(2026, 12, 18)]


def test_end_date_is_included():
    got = due_dates("period", date(2026, 12, 7), date(2026, 12, 9), list(range(7)), date(2026, 12, 30))
    assert got == [date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)]


def test_not_started_yet_gives_nothing():
    assert due_dates("permanent", date(2026, 12, 20), None, [MON], date(2026, 12, 8)) == []


def test_start_today_is_created_immediately():
    assert due_dates("permanent", date(2026, 12, 8), None, [TUE], date(2026, 12, 8)) == [date(2026, 12, 8)]


@pytest.mark.parametrize("args", [
    ("permanent", date(2026, 1, 1), None, []),
    ("permanent", date(2026, 1, 1), date(2026, 2, 1), [1]),
    ("period", date(2026, 1, 1), None, [1]),
    ("period", date(2026, 2, 1), date(2026, 1, 1), [1]),
    ("one_time", date(2026, 1, 1), None, [1]),
    ("permanent", date(2026, 1, 1), None, [7]),
])
def test_bad_schedules_are_refused(args):
    with pytest.raises(AppError):
        validate_schedule(*args)


def _task(db, team, **kw):
    t = db.scalar(select(Team))
    row = Task(team_id=t.id, name="n", description="", priority="low",
               responsible_id=t.creator_id, creator_id=t.creator_id,
               recurrence_type=kw.get("rtype", "permanent"),
               start_date=kw["start"], end_date=kw.get("end"), weekdays=kw["days"])
    db.add(row)
    db.commit()
    return row


def test_running_twice_creates_nothing_new(team, db):
    task = _task(db, team, start=date(2026, 12, 1), days=list(range(7)))
    first = ensure_occurrences(db, task, date(2026, 12, 8))
    second = ensure_occurrences(db, task, date(2026, 12, 8))
    assert (first, second) == (8, 0)


def test_missed_days_are_filled_in(team, db):
    task = _task(db, team, start=date(2026, 12, 1), days=list(range(7)))
    ensure_occurrences(db, task, date(2026, 12, 3))
    ensure_occurrences(db, task, date(2026, 12, 8))   # the job was off for days
    n = db.scalar(select(func.count()).select_from(Occurrence))
    assert n == 8


def test_scheduler_uses_team_timezone_at_midnight(team, db):
    # 23:30 UTC on 7 Dec is already 8 Dec in Lagos (UTC+1).
    now = datetime(2026, 12, 7, 23, 30, tzinfo=UTC)
    t = db.scalar(select(Team))
    assert team_today(t, now) == date(2026, 12, 8)
    _task(db, team, start=date(2026, 12, 8), days=[TUE])   # 8 Dec 2026 is a Tuesday
    assert run_scheduler(db, now) == 1
    assert run_scheduler(db, now) == 0
    earlier = datetime(2026, 12, 7, 22, 30, tzinfo=UTC)   # still 7 Dec in Lagos
    assert team_today(t, earlier) == date(2026, 12, 7)
