import uuid
from datetime import date
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..models import Artifact, Comment, Occurrence, OccurrenceEvent, Project, TaskDeliverable, User
from ..rules import Action, CompletionMode, allowed, display_status, state_of
from .deliverable_submissions import required_missing
from .deliverable_views import occurrence_deliverables_out
from .read_helpers import count_by_occurrence

Row = dict[str, Any]

def user_out(u: User) -> Row:
    return {"id": u.id, "name": u.name, "email": u.email}


def _who(people: dict[uuid.UUID, User], user_id: uuid.UUID | None) -> Row | None:
    user = people.get(user_id) if user_id else None
    return user_out(user) if user else None


def members(db: Session, team_id: uuid.UUID) -> list[Row]:
    return [user_out(u) for u in scope.team_users(db, team_id)]
def task_detail(db: Session, ctx: Ctx, task_id: uuid.UUID, today: date) -> Row:
    t = scope.team_task(db, ctx.team.id, task_id)
    cur = db.scalar(select(Occurrence.id).where(
        Occurrence.task_id == t.id, Occurrence.scheduled_date <= today
    ).order_by(Occurrence.scheduled_date.desc()).limit(1))
    project = db.get(Project, t.project_id) if t.project_id else None
    deliverables = db.scalars(
        select(TaskDeliverable)
        .where(TaskDeliverable.task_id == t.id, TaskDeliverable.is_archived.is_(False))
        .order_by(TaskDeliverable.position, TaskDeliverable.id)
    )
    return {
        "id": t.id, "name": t.name, "description": t.description,
        "priority": t.priority, "recurrence_type": t.recurrence_type,
        "completion_criteria": t.completion_criteria, "completion_mode": t.completion_mode,
        "baseline": t.baseline, "target": t.target, "measurement_unit": t.measurement_unit,
        "start_date": t.start_date, "end_date": t.end_date, "weekdays": t.weekdays,
        "creator": user_out(t.creator), "responsible": user_out(t.responsible),
        "participants": [user_out(r.user) for r in t.participant_rows],
        "deliverables": [task_deliverable_out(item) for item in deliverables],
        "project": {"id": project.id, "name": project.name} if project else None,
        "current_occurrence_id": cur, "can_edit": t.creator_id == ctx.user.id,
    }
def history(db: Session, ctx: Ctx, task_id: uuid.UUID, today: date, limit: int,
            before: date | None = None) -> list[Row]:
    scope.team_task(db, ctx.team.id, task_id)
    cond = [Occurrence.task_id == task_id, Occurrence.scheduled_date <= today]
    if before:
        cond.append(Occurrence.scheduled_date < before)
    rows = list(db.scalars(select(Occurrence).where(and_(*cond))
                           .order_by(Occurrence.scheduled_date.desc()).limit(limit)))
    ids = [o.id for o in rows]
    files = count_by_occurrence(db, Artifact, ids)
    notes = count_by_occurrence(db, Comment, ids)
    return [{"id": o.id, "scheduled_date": o.scheduled_date,
             "status": display_status(o.work_status, o.approval_status).value,
             "file_count": files.get(o.id, 0), "comment_count": notes.get(o.id, 0)}
            for o in rows]


def occurrence_detail(db: Session, ctx: Ctx, occurrence_id: uuid.UUID) -> Row:
    o, task = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    people = {u.id: u for u in scope.team_users(db, ctx.team.id)}
    arts = list(db.scalars(select(Artifact).where(Artifact.occurrence_id == o.id)
                           .order_by(Artifact.created_at)))
    notes = list(db.scalars(select(Comment).where(Comment.occurrence_id == o.id)
                            .order_by(Comment.created_at)))
    events = list(db.scalars(select(OccurrenceEvent).where(OccurrenceEvent.occurrence_id == o.id)
                             .order_by(OccurrenceEvent.created_at)))
    state = state_of(o.work_status, o.approval_status)
    is_creator = task.creator_id == ctx.user.id
    completion_mode = CompletionMode(task.completion_mode)
    deliverables = occurrence_deliverables_out(db, o.id, people)
    missing = required_missing(db, o.id)
    return {
        "id": o.id, "task_id": o.task_id, "scheduled_date": o.scheduled_date,
        "work_status": o.work_status, "approval_status": o.approval_status,
        "status": display_status(o.work_status, o.approval_status).value,
        "completed_by": _who(people, o.completed_by), "completed_at": o.completed_at,
        "approved_by": _who(people, o.approved_by), "approved_at": o.approved_at,
        "completion_mode": completion_mode.value,
        "completion_criteria": task.completion_criteria,
        "deliverables": deliverables,
        "missing_required_deliverable_ids": [item.id for item in missing],
        "can_complete": allowed(Action.COMPLETE, state, is_creator, completion_mode) and not missing,
        "can_review": allowed(Action.APPROVE, state, is_creator),
        "creator": user_out(task.creator),
        "artifacts": [{"id": a.id, "file_name": a.file_name, "file_type": a.file_type, "size": a.size,
                       "uploaded_by": _who(people, a.uploaded_by), "created_at": a.created_at} for a in arts],
        "comments": [{"id": c.id, "author": _who(people, c.author_id), "content": c.content,
                      "created_at": c.created_at} for c in notes],
        "events": [{"id": e.id, "type": e.type, "note": e.note, "actor": _who(people, e.actor_id),
                    "created_at": e.created_at} for e in events],
    }


def task_deliverable_out(item: TaskDeliverable) -> Row:
    return {
        "id": item.id, "title": item.title, "description": item.description,
        "content_type": item.content_type, "is_required": item.is_required,
        "position": item.position,
    }
