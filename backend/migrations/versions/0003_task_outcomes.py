"""Add completion settings and optional outcome measurements.

Revision ID: 0003
Revises: 0002
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_STATE_PAIRS = (
    "('completed', 'approved'), ('completed', 'awaiting'), "
    "('completed', 'not_applicable'), ('pending', 'not_applicable'), "
    "('pending', 'rejected')"
)


def upgrade() -> None:
    op.add_column("task", sa.Column("completion_criteria", sa.Text(), nullable=True))
    op.add_column(
        "task",
        sa.Column(
            "completion_mode",
            sa.String(length=20),
            server_default="review_required",
            nullable=False,
        ),
    )
    op.add_column("task", sa.Column("baseline", sa.Numeric(14, 2), nullable=True))
    op.add_column("task", sa.Column("target", sa.Numeric(14, 2), nullable=True))
    op.add_column("task", sa.Column("measurement_unit", sa.String(length=120), nullable=True))
    op.create_check_constraint(
        op.f("ck_task_completion_mode"),
        "task",
        "completion_mode in ('review_required', 'confirmation_only')",
    )
    op.drop_constraint(op.f("ck_occurrence_state"), "occurrence", type_="check")
    op.create_check_constraint(
        op.f("ck_occurrence_state"),
        "occurrence",
        f"(work_status, approval_status) in ({_STATE_PAIRS})",
    )


def downgrade() -> None:
    connection = op.get_bind()
    confirmation_data = connection.scalar(
        sa.text(
            "select (select count(*) from task where completion_mode = 'confirmation_only') "
            "+ (select count(*) from occurrence "
            "where work_status = 'completed' and approval_status = 'not_applicable')"
        )
    )
    if confirmation_data:
        raise RuntimeError(
            "Cannot downgrade while confirmation-only tasks exist; migrate them to review-required first."
        )
    op.drop_constraint(op.f("ck_occurrence_state"), "occurrence", type_="check")
    op.create_check_constraint(
        op.f("ck_occurrence_state"),
        "occurrence",
        "(work_status, approval_status) in "
        "(('completed', 'approved'), ('completed', 'awaiting'), "
        "('pending', 'not_applicable'), ('pending', 'rejected'))",
    )
    op.drop_constraint(op.f("ck_task_completion_mode"), "task", type_="check")
    op.drop_column("task", "measurement_unit")
    op.drop_column("task", "target")
    op.drop_column("task", "baseline")
    op.drop_column("task", "completion_mode")
    op.drop_column("task", "completion_criteria")
