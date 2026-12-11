"""The read side: dashboard cards, task details, history and occurrence details."""

import uuid
from datetime import date
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import scope
from ..deps import Ctx
from ..models import Artifact, Comment, Occurrence, OccurrenceEvent, Task, User
from ..rules import Action, Approval, Status, allowed, display_status, state_of

Row = dict[str, Any]
ORDER = {Status.AWAITING: 0, Status.REJECTED: 1, Status.PENDING: 2,
         Status.UPCOMING: 3, Status.APPROVED: 4}


def user_out(u: User) -> Row:
    return {"id": u.id, "name": u.name, "email": u.email}


def _who(people: dict[uuid.UUID, User], user_id: uuid.UUID | None) -> Row | None:
    user = people.get(user_id) if user_id else None
    return user_out(user) if user else None


def members(db: Session, team_id: uuid.UUID) -> list[Row]:
    return [user_out(u) for u in scope.team_users(db, team_id)]


def _count_by(db: Session, model: Any, ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    col = model.occurrence_id
    return dict(db.execute(select(col, func.count()).where(col.in_(ids)).group_by(col)).all())


def _task_counts(
    db: Session, task_ids: list[uuid.UUID], today: date
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, int]]:
    rows = db.execute(
        select(
            Occurrence.task_id,
            func.count(Occurrence.id).filter(
                Occurrence.scheduled_date <= today,
                Occurrence.approval_status != Approval.APPROVED.value,
            ),
            func.count(Occurrence.id).filter(
                Occurrence.approval_status == Approval.AWAITING.value,
            ),
        )
        .where(Occurrence.task_id.in_(task_ids))
        .group_by(Occurrence.task_id)
    ).all()
    return {r[0]: r[1] for r in rows}, {r[0]: r[2] for r in rows}


def list_cards(db: Session, ctx: Ctx, today: date, q: str = "", status: str = "",
               responsible_id: uuid.UUID | None = None) -> list[Row]:
    stmt = scope.tasks_query(ctx.team.id).options(
        joinedload(Task.responsible), selectinload(Task.participant_rows))
    if q.strip():
        safe = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(Task.name.ilike(f"%{safe}%", escape="\\"))
    if responsible_id:
        stmt = stmt.where(Task.responsible_id == responsible_id)
    tasks = list(db.scalars(stmt))
    ids = [t.id for t in tasks]
    if not ids:
        return []
    current = {o.task_id: o for o in db.scalars(
        select(Occurrence).where(Occurrence.task_id.in_(ids), Occurrence.scheduled_date <= today)
        .ext(distinct_on(Occurrence.task_id))
        .order_by(Occurrence.task_id, Occurrence.scheduled_date.desc()))}
    open_n, wait_n = _task_counts(db, ids, today)
    occ_ids = [o.id for o in current.values()]
    files = _count_by(db, Artifact, occ_ids) if occ_ids else {}
    notes = _count_by(db, Comment, occ_ids) if occ_ids else {}
    cards: list[Row] = []
    for t in tasks:
        cur = current.get(t.id)
        st = display_status(cur.work_status, cur.approval_status) if cur else Status.UPCOMING
        if status and st != status:
            continue
        older = open_n.get(t.id, 0) - (1 if cur and cur.approval_status != Approval.APPROVED else 0)
        people = {r.user_id for r in t.participant_rows} | {t.responsible_id}
        cards.append({
            "id": t.id, "name": t.name, "description": t.description,
            "priority": t.priority, "recurrence_type": t.recurrence_type,
            "start_date": t.start_date, "end_date": t.end_date, "weekdays": t.weekdays,
            "creator_id": t.creator_id, "responsible": user_out(t.responsible),
            "people_count": len(people), "status": st.value,
            "current_date": cur.scheduled_date if cur else None,
            "file_count": files.get(cur.id, 0) if cur else 0,
            "comment_count": notes.get(cur.id, 0) if cur else 0,
            "older_open": older, "awaiting_count": wait_n.get(t.id, 0),
        })
    cards.sort(key=lambda c: (ORDER[Status(c["status"])], c["name"].lower()))
    return cards


def task_detail(db: Session, ctx: Ctx, task_id: uuid.UUID, today: date) -> Row:
    t = scope.team_task(db, ctx.team.id, task_id)
    cur = db.scalar(select(Occurrence.id).where(
        Occurrence.task_id == t.id, Occurrence.scheduled_date <= today
    ).order_by(Occurrence.scheduled_date.desc()).limit(1))
    return {
        "id": t.id, "name": t.name, "description": t.description,
        "priority": t.priority, "recurrence_type": t.recurrence_type,
        "start_date": t.start_date, "end_date": t.end_date, "weekdays": t.weekdays,
        "creator": user_out(t.creator), "responsible": user_out(t.responsible),
        "participants": [user_out(r.user) for r in t.participant_rows],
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
    files, notes = _count_by(db, Artifact, ids), _count_by(db, Comment, ids)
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
    return {
        "id": o.id, "task_id": o.task_id, "scheduled_date": o.scheduled_date,
        "work_status": o.work_status, "approval_status": o.approval_status,
        "status": display_status(o.work_status, o.approval_status).value,
        "completed_by": _who(people, o.completed_by), "completed_at": o.completed_at,
        "approved_by": _who(people, o.approved_by), "approved_at": o.approved_at,
        "can_complete": allowed(Action.COMPLETE, state, is_creator),
        "can_review": allowed(Action.APPROVE, state, is_creator),
        "creator": user_out(task.creator),
        "artifacts": [{"id": a.id, "file_name": a.file_name, "file_type": a.file_type,
                       "size": a.size, "uploaded_by": _who(people, a.uploaded_by),
                       "created_at": a.created_at} for a in arts],
        "comments": [{"id": c.id, "author": _who(people, c.author_id),
                      "content": c.content, "created_at": c.created_at} for c in notes],
        "events": [{"id": e.id, "type": e.type, "note": e.note,
                    "actor": _who(people, e.actor_id), "created_at": e.created_at}
                   for e in events],
    }
