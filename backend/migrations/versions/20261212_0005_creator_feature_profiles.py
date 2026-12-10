"""Store creator-submitted schema 2.0 feature profiles.

Revision ID: 20261212_0005
Revises: 20261211_0004
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261212_0005"
down_revision: str | None = "20261211_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "creators",
        sa.Column("feature_profile_json", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("creators", "feature_profile_json")
