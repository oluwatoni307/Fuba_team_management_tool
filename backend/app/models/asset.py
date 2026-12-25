import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, IdMixin

ASSET_CATEGORIES = ("brand", "template", "sop", "media", "output", "other")
ASSET_STATUSES = ("approved", "archived")

_CAT_SQL = f"category in ({', '.join(repr(c) for c in ASSET_CATEGORIES)})"
_STATUS_SQL = f"status in ({', '.join(repr(s) for s in ASSET_STATUSES)})"


class Asset(IdMixin, Base):
    __tablename__ = "asset"
    __table_args__ = (
        CheckConstraint(_CAT_SQL, name="category"),
        CheckConstraint(_STATUS_SQL, name="status"),
    )
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("team.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(
        String(16), default="approved", server_default="approved"
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    usage_note: Mapped[str] = mapped_column(String(280), default="", server_default="")
    external_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("artifact.id"), nullable=True
    )
    promoted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id"), nullable=True
    )
    replaced_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("asset.id"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
