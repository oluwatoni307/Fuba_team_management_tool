"""Queries and serialization for the shared task register."""

import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import scope
from ..deps import Ctx
from ..models import Artifact, Comment, Occurrence, Project, Task
from ..rules import Approval, Status, display_status
from .read_helpers import count_by_occurrence

Row = dict[str, Any]
ORDER = {
    Status.AWAITING: 0, Status.REJECTED: 1, Status.PENDING: 2,
    Status.UPCOMING: 3, Status.APPROVED: 4, Status.COMPLETED: 5,
}


def _task_counts(db: Session, task_ids: list[uuid.UUID], today: date) -> tuple[dict, dict]:
    rows = db.execute(
        select(
            Occurrence.task_id,
            func.count(Occurrence.id).filter(
                Occurrence.scheduled_date <= today,
                or_(
                    Occurrence.work_status != "completed",
                    Occurrence.approval_status == Approval.AWAITING.value,
                ),
            ),
            func.count(Occurrence.id).filter(
                Occurrence.approval_status == Approval.AWAITING.value,
            ),
        )
        .where(Occurrence.task_id.in_(task_ids))
        .group_by(Occurrence.task_id)
    ).all()
    return {r[0]: r[1] for r in rows}, {r[0]: r[2] for r in rows}


def list_cards(
    db: Session,
    ctx: Ctx,
    today: date,
    q: str = "",
    status: str = "",
    responsible_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
) -> list[Row]:
    stmt = scope.tasks_query(ctx.team.id).options(
        joinedload(Task.responsible), selectinload(Task.participant_rows)
    )
    if q.strip():
        safe = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(Task.name.ilike(f"%{safe}%", escape="\\"))
    if responsible_id:
        stmt = stmt.where(Task.responsible_id == responsible_id)
    if project_id:
        stmt = stmt.where(Task.project_id == project_id)
    tasks = list(db.scalars(stmt))
    ids = [task.id for task in tasks]
    if not ids:
        return []
    current = {
        occurrence.task_id: occurrence
        for occurrence in db.scalars(
            select(Occurrence)
            .where(Occurrence.task_id.in_(ids), Occurrence.scheduled_date <= today)
            .ext(distinct_on(Occurrence.task_id))
            .order_by(Occurrence.task_id, Occurrence.scheduled_date.desc())
        )
    }
    open_n, wait_n = _task_counts(db, ids, today)
    current_ids = [occurrence.id for occurrence in current.values()]
    files = count_by_occurrence(db, Artifact, current_ids) if current_ids else {}
    notes = count_by_occurrence(db, Comment, current_ids) if current_ids else {}
    project_ids = {task.project_id for task in tasks if task.project_id}
    projects = {
        project.id: {"id": project.id, "name": project.name}
        for project in db.scalars(select(Project).where(Project.id.in_(project_ids)))
    } if project_ids else {}
    cards: list[Row] = []
    for task in tasks:
        occurrence = current.get(task.id)
        state = display_status(occurrence.work_status, occurrence.approval_status) if occurrence else Status.UPCOMING
        if status and state != status:
            continue
        older = open_n.get(task.id, 0) - (
            1 if occurrence and (
                occurrence.work_status != "completed"
                or occurrence.approval_status == Approval.AWAITING.value
            ) else 0
        )
        people = {row.user_id for row in task.participant_rows} | {task.responsible_id}
        cards.append({
            "id": task.id, "name": task.name, "description": task.description,
            "priority": task.priority, "recurrence_type": task.recurrence_type,
            "start_date": task.start_date, "end_date": task.end_date, "weekdays": task.weekdays,
            "creator_id": task.creator_id, "responsible": {
                "id": task.responsible.id, "name": task.responsible.name,
                "email": task.responsible.email,
            },
            "project": projects.get(task.project_id), "people_count": len(people),
            "status": state.value, "current_date": occurrence.scheduled_date if occurrence else None,
            "file_count": files.get(occurrence.id, 0) if occurrence else 0,
            "comment_count": notes.get(occurrence.id, 0) if occurrence else 0,
            "older_open": older, "awaiting_count": wait_n.get(task.id, 0),
        })
    cards.sort(key=lambda card: (ORDER[Status(card["status"])], card["name"].lower()))
    return cards
