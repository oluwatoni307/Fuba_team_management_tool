"""Creating and editing tasks."""

from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Artifact, Comment, Occurrence, OccurrenceEvent, Task, TaskParticipant
from ..rules import NEW_STATE, Recurrence, state_of
from ..schemas import TaskIn
from .occurrences import ensure_occurrences
from .recurrence import validate_schedule


def _set_participants(task: Task, ids: set) -> None:
    ids.discard(task.responsible_id)
    keep = [r for r in task.participant_rows if r.user_id in ids]
    have = {r.user_id for r in keep}
    task.participant_rows[:] = keep + [TaskParticipant(user_id=u) for u in ids - have]


def create_task(db: Session, ctx: Ctx, data: TaskIn, today: date) -> Task:
    if data.start_date < today:
        raise AppError(422, "The start date can't be in the past")
    validate_schedule(data.recurrence_type, data.start_date, data.end_date, data.weekdays)
    scope.require_members(db, ctx.team.id, set(data.participant_ids) | {data.responsible_id})
    task = Task(
        team_id=ctx.team.id, creator_id=ctx.user.id, name=data.name.strip(),
        description=data.description.strip(), priority=data.priority.value,
        responsible_id=data.responsible_id, recurrence_type=data.recurrence_type.value,
        start_date=data.start_date, end_date=data.end_date,
        weekdays=sorted(set(data.weekdays)),
    )
    db.add(task)
    db.flush()
    _set_participants(task, set(data.participant_ids))
    ensure_occurrences(db, task, today)
    db.commit()
    return scope.team_task(db, ctx.team.id, task.id)


def _move_one_time(db: Session, task: Task, new_start: date) -> None:
    """A one-time task's date may move only while its work is untouched."""
    occ = db.scalar(select(Occurrence).where(Occurrence.task_id == task.id))
    if not occ:
        return
    touched = any(
        db.scalar(select(func.count()).where(col == occ.id))
        for col in (OccurrenceEvent.occurrence_id, Artifact.occurrence_id, Comment.occurrence_id)
    )
    if state_of(occ.work_status, occ.approval_status) != NEW_STATE or touched:
        raise AppError(409, "The date can't change once work has started")
    occ.scheduled_date = new_start


def _occurrence_touched(db: Session, occ: Occurrence) -> bool:
    return any(
        db.scalar(select(func.count()).where(col == occ.id))
        for col in (OccurrenceEvent.occurrence_id, Artifact.occurrence_id, Comment.occurrence_id)
    )


def _remove_obsolete_future_occurrences(db: Session, task: Task, today: date) -> None:
    """Drop untouched future occurrences that no longer match the edited schedule."""
    occurrences = db.scalars(
        select(Occurrence)
        .where(Occurrence.task_id == task.id, Occurrence.scheduled_date >= today)
        .order_by(Occurrence.scheduled_date)
    )
    obsolete = []
    for occ in occurrences:
        scheduled = occ.scheduled_date
        if task.recurrence_type == Recurrence.ONE_TIME.value:
            keep = scheduled == task.start_date
        elif scheduled < task.start_date or (task.end_date and scheduled > task.end_date):
            keep = False
        else:
            keep = scheduled.weekday() in task.weekdays
        if not keep and not _occurrence_touched(db, occ):
            obsolete.append(occ.id)
    if obsolete:
        db.execute(delete(Occurrence).where(Occurrence.id.in_(obsolete)))


def update_task(db: Session, ctx: Ctx, task_id, data: TaskIn, today: date) -> Task:
    task = scope.team_task(db, ctx.team.id, task_id)
    if task.creator_id != ctx.user.id:
        raise AppError(403, "Only the task creator can edit this task")
    weekdays = sorted(set(data.weekdays))
    old = (task.recurrence_type, task.start_date, task.end_date, list(task.weekdays))
    start = data.start_date
    changed = (data.recurrence_type, start, data.end_date, weekdays) != old
    if changed:
        # Schedule edits only reach the future. History stays as it is.
        if data.end_date and data.end_date < today:
            raise AppError(422, "The end date can't be in the past")
        if data.recurrence_type == Recurrence.ONE_TIME and start < today:
            raise AppError(422, "The date can't be in the past")
        start = max(start, today)
    validate_schedule(data.recurrence_type, start, data.end_date, weekdays)
    scope.require_members(db, ctx.team.id, set(data.participant_ids) | {data.responsible_id})
    if (changed and task.recurrence_type == Recurrence.ONE_TIME
            and data.recurrence_type == Recurrence.ONE_TIME and start != task.start_date):
        _move_one_time(db, task, start)
    task.name, task.description = data.name.strip(), data.description.strip()
    task.priority, task.responsible_id = data.priority.value, data.responsible_id
    task.recurrence_type, task.start_date = data.recurrence_type.value, start
    task.end_date, task.weekdays = data.end_date, weekdays
    _remove_obsolete_future_occurrences(db, task, today)
    _set_participants(task, set(data.participant_ids))
    db.flush()
    ensure_occurrences(db, task, today)
    db.commit()
    return scope.team_task(db, ctx.team.id, task.id)
