"""Add task deliverables and immutable occurrence snapshots.

Revision ID: 0004
Revises: 0003
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CONTENT_TYPES = "content_type in ('text', 'url', 'file')"


def upgrade() -> None:
    op.create_table(
        "task_deliverable",
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("content_type", sa.String(length=10), nullable=False),
        sa.Column("is_required", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_archived", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(_CONTENT_TYPES, name=op.f("ck_task_deliverable_content_type")),
        sa.ForeignKeyConstraint(["task_id"], ["task.id"], name=op.f("fk_task_deliverable_task_id_task"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_task_deliverable")),
    )
    op.create_index(op.f("ix_task_deliverable_task_id"), "task_deliverable", ["task_id"], unique=False)
    op.create_table(
        "occurrence_deliverable",
        sa.Column("occurrence_id", sa.Uuid(), nullable=False),
        sa.Column("source_deliverable_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("content_type", sa.String(length=10), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(_CONTENT_TYPES, name=op.f("ck_occurrence_deliverable_content_type")),
        sa.ForeignKeyConstraint(["occurrence_id"], ["occurrence.id"], name=op.f("fk_occurrence_deliverable_occurrence_id_occurrence"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_deliverable_id"], ["task_deliverable.id"], name=op.f("fk_occurrence_deliverable_source_deliverable_id_task_deliverable"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_occurrence_deliverable")),
    )
    op.create_index(
        op.f("ix_occurrence_deliverable_occurrence_id"),
        "occurrence_deliverable", ["occurrence_id"], unique=False,
    )
    op.create_index(
        "uq_occurrence_deliverable_source",
        "occurrence_deliverable",
        ["occurrence_id", "source_deliverable_id"],
        unique=True,
        postgresql_where=sa.text("source_deliverable_id is not null"),
    )


def downgrade() -> None:
    op.drop_index("uq_occurrence_deliverable_source", table_name="occurrence_deliverable")
    op.drop_index(op.f("ix_occurrence_deliverable_occurrence_id"), table_name="occurrence_deliverable")
    op.drop_table("occurrence_deliverable")
    op.drop_index(op.f("ix_task_deliverable_task_id"), table_name="task_deliverable")
    op.drop_table("task_deliverable")
