import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import Ctx, current_ctx
from ..policy import HISTORY_PAGE, HISTORY_PAGE_MAX
from ..rules import Action
from ..schemas import CommentIn, RejectIn, TaskIn
from ..services import comments, occurrences, tasks, views
from ..services.occurrences import team_today

router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/tasks")
def list_tasks(q: str = "", status: str = "", responsible_id: uuid.UUID | None = None,
               ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    if get_settings().lazy_schedule:  # no background loop here (serverless): catch up on open
        occurrences.run_scheduler(db, team_id=ctx.team.id)
    return views.list_cards(db, ctx, team_today(ctx.team), q, status, responsible_id)


@router.post("/tasks", status_code=201)
def create_task(body: TaskIn, ctx: Ctx = Depends(current_ctx),
                db: Session = Depends(get_db)):
    task = tasks.create_task(db, ctx, body, team_today(ctx.team))
    return views.task_detail(db, ctx, task.id, team_today(ctx.team))


@router.get("/tasks/{task_id}")
def get_task(task_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
             db: Session = Depends(get_db)):
    return views.task_detail(db, ctx, task_id, team_today(ctx.team))


@router.put("/tasks/{task_id}")
def update_task(task_id: uuid.UUID, body: TaskIn, ctx: Ctx = Depends(current_ctx),
                db: Session = Depends(get_db)):
    today = team_today(ctx.team)
    tasks.update_task(db, ctx, task_id, body, today)
    return views.task_detail(db, ctx, task_id, today)


@router.get("/tasks/{task_id}/occurrences")
def task_history(task_id: uuid.UUID, before: date | None = None, limit: int = HISTORY_PAGE,
                 ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    return views.history(db, ctx, task_id, team_today(ctx.team),
                         min(max(limit, 1), HISTORY_PAGE_MAX), before)


@router.get("/occurrences/{occ_id}")
def get_occurrence(occ_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
                   db: Session = Depends(get_db)):
    return views.occurrence_detail(db, ctx, occ_id)


@router.post("/occurrences/{occ_id}/complete")
def complete(occ_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
             db: Session = Depends(get_db)):
    occurrences.transition(db, ctx, occ_id, Action.COMPLETE)
    return views.occurrence_detail(db, ctx, occ_id)


@router.post("/occurrences/{occ_id}/approve")
def approve(occ_id: uuid.UUID, ctx: Ctx = Depends(current_ctx),
            db: Session = Depends(get_db)):
    occurrences.transition(db, ctx, occ_id, Action.APPROVE)
    return views.occurrence_detail(db, ctx, occ_id)


@router.post("/occurrences/{occ_id}/reject")
def reject(occ_id: uuid.UUID, body: RejectIn, ctx: Ctx = Depends(current_ctx),
           db: Session = Depends(get_db)):
    occurrences.transition(db, ctx, occ_id, Action.REJECT, body.note)
    return views.occurrence_detail(db, ctx, occ_id)


@router.post("/occurrences/{occ_id}/comments", status_code=201)
def add_comment(occ_id: uuid.UUID, body: CommentIn, ctx: Ctx = Depends(current_ctx),
                db: Session = Depends(get_db)):
    return comments.add_comment(db, ctx, occ_id, body.content)
