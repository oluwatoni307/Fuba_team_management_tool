"""Add team projects and optional task association.

Revision ID: 0002
Revises: 0001
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "project",
        sa.Column("team_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["user.id"], name=op.f("fk_project_created_by_user")),
        sa.ForeignKeyConstraint(["team_id"], ["team.id"], name=op.f("fk_project_team_id_team")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project")),
        sa.UniqueConstraint("team_id", "id", name=op.f("uq_project_team_id_id")),
    )
    op.create_index(op.f("ix_project_team_id"), "project", ["team_id"], unique=False)
    op.add_column("task", sa.Column("project_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_task_project_id"), "task", ["project_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_task_team_id_project"),
        "task",
        "project",
        ["team_id", "project_id"],
        ["team_id", "id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_task_team_id_project"), "task", type_="foreignkey")
    op.drop_index(op.f("ix_task_project_id"), table_name="task")
    op.drop_column("task", "project_id")
    op.drop_index(op.f("ix_project_team_id"), table_name="project")
    op.drop_table("project")
