"""Checklist tables (FAT/SAT acceptance).

Revision ID: 0006_checklists
Revises: 0005_backup_version_unique
Create Date: 2026-12-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_checklists"
down_revision = "0005_backup_version_unique"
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
        "checklists",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("checklist_type", sa.String(30), nullable=False),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="DRAFT"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("signed_off_by", sa.String(200), nullable=False, server_default=""),
        sa.Column("signed_off_at", sa.DateTime(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_checklists_name", "checklists", ["name"])
    op.create_index("ix_checklists_checklist_type", "checklists", ["checklist_type"])
    op.create_index("ix_checklists_machine_id", "checklists", ["machine_id"])
    op.create_index("ix_checklists_status", "checklists", ["status"])

    op.create_table(
        "checklist_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("checklist_id", sa.Integer(), sa.ForeignKey("checklists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_id", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
        sa.Column("requires_evidence", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(30), nullable=False, server_default="NOT_TESTED"),
        sa.Column("actual_result", sa.Text(), nullable=False, server_default=""),
        sa.Column("comment", sa.Text(), nullable=False, server_default=""),
        sa.Column("evidence_path", sa.String(1000), nullable=False, server_default=""),
        sa.Column("responsible_person", sa.String(200), nullable=False, server_default=""),
        sa.Column("tested_at", sa.DateTime(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_checklist_items_checklist_id", "checklist_items", ["checklist_id"])
    op.create_index("ix_checklist_items_status", "checklist_items", ["status"])


def downgrade() -> None:
    op.drop_table("checklist_items")
    op.drop_table("checklists")
