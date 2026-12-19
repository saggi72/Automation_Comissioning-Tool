"""Unique active tag per station.

Revision ID: 0003_io_tag_unique
Revises: 0002_io_commissioning
Create Date: 2026-12-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_io_tag_unique"
down_revision = "0002_io_commissioning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Partial unique index: a tag is unique per station among active (not soft-deleted) rows.
    op.create_index(
        "ux_io_points_station_tag_active",
        "io_points",
        ["station_id", "tag"],
        unique=True,
        sqlite_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ux_io_points_station_tag_active", table_name="io_points")
