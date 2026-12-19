"""Backup and troubleshooting tables.

Revision ID: 0004_backup_troubleshooting
Revises: 0003_io_tag_unique
Create Date: 2026-12-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_backup_troubleshooting"
down_revision = "0003_io_tag_unique"
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    op.create_table(
        "backups",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        *_timestamps(),
    )
    op.create_index("ix_backups_name", "backups", ["name"])
    op.create_index("ix_backups_category", "backups", ["category"])
    op.create_index("ix_backups_machine_id", "backups", ["machine_id"])
    op.create_index("ix_backups_device_id", "backups", ["device_id"])

    op.create_table(
        "backup_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("backup_id", sa.Integer(), sa.ForeignKey("backups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(200), nullable=False, server_default=""),
        *_timestamps(),
    )
    op.create_index("ix_backup_versions_backup_id", "backup_versions", ["backup_id"])
    op.create_index("ix_backup_versions_file_hash", "backup_versions", ["file_hash"])

    op.create_table(
        "alarms",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("alarm_code", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("station_id", sa.Integer(), sa.ForeignKey("stations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
        sa.Column("severity", sa.String(20), nullable=False, server_default="WARNING"),
        sa.Column("root_cause", sa.Text(), nullable=False, server_default=""),
        sa.Column("diagnostic_evidence", sa.Text(), nullable=False, server_default=""),
        sa.Column("corrective_action", sa.Text(), nullable=False, server_default=""),
        sa.Column("preventive_action", sa.Text(), nullable=False, server_default=""),
        sa.Column("resolution_time_minutes", sa.Integer(), nullable=True),
        sa.Column("related_document", sa.String(1000), nullable=False, server_default=""),
        *_timestamps(),
    )
    op.create_index("ix_alarms_alarm_code", "alarms", ["alarm_code"])
    op.create_index("ix_alarms_machine_id", "alarms", ["machine_id"])
    op.create_index("ix_alarms_station_id", "alarms", ["station_id"])
    op.create_index("ix_alarms_device_id", "alarms", ["device_id"])
    op.create_index("ix_alarms_severity", "alarms", ["severity"])

    op.create_table(
        "troubleshooting_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("alarm_id", sa.Integer(), sa.ForeignKey("alarms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("resolved_by", sa.String(200), nullable=False, server_default=""),
        *_timestamps(),
    )
    op.create_index("ix_troubleshooting_records_alarm_id", "troubleshooting_records", ["alarm_id"])


def downgrade() -> None:
    op.drop_table("troubleshooting_records")
    op.drop_table("alarms")
    op.drop_table("backup_versions")
    op.drop_table("backups")
