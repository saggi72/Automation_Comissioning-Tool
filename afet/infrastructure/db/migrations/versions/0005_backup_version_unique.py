"""Unique version number per backup.

Revision ID: 0005_backup_version_unique
Revises: 0004_backup_troubleshooting
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_backup_version_unique"
down_revision = "0004_backup_troubleshooting"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A version number is unique per backup among active (not soft-deleted) rows.
    op.create_index(
        "ux_backup_versions_backup_version_active",
        "backup_versions",
        ["backup_id", "version_number"],
        unique=True,
        sqlite_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ux_backup_versions_backup_version_active", table_name="backup_versions")
