"""Add sourced reference price observations and product alternatives.

Revision ID: 20261210_0003
Revises: 20261208_0002
Create Date: 2026-12-10
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261210_0003"
down_revision: str | None = "20261208_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tutorials",
        sa.Column("provider_metadata_fetched_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "creator_authorizations",
        sa.Column("revoked_reason", sa.String(length=500)),
    )
    op.create_table(
        "product_price_observations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("source_url", sa.String(length=2048), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_product_price_amount_positive"),
        sa.CheckConstraint(
            "length(currency) = 3 AND currency = upper(currency)",
            name="ck_product_price_currency_format",
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_product_price_observations_product_id",
        "product_price_observations",
        ["product_id"],
        unique=False,
    )
    op.create_table(
        "product_alternatives",
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("alternative_product_id", sa.String(length=36), nullable=False),
        sa.Column("rationale", sa.String(length=500), nullable=False),
        sa.Column("source_url", sa.String(length=2048), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "product_id <> alternative_product_id",
            name="ck_product_alternatives_distinct_products",
        ),
        sa.ForeignKeyConstraint(
            ["alternative_product_id"],
            ["products.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("product_id", "alternative_product_id"),
    )


def downgrade() -> None:
    op.drop_table("product_alternatives")
    op.drop_index(
        "ix_product_price_observations_product_id",
        table_name="product_price_observations",
    )
    op.drop_table("product_price_observations")
    op.drop_column("creator_authorizations", "revoked_reason")
    op.drop_column("tutorials", "provider_metadata_fetched_at")
