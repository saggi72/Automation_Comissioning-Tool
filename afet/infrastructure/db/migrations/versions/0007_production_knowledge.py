"""Production analyzer and knowledge base tables.

Revision ID: 0007_production_knowledge
Revises: 0006_checklists
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0007_production_knowledge"
down_revision = "0006_checklists"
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
        "production_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("record_date", sa.String(20), nullable=False),
        sa.Column("planned_minutes", sa.Float(), nullable=False, server_default="0"),
        sa.Column("run_minutes", sa.Float(), nullable=False, server_default="0"),
        sa.Column("downtime_minutes", sa.Float(), nullable=False, server_default="0"),
        sa.Column("units_produced", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("good_units", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ideal_cycle_time_s", sa.Float(), nullable=False, server_default="0"),
        *_timestamps(),
    )
    op.create_index("ix_production_records_machine_id", "production_records", ["machine_id"])
    op.create_index("ix_production_records_record_date", "production_records", ["record_date"])

    op.create_table(
        "downtime_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("record_date", sa.String(20), nullable=False),
        sa.Column("reason", sa.String(300), nullable=False),
        sa.Column("duration_minutes", sa.Float(), nullable=False, server_default="0"),
        *_timestamps(),
    )
    op.create_index("ix_downtime_events_machine_id", "downtime_events", ["machine_id"])
    op.create_index("ix_downtime_events_record_date", "downtime_events", ["record_date"])
    op.create_index("ix_downtime_events_reason", "downtime_events", ["reason"])

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("category", sa.String(50), nullable=False, server_default="Other"),
        sa.Column("tags", sa.String(500), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("file_path", sa.String(1000), nullable=False, server_default=""),
        sa.Column("machine_id", sa.Integer(), sa.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_knowledge_documents_title", "knowledge_documents", ["title"])
    op.create_index("ix_knowledge_documents_category", "knowledge_documents", ["category"])
    op.create_index("ix_knowledge_documents_machine_id", "knowledge_documents", ["machine_id"])
    op.create_index("ix_knowledge_documents_device_id", "knowledge_documents", ["device_id"])


def downgrade() -> None:
    op.drop_table("knowledge_documents")
    op.drop_table("downtime_events")
    op.drop_table("production_records")
