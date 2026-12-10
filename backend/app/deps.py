from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .db import get_db
from .errors import AppError
from .models import Team, User
from .scope import team_for_user
from .security import COOKIE, read_session


@dataclass
class Ctx:
    """The signed-in user and their team."""

    user: User
    team: Team


def require_xhr(request: Request) -> None:
    """Light CSRF guard: changing requests must come from our own app."""
    changing = request.method not in ("GET", "HEAD", "OPTIONS")
    if changing and request.headers.get("x-requested-with") != "tt":
        raise AppError(403, "Missing request header")


def current_ctx(request: Request, db: Session = Depends(get_db)) -> Ctx:
    user_id = read_session(request.cookies.get(COOKIE))
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise AppError(401, "Please sign in")
    team = team_for_user(db, user.id)
    if not team:
        raise AppError(403, "You are not on a team")
    return Ctx(user=user, team=team)
