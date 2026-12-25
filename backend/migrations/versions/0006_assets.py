"""Add team assets library table with RLS hardening.

Revision ID: 0006
Revises: 0005
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "asset",
        sa.Column("team_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="approved", nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("usage_note", sa.String(length=280), server_default="", nullable=False),
        sa.Column("external_url", sa.String(length=1000), nullable=True),
        sa.Column("artifact_id", sa.Uuid(), nullable=True),
        sa.Column("promoted_by_id", sa.Uuid(), nullable=True),
        sa.Column("replaced_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "category in ('brand', 'template', 'sop', 'media', 'output', 'other')",
            name=op.f("ck_asset_category"),
        ),
        sa.CheckConstraint(
            "status in ('approved', 'archived')",
            name=op.f("ck_asset_status"),
        ),
        sa.ForeignKeyConstraint(["artifact_id"], ["artifact.id"], name=op.f("fk_asset_artifact_id_artifact")),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], name=op.f("fk_asset_owner_id_user")),
        sa.ForeignKeyConstraint(["promoted_by_id"], ["user.id"], name=op.f("fk_asset_promoted_by_id_user")),
        sa.ForeignKeyConstraint(["replaced_by_id"], ["asset.id"], name=op.f("fk_asset_replaced_by_id_asset")),
        sa.ForeignKeyConstraint(["team_id"], ["team.id"], name=op.f("fk_asset_team_id_team")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_asset")),
    )
    op.create_index(op.f("ix_asset_team_id"), "asset", ["team_id"], unique=False)
    op.execute("ALTER TABLE public.asset ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                REVOKE ALL ON TABLE public.asset FROM anon;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                REVOKE ALL ON TABLE public.asset FROM authenticated;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_asset_team_id"), table_name="asset")
    op.drop_table("asset")
