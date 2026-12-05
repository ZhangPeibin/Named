"""add content cache and context version

Revision ID: 0040_agent_cache
Revises: 0039_agent_jobs
Create Date: 2026-12-05 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0040_agent_cache"
down_revision: str | Sequence[str] | None = "0039_agent_jobs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "soul_profiles",
        sa.Column("context_version", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_table(
        "agent_cache",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("cache_key", sa.String(length=64), nullable=False),
        sa.Column("agent", sa.String(length=64), nullable=False),
        sa.Column("prompt_hash", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cache_key"),
    )
    op.create_index(op.f("ix_agent_cache_cache_key"), "agent_cache", ["cache_key"])


def downgrade() -> None:
    op.drop_index(op.f("ix_agent_cache_cache_key"), table_name="agent_cache")
    op.drop_table("agent_cache")
    op.drop_column("soul_profiles", "context_version")
