"""add temporal memory facts

Revision ID: 0038_temporal_memory
Revises: 0037_photo_scans
Create Date: 2026-12-05 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0038_temporal_memory"
down_revision: str | Sequence[str] | None = "0037_photo_scans"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("memory_items", sa.Column("subject_type", sa.String(length=16), nullable=True))
    op.add_column("memory_items", sa.Column("subject_key", sa.String(length=64), nullable=True))
    op.add_column("memory_items", sa.Column("subject_label", sa.String(length=120), nullable=True))
    op.add_column("memory_items", sa.Column("predicate", sa.String(length=32), nullable=True))
    op.add_column("memory_items", sa.Column("value", sa.String(length=200), nullable=True))
    op.add_column(
        "memory_items",
        sa.Column(
            "time_precision",
            sa.String(length=16),
            server_default="unknown",
            nullable=False,
        ),
    )
    op.add_column("memory_items", sa.Column("recorded_at", sa.DateTime(), nullable=True))
    op.add_column("memory_items", sa.Column("superseded_at", sa.DateTime(), nullable=True))
    op.add_column("memory_items", sa.Column("evidence", sa.Text(), nullable=True))
    op.add_column(
        "memory_items",
        sa.Column(
            "source_authority",
            sa.Float(),
            server_default="0.8",
            nullable=False,
        ),
    )
    op.add_column(
        "memory_items",
        sa.Column(
            "relation_confidence",
            sa.Float(),
            server_default="0",
            nullable=False,
        ),
    )
    op.create_index(
        "ix_memory_items_subject_predicate",
        "memory_items",
        ["account_id", "subject_key", "predicate", "status", "valid_from"],
    )
    op.create_index(
        op.f("ix_memory_items_subject_key"),
        "memory_items",
        ["subject_key"],
    )

    op.create_table(
        "entity_aliases",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("alias", sa.String(length=120), nullable=False),
        sa.Column("subject_key", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id", "alias", name="uq_entity_aliases_account_alias"),
    )
    op.create_index(
        op.f("ix_entity_aliases_account_id"),
        "entity_aliases",
        ["account_id"],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_entity_aliases_account_id"), table_name="entity_aliases")
    op.drop_table("entity_aliases")

    op.drop_index(op.f("ix_memory_items_subject_key"), table_name="memory_items")
    op.drop_index("ix_memory_items_subject_predicate", table_name="memory_items")
    op.drop_column("memory_items", "relation_confidence")
    op.drop_column("memory_items", "source_authority")
    op.drop_column("memory_items", "evidence")
    op.drop_column("memory_items", "superseded_at")
    op.drop_column("memory_items", "recorded_at")
    op.drop_column("memory_items", "time_precision")
    op.drop_column("memory_items", "value")
    op.drop_column("memory_items", "predicate")
    op.drop_column("memory_items", "subject_label")
    op.drop_column("memory_items", "subject_key")
    op.drop_column("memory_items", "subject_type")
