"""I/O commissioning tables: io_points and io_test_results.

Revision ID: 0002_io_commissioning
Revises: 0001_initial
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_io_commissioning"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
    ]


def upgrade() -> None:
    op.create_table(
        "io_points",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("station_id", sa.Integer(), sa.ForeignKey("stations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tag", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("io_type", sa.String(10), nullable=False),
        sa.Column("plc_address", sa.String(100), nullable=False),
        sa.Column("terminal", sa.String(100), nullable=False),
        sa.Column("module", sa.String(100), nullable=False),
        sa.Column("channel", sa.String(50), nullable=False),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
        sa.Column("expected_state", sa.String(100), nullable=False),
        sa.Column("actual_state", sa.String(100), nullable=False),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column("range_min", sa.Float(), nullable=True),
        sa.Column("range_max", sa.Float(), nullable=True),
        sa.Column("test_status", sa.String(30), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_io_points_station_id", "io_points", ["station_id"])
    op.create_index("ix_io_points_tag", "io_points", ["tag"])
    op.create_index("ix_io_points_io_type", "io_points", ["io_type"])
    op.create_index("ix_io_points_module", "io_points", ["module"])
    op.create_index("ix_io_points_device_id", "io_points", ["device_id"])
    op.create_index("ix_io_points_test_status", "io_points", ["test_status"])

    op.create_table(
        "io_test_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("io_point_id", sa.Integer(), sa.ForeignKey("io_points.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("actual_value", sa.String(200), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("evidence_path", sa.String(1000), nullable=False),
        sa.Column("tested_by", sa.String(200), nullable=False),
        sa.Column("tested_at", sa.DateTime(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_io_test_results_io_point_id", "io_test_results", ["io_point_id"])
    op.create_index("ix_io_test_results_status", "io_test_results", ["status"])


def downgrade() -> None:
    op.drop_table("io_test_results")
    op.drop_table("io_points")
