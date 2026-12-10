"""Add versioned cosmetic feature profiles to products.

Revision ID: 20261213_0006
Revises: 20261212_0005
Create Date: 2026-12-13
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261213_0006"
down_revision: str | None = "20261212_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "products",
        sa.Column("feature_profile_json", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("products", "feature_profile_json")
