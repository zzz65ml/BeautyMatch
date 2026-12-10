"""Add authorized creator, tutorial, product, and outbound link catalog tables.

Revision ID: 20261208_0002
Revises: 20261208_0001
Create Date: 2026-12-08
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261208_0002"
down_revision: str | None = "20261208_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "creators",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("locale", sa.String(length=12), nullable=False),
        sa.Column("public_url", sa.String(length=2048), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'hidden')",
            name="ck_creators_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_creators_status", "creators", ["status"], unique=False)

    op.create_table(
        "creator_authorizations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creator_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("evidence_reference", sa.String(length=255), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('active', 'revoked')",
            name="ck_creator_authorizations_status",
        ),
        sa.ForeignKeyConstraint(
            ["creator_id"],
            ["creators.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_creator_authorizations_creator_id",
        "creator_authorizations",
        ["creator_id"],
        unique=False,
    )

    op.create_table(
        "creator_authorization_scopes",
        sa.Column("authorization_id", sa.String(length=36), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(
            ["authorization_id"],
            ["creator_authorizations.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("authorization_id", "scope"),
    )

    op.create_table(
        "tutorials",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creator_id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=16), nullable=False),
        sa.Column("provider_video_id", sa.String(length=128), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("locale", sa.String(length=12), nullable=False),
        sa.Column("canonical_url", sa.String(length=2048), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "provider IN ('youtube', 'manual')",
            name="ck_tutorials_provider",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'hidden')",
            name="ck_tutorials_status",
        ),
        sa.ForeignKeyConstraint(["creator_id"], ["creators.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider",
            "provider_video_id",
            name="uq_tutorials_provider_video",
        ),
    )
    op.create_index("ix_tutorials_creator_id", "tutorials", ["creator_id"], unique=False)
    op.create_index("ix_tutorials_status", "tutorials", ["status"], unique=False)

    op.create_table(
        "tutorial_makeup_styles",
        sa.Column("tutorial_id", sa.String(length=36), nullable=False),
        sa.Column("style_key", sa.String(length=16), nullable=False),
        sa.CheckConstraint(
            "style_key IN ('natural', 'neutral', 'party', 'cute')",
            name="ck_tutorial_makeup_styles_key",
        ),
        sa.ForeignKeyConstraint(["tutorial_id"], ["tutorials.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("tutorial_id", "style_key"),
    )

    op.create_table(
        "products",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("brand", sa.String(length=160), nullable=False),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("shade", sa.String(length=120), nullable=True),
        sa.Column("locale", sa.String(length=12), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("source_url", sa.String(length=2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'hidden')",
            name="ck_products_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_products_category", "products", ["category"], unique=False)
    op.create_index("ix_products_status", "products", ["status"], unique=False)

    op.create_table(
        "shopping_links",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("merchant", sa.String(length=160), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("region", sa.String(length=12), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shopping_links_product_id",
        "shopping_links",
        ["product_id"],
        unique=False,
    )

    op.create_table(
        "tutorial_products",
        sa.Column("tutorial_id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("relation", sa.String(length=24), nullable=False),
        sa.Column("evidence_url", sa.String(length=2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "relation IN ('creator_confirmed', 'editorial')",
            name="ck_tutorial_products_relation",
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tutorial_id"], ["tutorials.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("tutorial_id", "product_id"),
    )


def downgrade() -> None:
    op.drop_table("tutorial_products")
    op.drop_table("tutorial_makeup_styles")
    op.drop_index("ix_shopping_links_product_id", table_name="shopping_links")
    op.drop_table("shopping_links")
    op.drop_index("ix_products_status", table_name="products")
    op.drop_index("ix_products_category", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_tutorials_status", table_name="tutorials")
    op.drop_index("ix_tutorials_creator_id", table_name="tutorials")
    op.drop_table("tutorials")
    op.drop_table("creator_authorization_scopes")
    op.drop_index(
        "ix_creator_authorizations_creator_id",
        table_name="creator_authorizations",
    )
    op.drop_table("creator_authorizations")
    op.drop_index("ix_creators_status", table_name="creators")
    op.drop_table("creators")
