from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import Ctx
from ..errors import AppError
from ..models import Invite, Membership, Team, User
from ..policy import INVITE_DAYS, MIN_PASSWORD
from ..security import check_password, hash_password, hash_token, new_invite_token

_DUMMY_HASH = hash_password("not-a-real-password")


def _email(value: str) -> str:
    return value.strip().lower()


def bootstrap_team(
    db: Session, team_name: str, tz: str, name: str, email: str, password: str
) -> Team:
    """Create a team and its first member (used by the command line)."""
    _check_password(password)
    user = User(email=_email(email), name=name, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    team = Team(name=team_name, timezone=tz, creator_id=user.id)
    db.add(team)
    db.flush()
    db.add(Membership(team_id=team.id, user_id=user.id))
    db.commit()
    return team


def login(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == _email(email)))
    # Same work and same message whether or not the email exists.
    ok = check_password(user.password_hash if user else _DUMMY_HASH, password)
    if not user or not ok:
        raise AppError(401, "Wrong email or password")
    return user


def create_invite(db: Session, ctx: Ctx, email: str) -> str:
    if ctx.team.creator_id != ctx.user.id:
        raise AppError(403, "Only the team creator can invite people")
    email = _email(email)
    if db.scalar(select(User.id).where(User.email == email)):
        raise AppError(409, "That email already has an account")
    token, token_hash = new_invite_token()
    db.add(
        Invite(
            team_id=ctx.team.id,
            email=email,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=INVITE_DAYS),
        )
    )
    db.commit()
    return token


def _open_invite(db: Session, token: str) -> Invite:
    inv = db.scalar(select(Invite).where(Invite.token_hash == hash_token(token)))
    if not inv or inv.used_at or inv.expires_at < datetime.now(UTC):
        raise AppError(404, "This invite link is not valid")
    return inv


def invite_info(db: Session, token: str) -> dict:
    inv = _open_invite(db, token)
    team = db.get(Team, inv.team_id)
    if not team:
        raise AppError(404, "This invite link is not valid")
    return {"email": inv.email, "team": team.name}


def accept_invite(db: Session, token: str, name: str, password: str) -> User:
    inv = _open_invite(db, token)
    _check_password(password)
    if db.scalar(select(User.id).where(User.email == inv.email)):
        raise AppError(409, "That email already has an account")
    user = User(email=inv.email, name=name.strip(), password_hash=hash_password(password))
    db.add(user)
    db.flush()
    db.add(Membership(team_id=inv.team_id, user_id=user.id))
    inv.used_at = datetime.now(UTC)
    db.commit()
    return user


def _check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise AppError(422, f"Password needs at least {MIN_PASSWORD} characters")
