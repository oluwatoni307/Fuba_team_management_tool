import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from ..policy import DELIVERABLE_TITLE_MAX
from ..rules import DeliverableContentType
from .base import Base, IdMixin, check_in


class TaskDeliverable(IdMixin, Base):
    __tablename__ = "task_deliverable"
    __table_args__ = (
        CheckConstraint(check_in("content_type", DeliverableContentType), name="content_type"),
    )
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(DELIVERABLE_TITLE_MAX))
    description: Mapped[str] = mapped_column(Text, default="")
    content_type: Mapped[str] = mapped_column(String(10))
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    position: Mapped[int] = mapped_column(Integer)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class OccurrenceDeliverable(IdMixin, Base):
    __tablename__ = "occurrence_deliverable"
    __table_args__ = (
        CheckConstraint(check_in("content_type", DeliverableContentType), name="content_type"),
        UniqueConstraint("occurrence_id", "id"),
        Index(
            "uq_occurrence_deliverable_source",
            "occurrence_id",
            "source_deliverable_id",
            unique=True,
            postgresql_where=text("source_deliverable_id is not null"),
        ),
    )
    occurrence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("occurrence.id", ondelete="CASCADE"), index=True
    )
    source_deliverable_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("task_deliverable.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(DELIVERABLE_TITLE_MAX))
    description: Mapped[str] = mapped_column(Text, default="")
    content_type: Mapped[str] = mapped_column(String(10))
    is_required: Mapped[bool] = mapped_column(Boolean)
    position: Mapped[int] = mapped_column(Integer)


class DeliverableSubmission(IdMixin, Base):
    __tablename__ = "deliverable_submission"
    __table_args__ = (
        CheckConstraint(
            "(text_content is not null)::int + (url is not null)::int + (artifact_id is not null)::int = 1",
            name="one_content_value",
        ),
        UniqueConstraint("occurrence_id", "occurrence_deliverable_id"),
        ForeignKeyConstraint(
            ["occurrence_id", "occurrence_deliverable_id"],
            ["occurrence_deliverable.occurrence_id", "occurrence_deliverable.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["occurrence_id", "artifact_id"],
            ["artifact.occurrence_id", "artifact.id"],
        ),
    )
    occurrence_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("occurrence.id"), index=True)
    occurrence_deliverable_id: Mapped[uuid.UUID] = mapped_column()
    submitted_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
