"""Project operations, scoped to the current team."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Project, Task
from ..schemas import ProjectIn


def _out(db: Session, ctx: Ctx, project: Project, task_count: int | None = None) -> dict:
    if task_count is None:
        task_count = db.scalar(
            select(func.count()).select_from(Task).where(Task.project_id == project.id)
        )
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "created_by": project.created_by,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "task_count": task_count or 0,
        "can_edit": project.created_by == ctx.user.id,
    }


def list_projects(db: Session, ctx: Ctx) -> list[dict]:
    projects = list(db.scalars(scope.projects_query(ctx.team.id).order_by(Project.name)))
    counts = dict(
        db.execute(
            select(Task.project_id, func.count())
            .where(Task.project_id.in_([p.id for p in projects]))
            .group_by(Task.project_id)
        )
    ) if projects else {}
    return [_out(db, ctx, p, counts.get(p.id, 0)) for p in projects]


def get_project(db: Session, ctx: Ctx, project_id: uuid.UUID) -> dict:
    return _out(db, ctx, scope.team_project(db, ctx.team.id, project_id))


def create_project(db: Session, ctx: Ctx, data: ProjectIn) -> dict:
    name = data.name.strip()
    if not name:
        raise AppError(422, "Project name can't be empty")
    project = Project(
        team_id=ctx.team.id, created_by=ctx.user.id, name=name,
        description=data.description.strip(),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _out(db, ctx, project)


def update_project(
    db: Session, ctx: Ctx, project_id: uuid.UUID, data: ProjectIn
) -> dict:
    project = scope.team_project(db, ctx.team.id, project_id)
    if project.created_by != ctx.user.id:
        raise AppError(403, "Only the project creator can edit this project")
    name = data.name.strip()
    if not name:
        raise AppError(422, "Project name can't be empty")
    project.name, project.description = name, data.description.strip()
    db.commit()
    return _out(db, ctx, project)


def delete_project(db: Session, ctx: Ctx, project_id: uuid.UUID) -> None:
    project = scope.team_project(db, ctx.team.id, project_id)
    if project.created_by != ctx.user.id:
        raise AppError(403, "Only the project creator can delete this project")
    if db.scalar(select(func.count()).select_from(Task).where(Task.project_id == project.id)):
        raise AppError(409, "Reassign or unassign this project's tasks before deleting it")
    db.delete(project)
    db.commit()
