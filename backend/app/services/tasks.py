"""Creating and editing tasks."""

from datetime import date

from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Task, TaskParticipant
from ..rules import Recurrence
from ..schemas import TaskIn
from .occurrences import ensure_occurrences
from .recurrence import validate_schedule
from .task_deliverables import create_definitions
from .task_scheduling import move_one_time, remove_obsolete_future_occurrences


def _set_participants(task: Task, ids: set) -> None:
    ids.discard(task.responsible_id)
    keep = [r for r in task.participant_rows if r.user_id in ids]
    have = {r.user_id for r in keep}
    task.participant_rows[:] = keep + [TaskParticipant(user_id=u) for u in ids - have]


def create_task(db: Session, ctx: Ctx, data: TaskIn, today: date) -> Task:
    if data.start_date < today:
        raise AppError(422, "The start date can't be in the past")
    validate_schedule(data.recurrence_type, data.start_date, data.end_date, data.weekdays)
    if data.project_id is not None:
        scope.team_project(db, ctx.team.id, data.project_id)
    scope.require_members(db, ctx.team.id, set(data.participant_ids) | {data.responsible_id})
    task = Task(
        team_id=ctx.team.id, creator_id=ctx.user.id, name=data.name.strip(),
        description=data.description.strip(), priority=data.priority.value,
        responsible_id=data.responsible_id, recurrence_type=data.recurrence_type.value,
        start_date=data.start_date, end_date=data.end_date, project_id=data.project_id,
        completion_criteria=data.completion_criteria.strip() if data.completion_criteria else None,
        completion_mode=data.completion_mode.value, baseline=data.baseline, target=data.target,
        measurement_unit=data.measurement_unit.strip() if data.measurement_unit else None,
        weekdays=sorted(set(data.weekdays)),
    )
    db.add(task)
    db.flush()
    db.add_all(create_definitions(task.id, data.deliverables))
    db.flush()
    _set_participants(task, set(data.participant_ids))
    ensure_occurrences(db, task, today)
    db.commit()
    return scope.team_task(db, ctx.team.id, task.id)


def update_task(db: Session, ctx: Ctx, task_id, data: TaskIn, today: date) -> Task:
    task = scope.team_task(db, ctx.team.id, task_id)
    if task.creator_id != ctx.user.id:
        raise AppError(403, "Only the task creator can edit this task")
    if "deliverables" in data.model_fields_set:
        raise AppError(422, "Edit deliverables using the task deliverables endpoint")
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
    project_id = (
        data.project_id if "project_id" in data.model_fields_set else task.project_id
    )
    completion_criteria = task.completion_criteria
    if "completion_criteria" in data.model_fields_set:
        completion_criteria = (
            data.completion_criteria.strip() or None
            if data.completion_criteria is not None else None
        )
    completion_mode = (
        data.completion_mode.value if "completion_mode" in data.model_fields_set
        else task.completion_mode
    )
    baseline = data.baseline if "baseline" in data.model_fields_set else task.baseline
    target = data.target if "target" in data.model_fields_set else task.target
    measurement_unit = task.measurement_unit
    if "measurement_unit" in data.model_fields_set:
        measurement_unit = data.measurement_unit.strip() or None if data.measurement_unit else None
    if project_id is not None:
        scope.team_project(db, ctx.team.id, project_id)
    scope.require_members(db, ctx.team.id, set(data.participant_ids) | {data.responsible_id})
    if (changed and task.recurrence_type == Recurrence.ONE_TIME
            and data.recurrence_type == Recurrence.ONE_TIME and start != task.start_date):
        move_one_time(db, task, start)
    task.name, task.description = data.name.strip(), data.description.strip()
    task.priority, task.responsible_id = data.priority.value, data.responsible_id
    task.project_id = project_id
    task.completion_criteria = completion_criteria
    task.completion_mode = completion_mode
    task.baseline, task.target = baseline, target
    task.measurement_unit = measurement_unit
    task.recurrence_type, task.start_date = data.recurrence_type.value, start
    task.end_date, task.weekdays = data.end_date, weekdays
    remove_obsolete_future_occurrences(db, task, today)
    _set_participants(task, set(data.participant_ids))
    db.flush()
    ensure_occurrences(db, task, today)
    db.commit()
    return scope.team_task(db, ctx.team.id, task.id)
