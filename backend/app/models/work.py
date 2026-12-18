import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..policy import FILE_NAME_MAX, MEASUREMENT_UNIT_MAX, TASK_NAME_MAX
from ..rules import VALID_STATES, CompletionMode, EventType, Priority, Recurrence
from .base import Base, IdMixin, check_in
from .people import User


class Task(IdMixin, Base):
    __tablename__ = "task"
    __table_args__ = (
        CheckConstraint(check_in("priority", Priority), name="priority"),
        CheckConstraint(check_in("recurrence_type", Recurrence), name="recurrence_type"),
        CheckConstraint(check_in("completion_mode", CompletionMode), name="completion_mode"),
        ForeignKeyConstraint(
            ["team_id", "project_id"],
            ["project.team_id", "project.id"],
            ondelete="RESTRICT",
        ),
    )
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("team.id"), index=True)
    project_id: Mapped[uuid.UUID | None] = mapped_column(index=True, nullable=True)
    completion_criteria: Mapped[str | None] = mapped_column(Text, nullable=True)
    completion_mode: Mapped[str] = mapped_column(
        String(20), default=CompletionMode.REVIEW_REQUIRED.value,
        server_default=CompletionMode.REVIEW_REQUIRED.value,
    )
    baseline: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    target: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    measurement_unit: Mapped[str | None] = mapped_column(String(MEASUREMENT_UNIT_MAX), nullable=True)
    name: Mapped[str] = mapped_column(String(TASK_NAME_MAX))
    description: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String(10))
    responsible_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    creator_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    recurrence_type: Mapped[str] = mapped_column(String(12))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    weekdays: Mapped[list[int]] = mapped_column(
        ARRAY(SmallInteger), default=list, server_default="{}"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    responsible: Mapped[User] = relationship(foreign_keys=[responsible_id])
    creator: Mapped[User] = relationship(foreign_keys=[creator_id])
    participant_rows: Mapped[list["TaskParticipant"]] = relationship(
        cascade="all, delete-orphan"
    )


class TaskParticipant(IdMixin, Base):
    __tablename__ = "task_participant"
    __table_args__ = (UniqueConstraint("task_id", "user_id"),)
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("task.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    user: Mapped[User] = relationship()


_PAIRS = ", ".join(f"('{w.value}', '{a.value}')" for w, a in sorted(VALID_STATES))
_STATE_SQL = f"(work_status, approval_status) in ({_PAIRS})"


class Occurrence(IdMixin, Base):
    __tablename__ = "occurrence"
    __table_args__ = (
        UniqueConstraint("task_id", "scheduled_date"),
        CheckConstraint(_STATE_SQL, name="state"),  # only legal (work, approval) pairs
    )
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("task.id"))
    scheduled_date: Mapped[date] = mapped_column(Date)
    work_status: Mapped[str] = mapped_column(String(10), default="pending")
    approval_status: Mapped[str] = mapped_column(String(14), default="not_applicable")
    completed_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id"), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    task: Mapped[Task] = relationship()


class OccurrenceEvent(IdMixin, Base):
    __tablename__ = "occurrence_event"
    __table_args__ = (CheckConstraint(check_in("type", EventType), name="type"),)
    occurrence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("occurrence.id"), index=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    type: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(Text, default="")


class Artifact(IdMixin, Base):
    __tablename__ = "artifact"
    __table_args__ = (UniqueConstraint("occurrence_id", "id"),)
    occurrence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("occurrence.id"), index=True
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    file_name: Mapped[str] = mapped_column(String(FILE_NAME_MAX))
    file_type: Mapped[str] = mapped_column(String(120))
    size: Mapped[int] = mapped_column(BigInteger)
    storage_key: Mapped[str] = mapped_column(String(300), unique=True)


class Comment(IdMixin, Base):
    __tablename__ = "comment"
    occurrence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("occurrence.id"), index=True
    )
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    content: Mapped[str] = mapped_column(Text)
