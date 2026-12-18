"""Occurrence creation and the status changes. The rules themselves live in rules.py."""

import logging
import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Comment, Occurrence, OccurrenceEvent, Task, Team
from ..rules import TRANSITIONS, Action, CompletionMode, require, state_of
from .deliverable_snapshots import snapshot_deliverables
from .deliverable_submissions import required_missing
from .recurrence import due_dates

log = logging.getLogger("tasks")


def team_today(team: Team, now: datetime | None = None) -> date:
    """Today's date in the team's timezone."""
    now = now or datetime.now(UTC)
    return now.astimezone(ZoneInfo(team.timezone)).date()


def ensure_occurrences(db: Session, task: Task, today: date) -> int:
    """Create every missing occurrence. Safe to run twice, even at the same moment."""
    dates = due_dates(
        task.recurrence_type, task.start_date, task.end_date, task.weekdays, today
    )
    if not dates:
        return 0
    stmt = (
        insert(Occurrence)
        .values([{"task_id": task.id, "scheduled_date": d} for d in dates])
        .on_conflict_do_nothing(index_elements=["task_id", "scheduled_date"])
        .returning(Occurrence.id, Occurrence.task_id)
    )
    created = db.execute(stmt).all()
    snapshot_deliverables(db, [(row.id, row.task_id) for row in created])
    return len(created)


def run_scheduler(
    db: Session,
    now: datetime | None = None,
    team_id: uuid.UUID | None = None,
    team: Team | None = None,
) -> int:
    """Generate due occurrences for every task of every team, or of one team."""
    created = 0
    if team is not None:
        team_list = [team]
    else:
        stmt = select(Team) if team_id is None else select(Team).where(Team.id == team_id)
        team_list = list(db.scalars(stmt))
    for t in team_list:
        today = team_today(t, now)
        values = [
            {"task_id": task.id, "scheduled_date": d}
            for task in db.scalars(scope.tasks_query(t.id))
            for d in due_dates(
                task.recurrence_type, task.start_date, task.end_date, task.weekdays, today
            )
        ]
        if not values:
            continue
        ins = (
            insert(Occurrence)
            .values(values)
            .on_conflict_do_nothing(index_elements=["task_id", "scheduled_date"])
            .returning(Occurrence.id, Occurrence.task_id)
        )
        inserted = db.execute(ins).all()
        snapshot_deliverables(db, [(row.id, row.task_id) for row in inserted])
        n = len(inserted)
        if n:
            created += n
            db.commit()
    return created


def transition(
    db: Session, ctx: Ctx, occurrence_id, action: Action, note: str = ""
) -> Occurrence:
    """Apply one status change. The row is locked, so two people can't both win."""
    occ, task = scope.team_occurrence(db, ctx.team.id, occurrence_id, lock=True)
    t = require(action, state_of(occ.work_status, occ.approval_status),
                task.creator_id == ctx.user.id, CompletionMode(task.completion_mode))
    if action is Action.COMPLETE:
        missing = required_missing(db, occ.id)
        if missing:
            titles = ", ".join(item.title for item in missing)
            raise AppError(422, f"Submit all required deliverables before completing: {titles}")
    note = note.strip()
    if action is Action.REJECT and not note:
        raise AppError(422, "Please say what needs to change")
    occ.work_status, occ.approval_status = t.target[0].value, t.target[1].value
    now = datetime.now(UTC)
    if action is Action.COMPLETE:
        occ.completed_by, occ.completed_at = ctx.user.id, now
    elif action is Action.APPROVE:
        occ.approved_by, occ.approved_at = ctx.user.id, now
    else:
        occ.completed_by = occ.completed_at = None
        db.add(Comment(occurrence_id=occ.id, author_id=ctx.user.id,
                       content=f"Changes requested: {note}"))
    db.add(OccurrenceEvent(occurrence_id=occ.id, actor_id=ctx.user.id,
                           type=t.event.value, note=note))
    db.commit()
    log.info("occurrence %s: %s by %s", occ.id, action.value, ctx.user.id)
    return occ


assert set(TRANSITIONS) == set(Action)  # every action has a rule
