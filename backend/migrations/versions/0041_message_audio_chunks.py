"""add message audio chunks

Revision ID: 0041_message_audio_chunks
Revises: 0040_agent_cache
Create Date: 2026-12-05 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0041_message_audio_chunks"
down_revision: str | Sequence[str] | None = "0040_agent_cache"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "message_audio_chunks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("message_id", sa.String(length=36), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("audio_key", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["conversation_messages.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "message_id",
            "sequence",
            name="uq_message_audio_chunks_sequence",
        ),
    )
    op.create_index(
        op.f("ix_message_audio_chunks_message_id"),
        "message_audio_chunks",
        ["message_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_message_audio_chunks_message_id"),
        table_name="message_audio_chunks",
    )
    op.drop_table("message_audio_chunks")
