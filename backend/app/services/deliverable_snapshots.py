import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import OccurrenceDeliverable, TaskDeliverable


def snapshot_deliverables(
    db: Session, occurrences: list[tuple[uuid.UUID, uuid.UUID]]
) -> None:
    if not occurrences:
        return
    task_ids = {task_id for _, task_id in occurrences}
    definitions = list(
        db.scalars(
            select(TaskDeliverable)
            .where(
                TaskDeliverable.task_id.in_(task_ids),
                TaskDeliverable.is_archived.is_(False),
            )
            .order_by(TaskDeliverable.task_id, TaskDeliverable.position, TaskDeliverable.id)
        )
    )
    by_task: dict[uuid.UUID, list[TaskDeliverable]] = {}
    for definition in definitions:
        by_task.setdefault(definition.task_id, []).append(definition)
    db.add_all(
        OccurrenceDeliverable(
            occurrence_id=occurrence_id,
            source_deliverable_id=definition.id,
            title=definition.title,
            description=definition.description,
            content_type=definition.content_type,
            is_required=definition.is_required,
            position=definition.position,
        )
        for occurrence_id, task_id in occurrences
        for definition in by_task.get(task_id, [])
    )
