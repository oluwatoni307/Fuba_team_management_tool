"""Add one current submission per occurrence deliverable.

Revision ID: 0005
Revises: 0004
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_artifact_occurrence_id_id"), "artifact", ["occurrence_id", "id"]
    )
    op.create_unique_constraint(
        op.f("uq_occurrence_deliverable_occurrence_id_id"),
        "occurrence_deliverable", ["occurrence_id", "id"],
    )
    op.create_table(
        "deliverable_submission",
        sa.Column("occurrence_id", sa.Uuid(), nullable=False),
        sa.Column("occurrence_deliverable_id", sa.Uuid(), nullable=False),
        sa.Column("submitted_by", sa.Uuid(), nullable=False),
        sa.Column("text_content", sa.Text(), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("artifact_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "(text_content is not null)::int + (url is not null)::int "
            "+ (artifact_id is not null)::int = 1",
            name=op.f("ck_deliverable_submission_one_content_value"),
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id"], ["occurrence.id"],
            name=op.f("fk_deliverable_submission_occurrence_id_occurrence"),
        ),
        sa.ForeignKeyConstraint(
            ["submitted_by"], ["user.id"],
            name=op.f("fk_deliverable_submission_submitted_by_user"),
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id", "occurrence_deliverable_id"],
            ["occurrence_deliverable.occurrence_id", "occurrence_deliverable.id"],
            name=op.f("fk_deliverable_submission_occurrence_id_occurrence_deliverable"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["occurrence_id", "artifact_id"],
            ["artifact.occurrence_id", "artifact.id"],
            name=op.f("fk_deliverable_submission_occurrence_id_artifact"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_deliverable_submission")),
        sa.UniqueConstraint(
            "occurrence_id", "occurrence_deliverable_id",
            name=op.f("uq_deliverable_submission_occurrence_id_occurrence_deliverable_id"),
        ),
    )
    op.create_index(
        op.f("ix_deliverable_submission_occurrence_id"),
        "deliverable_submission", ["occurrence_id"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_deliverable_submission_occurrence_id"),
        table_name="deliverable_submission",
    )
    op.drop_table("deliverable_submission")
    op.drop_constraint(
        op.f("uq_occurrence_deliverable_occurrence_id_id"),
        "occurrence_deliverable", type_="unique",
    )
    op.drop_constraint(
        op.f("uq_artifact_occurrence_id_id"), "artifact", type_="unique"
    )
