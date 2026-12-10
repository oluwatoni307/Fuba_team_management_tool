"""Pure schedule rules. No database in here, so they are easy to test."""

from datetime import date, timedelta

from ..errors import AppError
from ..rules import Recurrence


def validate_schedule(
    rtype: str, start: date, end: date | None, weekdays: list[int]
) -> None:
    if rtype not in {r.value for r in Recurrence}:
        raise AppError(422, "Unknown repeat type")
    if rtype == Recurrence.ONE_TIME:
        if end or weekdays:
            raise AppError(422, "A one-time task has no end date or weekdays")
        return
    if not weekdays or any(d < 0 or d > 6 for d in weekdays):
        raise AppError(422, "Pick at least one weekday")
    if rtype == Recurrence.PERMANENT and end:
        raise AppError(422, "An ongoing task has no end date")
    if rtype == Recurrence.PERIOD:
        if not end:
            raise AppError(422, "A task with a period needs an end date")
        if end < start:
            raise AppError(422, "The end date is before the start date")


def due_dates(
    rtype: str, start: date, end: date | None, weekdays: list[int], today: date
) -> list[date]:
    """Every date that should have an occurrence by `today` (end date included)."""
    if rtype == Recurrence.ONE_TIME:
        return [start]
    last = min(today, end) if end else today
    wanted = set(weekdays)
    out, day = [], start
    while day <= last:
        if day.weekday() in wanted:
            out.append(day)
        day += timedelta(days=1)
    return out
