"""Add short-lived YouTube discovery candidates for manual review.

Revision ID: 20261211_0004
Revises: 20261210_0003
Create Date: 2026-12-11
"""

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261211_0004"
down_revision: str | None = "20261210_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "youtube_discovery_candidates",
        sa.Column("video_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("channel_id", sa.String(length=128), nullable=False),
        sa.Column("channel_title", sa.String(length=160), nullable=False),
        sa.Column("thumbnail_url", sa.String(length=2048), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "review_status",
            sa.String(length=16),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_note", sa.String(length=500), nullable=True),
        sa.CheckConstraint(
            "review_status IN ('pending', 'approved', 'rejected')",
            name="ck_youtube_discovery_candidates_review_status",
        ),
        sa.PrimaryKeyConstraint("video_id"),
    )
    op.create_index(
        "ix_youtube_discovery_candidates_metadata_fetched_at",
        "youtube_discovery_candidates",
        ["metadata_fetched_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_youtube_discovery_candidates_metadata_fetched_at",
        table_name="youtube_discovery_candidates",
    )
    op.drop_table("youtube_discovery_candidates")
