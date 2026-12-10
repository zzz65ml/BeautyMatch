"""Create the existing facial analysis persistence schema.

Revision ID: 20261208_0001
Revises:
Create Date: 2026-12-08
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261208_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "facial_analyses",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_session_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("profile_json", sa.JSON(), nullable=False),
        sa.Column("corrections_json", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_facial_analyses_owner_session_id",
        "facial_analyses",
        ["owner_session_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_facial_analyses_owner_session_id",
        table_name="facial_analyses",
    )
    op.drop_table("facial_analyses")
