"""Schedule edits that preserve occurrence work and history."""

from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import (
    Artifact,
    Comment,
    Occurrence,
    OccurrenceEvent,
    Task,
)
from ..rules import NEW_STATE, Recurrence, state_of


def _occurrence_activity(db: Session, occurrence: Occurrence) -> bool:
    return any(
        db.scalar(select(func.count()).where(column == occurrence.id))
        for column in (
            OccurrenceEvent.occurrence_id,
            Artifact.occurrence_id,
            Comment.occurrence_id,
        )
    )


def move_one_time(db: Session, task: Task, new_start: date) -> None:
    """A one-time task's date may move only while its work is untouched."""
    occurrence = db.scalar(select(Occurrence).where(Occurrence.task_id == task.id))
    if not occurrence:
        return
    untouched = not _occurrence_activity(db, occurrence)
    if state_of(occurrence.work_status, occurrence.approval_status) != NEW_STATE or not untouched:
        raise AppError(409, "The date can't change once work has started")
    occurrence.scheduled_date = new_start


def remove_obsolete_future_occurrences(db: Session, task: Task, today: date) -> None:
    """Drop untouched future occurrences that no longer match the edited schedule."""
    occurrences = db.scalars(
        select(Occurrence)
        .where(Occurrence.task_id == task.id, Occurrence.scheduled_date >= today)
        .order_by(Occurrence.scheduled_date)
    )
    obsolete = []
    for occurrence in occurrences:
        scheduled = occurrence.scheduled_date
        if task.recurrence_type == Recurrence.ONE_TIME.value:
            keep = scheduled == task.start_date
        elif scheduled < task.start_date or (task.end_date and scheduled > task.end_date):
            keep = False
        else:
            keep = scheduled.weekday() in task.weekdays
        if not keep and not _occurrence_activity(db, occurrence):
            obsolete.append(occurrence.id)
    if obsolete:
        db.execute(delete(Occurrence).where(Occurrence.id.in_(obsolete)))
