"""temp snapshots

Revision ID: 0014
Revises: 0013
Create Date: 2026-11-27

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "temp_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_id", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_temp_snapshots_entity_type", "temp_snapshots", ["entity_type"])
    op.create_index("ix_temp_snapshots_entity_id", "temp_snapshots", ["entity_id"])
    op.create_index("ix_temp_snapshots_expires_at", "temp_snapshots", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_temp_snapshots_expires_at", table_name="temp_snapshots")
    op.drop_index("ix_temp_snapshots_entity_id", table_name="temp_snapshots")
    op.drop_index("ix_temp_snapshots_entity_type", table_name="temp_snapshots")
    op.drop_table("temp_snapshots")
