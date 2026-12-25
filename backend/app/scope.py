"""The one place that keeps every lookup inside the signed-in user's team.

Any id that arrives from outside is fetched through these functions. A thing
that belongs to another team looks exactly like a thing that does not exist.
A test walks every route to confirm this (tests/test_tenancy.py).
"""

import uuid
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from .errors import NOT_FOUND, AppError
from .models import Artifact, Asset, Membership, Occurrence, Project, Task, TaskParticipant, Team, User


def team_for_user(db: Session, user_id: uuid.UUID) -> Team | None:
    return db.scalar(
        select(Team)
        .join(Membership, Membership.team_id == Team.id)
        .where(Membership.user_id == user_id)
        .order_by(Membership.created_at)
    )


def tasks_query(team_id: uuid.UUID) -> Select[Any]:
    """All tasks of one team. Lists build on this."""
    return select(Task).where(Task.team_id == team_id)


def projects_query(team_id: uuid.UUID) -> Select[Any]:
    return select(Project).where(Project.team_id == team_id)


def assets_query(team_id: uuid.UUID) -> Select[Any]:
    return select(Asset).where(Asset.team_id == team_id)


def team_asset(db: Session, team_id: uuid.UUID, asset_id: uuid.UUID) -> Asset:
    asset = db.scalar(assets_query(team_id).where(Asset.id == asset_id))
    if not asset:
        raise AppError(404, NOT_FOUND)
    return asset


def team_project(db: Session, team_id: uuid.UUID, project_id: uuid.UUID) -> Project:
    project = db.scalar(projects_query(team_id).where(Project.id == project_id))
    if not project:
        raise AppError(404, NOT_FOUND)
    return project


def team_task(db: Session, team_id: uuid.UUID, task_id: uuid.UUID) -> Task:
    task = db.scalar(
        tasks_query(team_id)
        .where(Task.id == task_id)
        .options(selectinload(Task.participant_rows).selectinload(TaskParticipant.user))
    )
    if not task:
        raise AppError(404, NOT_FOUND)
    return task


def team_occurrence(
    db: Session, team_id: uuid.UUID, occurrence_id: uuid.UUID, lock: bool = False
) -> tuple[Occurrence, Task]:
    """Fetch an occurrence with its task. `lock` holds the row until commit."""
    stmt = (
        select(Occurrence, Task)
        .join(Task, Task.id == Occurrence.task_id)
        .where(Occurrence.id == occurrence_id, Task.team_id == team_id)
    )
    if lock:
        stmt = stmt.with_for_update(of=Occurrence)
    row = db.execute(stmt).first()
    if not row:
        raise AppError(404, NOT_FOUND)
    return row[0], row[1]


def team_artifact(db: Session, team_id: uuid.UUID, artifact_id: uuid.UUID) -> Artifact:
    art = db.scalar(
        select(Artifact)
        .join(Occurrence, Occurrence.id == Artifact.occurrence_id)
        .join(Task, Task.id == Occurrence.task_id)
        .where(Artifact.id == artifact_id, Task.team_id == team_id)
    )
    if not art:
        raise AppError(404, NOT_FOUND)
    return art


def team_users(db: Session, team_id: uuid.UUID) -> list[User]:
    rows = db.scalars(
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.team_id == team_id)
        .order_by(User.name)
    )
    return list(rows)


def require_members(db: Session, team_id: uuid.UUID, ids: set[uuid.UUID]) -> None:
    found = {u.id for u in team_users(db, team_id)} & ids
    if found != ids:
        raise AppError(422, "Everyone on a task must be on your team")
