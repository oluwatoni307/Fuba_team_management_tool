import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import Ctx, current_ctx
from ..schemas import ProjectIn
from ..services import projects

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("")
def list_projects(ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    return projects.list_projects(db, ctx)


@router.post("", status_code=201)
def create_project(body: ProjectIn, ctx: Ctx = Depends(current_ctx),
                   db: Session = Depends(get_db)):
    return projects.create_project(db, ctx, body)


@router.get("/{project_id}")
def get_project(project_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
                db: Session = Depends(get_db)):
    return projects.get_project(db, ctx, project_id)


@router.put("/{project_id}")
def update_project(project_id: uuid.UUID, body: ProjectIn,
                   ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    return projects.update_project(db, ctx, project_id, body)


@router.delete("/{project_id}")
def delete_project(project_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
                   db: Session = Depends(get_db)):
    projects.delete_project(db, ctx, project_id)
    return {"ok": True}
