import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..policy import USER_NAME_MAX
from .base import Base, IdMixin


class User(IdMixin, Base):
    __tablename__ = "user"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(USER_NAME_MAX))
    password_hash: Mapped[str] = mapped_column(String(255))


class Team(IdMixin, Base):
    __tablename__ = "team"
    name: Mapped[str] = mapped_column(String(120))
    timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos")
    creator_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))


class Membership(IdMixin, Base):
    __tablename__ = "membership"
    __table_args__ = (UniqueConstraint("team_id", "user_id"),)
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("team.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))


class Invite(IdMixin, Base):
    __tablename__ = "invite"
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("team.id"))
    email: Mapped[str] = mapped_column(String(254))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
