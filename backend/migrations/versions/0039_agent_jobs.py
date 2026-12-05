"""add durable agent jobs

Revision ID: 0039_agent_jobs
Revises: 0038_temporal_memory
Create Date: 2026-12-05 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0039_agent_jobs"
down_revision: str | Sequence[str] | None = "0038_temporal_memory"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_jobs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("available_at", sa.DateTime(), nullable=False),
        sa.Column("locked_at", sa.DateTime(), nullable=True),
        sa.Column("locked_by", sa.String(length=64), nullable=True),
        sa.Column("last_error_code", sa.String(length=64), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(op.f("ix_agent_jobs_account_id"), "agent_jobs", ["account_id"])
    op.create_index(
        op.f("ix_agent_jobs_idempotency_key"),
        "agent_jobs",
        ["idempotency_key"],
    )
    op.create_index(
        "ix_agent_jobs_status_available",
        "agent_jobs",
        ["status", "available_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_agent_jobs_status_available", table_name="agent_jobs")
    op.drop_index(op.f("ix_agent_jobs_idempotency_key"), table_name="agent_jobs")
    op.drop_index(op.f("ix_agent_jobs_account_id"), table_name="agent_jobs")
    op.drop_table("agent_jobs")
