"""add photo scans and discovery photo origins

Revision ID: 0037_photo_scans
Revises: 0036_companion_text_limits
Create Date: 2026-12-01 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0037_photo_scans"
down_revision: str | Sequence[str] | None = "0036_companion_text_limits"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "photo_scans",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("image_key", sa.String(length=255), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("detections_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_photo_scans_account_id"), "photo_scans", ["account_id"])

    op.add_column(
        "discoveries",
        sa.Column("photo_scan_id", sa.String(length=36), nullable=True),
    )
    op.add_column(
        "discoveries",
        sa.Column("photo_object_id", sa.String(length=36), nullable=True),
    )
    op.create_index(op.f("ix_discoveries_photo_scan_id"), "discoveries", ["photo_scan_id"])
    op.create_foreign_key(
        "fk_discoveries_photo_scan_id",
        "discoveries",
        "photo_scans",
        ["photo_scan_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_discoveries_photo_object",
        "discoveries",
        ["photo_scan_id", "photo_object_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_discoveries_photo_object", "discoveries", type_="unique")
    op.drop_constraint("fk_discoveries_photo_scan_id", "discoveries", type_="foreignkey")
    op.drop_index(op.f("ix_discoveries_photo_scan_id"), table_name="discoveries")
    op.drop_column("discoveries", "photo_object_id")
    op.drop_column("discoveries", "photo_scan_id")
    op.drop_index(op.f("ix_photo_scans_account_id"), table_name="photo_scans")
    op.drop_table("photo_scans")
