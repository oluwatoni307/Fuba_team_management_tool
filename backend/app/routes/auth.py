from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import Ctx, current_ctx
from ..policy import SESSION_DAYS
from ..schemas import AcceptIn, InviteIn, LoginIn, ProfileIn
from ..security import COOKIE, make_session
from ..services import auth as svc
from ..services.occurrences import team_today
from ..services.views import members, user_out

router = APIRouter(prefix="/api", tags=["auth"])


def _set_cookie(response: Response, user_id) -> None:
    response.set_cookie(
        COOKIE, make_session(user_id), max_age=SESSION_DAYS * 86400, httponly=True,
        samesite="lax", secure=get_settings().cookie_secure, path="/")


def _me(ctx: Ctx) -> dict:
    return {**user_out(ctx.user), "team": {"id": ctx.team.id, "name": ctx.team.name,
            "timezone": ctx.team.timezone},
            "today": team_today(ctx.team),
            "is_team_creator": ctx.team.creator_id == ctx.user.id}


@router.post("/auth/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = svc.login(db, body.email, body.password)
    _set_cookie(response, user.id)
    return {"ok": True}


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/invites/{token}")
def invite_info(token: str, db: Session = Depends(get_db)):
    return svc.invite_info(db, token)


@router.post("/invites/accept")
def accept(body: AcceptIn, response: Response, db: Session = Depends(get_db)):
    user = svc.accept_invite(db, body.token, body.name, body.password)
    _set_cookie(response, user.id)
    return {"ok": True}


@router.post("/invites")
def invite(body: InviteIn, ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    return {"token": svc.create_invite(db, ctx, body.email)}


@router.get("/me")
def me(ctx: Ctx = Depends(current_ctx)):
    return _me(ctx)


@router.patch("/me")
def update_me(body: ProfileIn, ctx: Ctx = Depends(current_ctx),
              db: Session = Depends(get_db)):
    ctx.user.name = body.name.strip()
    db.add(ctx.user)
    db.commit()
    return _me(ctx)


@router.get("/members")
def team_members(ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    return members(db, ctx.team.id)
