"""Task-level expected deliverables and their replacement semantics."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import TaskDeliverable
from ..schemas import TaskDeliverableIn


def create_definitions(task_id: uuid.UUID, items: list[TaskDeliverableIn]) -> list[TaskDeliverable]:
    if any(item.id is not None for item in items):
        raise AppError(422, "New task deliverables cannot include IDs")
    definitions = []
    for position, item in enumerate(items):
        title = item.title.strip()
        if not title:
            raise AppError(422, "Deliverable titles can't be empty")
        definitions.append(TaskDeliverable(
            task_id=task_id, title=title, description=item.description.strip(),
            content_type=item.content_type.value, is_required=item.is_required,
            position=position,
        ))
    return definitions


def replace_definitions(
    db: Session,
    ctx: Ctx,
    task_id: uuid.UUID,
    items: list[TaskDeliverableIn],
) -> list[TaskDeliverable]:
    task = scope.team_task(db, ctx.team.id, task_id)
    if task.creator_id != ctx.user.id:
        raise AppError(403, "Only the task creator can edit deliverables")
    ids = [item.id for item in items if item.id is not None]
    if len(ids) != len(set(ids)):
        raise AppError(422, "A deliverable ID may only appear once")
    active = list(db.scalars(
        select(TaskDeliverable)
        .where(TaskDeliverable.task_id == task.id, TaskDeliverable.is_archived.is_(False))
        .with_for_update()
    ))
    by_id = {definition.id: definition for definition in active}
    if any(item.id is not None and item.id not in by_id for item in items):
        raise AppError(422, "A deliverable ID does not belong to this task or is archived")
    if any(not item.title.strip() for item in items):
        raise AppError(422, "Deliverable titles can't be empty")

    kept = set(ids)
    for definition in active:
        if definition.id not in kept:
            definition.is_archived = True
    result = []
    for position, item in enumerate(items):
        if item.id is None:
            definition = TaskDeliverable(task_id=task.id)
            db.add(definition)
        else:
            definition = by_id[item.id]
        definition.title = item.title.strip()
        definition.description = item.description.strip()
        definition.content_type = item.content_type.value
        definition.is_required = item.is_required
        definition.position = position
        result.append(definition)
    db.flush()
    db.commit()
    return result
