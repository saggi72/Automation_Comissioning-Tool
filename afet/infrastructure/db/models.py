"""SQLAlchemy ORM models for AFET.

Conventions:
- ``id`` integer primary key.
- ``created_at`` / ``updated_at`` timestamps (UTC, tz-aware in the application).
- ``deleted_at`` soft-delete marker; ``NULL`` means active.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """Store naive UTC in the database, return tz-aware UTC to the application.

    SQLite has no timezone support, so values are stored as naive UTC strings.
    This decorator normalizes on both directions:

    - bind: tz-aware values are converted to UTC and stripped; naive values
      are assumed to already be UTC (the historical storage format).
    - result: naive values are tagged as UTC; aware values are converted to UTC.

    Existing databases need no migration: the stored values were already UTC.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, default=None)


class ProjectModel(TimestampMixin, Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    plants: Mapped[list["PlantModel"]] = relationship(back_populates="project")


class PlantModel(TimestampMixin, Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    project: Mapped[ProjectModel] = relationship(back_populates="plants")
    lines: Mapped[list["ProductionLineModel"]] = relationship(back_populates="plant")


class ProductionLineModel(TimestampMixin, Base):
    __tablename__ = "production_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plant_id: Mapped[int] = mapped_column(
        ForeignKey("plants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    plant: Mapped[PlantModel] = relationship(back_populates="lines")
    machines: Mapped[list["MachineModel"]] = relationship(back_populates="line")


class MachineModel(TimestampMixin, Base):
    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    line_id: Mapped[int] = mapped_column(
        ForeignKey("production_lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    manufacturer: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    model: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    line: Mapped[ProductionLineModel] = relationship(back_populates="machines")
    stations: Mapped[list["StationModel"]] = relationship(back_populates="machine")


class StationModel(TimestampMixin, Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[int] = mapped_column(
        ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    machine: Mapped[MachineModel] = relationship(back_populates="stations")
    devices: Mapped[list["DeviceModel"]] = relationship(back_populates="station")


class DeviceModel(TimestampMixin, Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[int] = mapped_column(
        ForeignKey("stations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    manufacturer: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    model: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    serial_number: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    device_type: Mapped[str] = mapped_column(String(100), default="Other", nullable=False)
    firmware_version: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    ip_address: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    protocol: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    station: Mapped[StationModel] = relationship(back_populates="devices")
    documents: Mapped[list["DeviceDocumentModel"]] = relationship(back_populates="device")
    maintenance_records: Mapped[list["MaintenanceRecordModel"]] = relationship(
        back_populates="device"
    )


class DeviceDocumentModel(TimestampMixin, Base):
    __tablename__ = "device_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    doc_type: Mapped[str] = mapped_column(String(100), default="", nullable=False)

    device: Mapped[DeviceModel] = relationship(back_populates="documents")


class MaintenanceRecordModel(TimestampMixin, Base):
    __tablename__ = "maintenance_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    performed_on: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    performed_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)

    device: Mapped[DeviceModel] = relationship(back_populates="maintenance_records")


class AuditLogModel(TimestampMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)


class IoPointModel(TimestampMixin, Base):
    __tablename__ = "io_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[int] = mapped_column(
        ForeignKey("stations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tag: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    io_type: Mapped[str] = mapped_column(String(10), default="DI", nullable=False, index=True)
    plc_address: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    terminal: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    module: Mapped[str] = mapped_column(String(100), default="", nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True
    )
    expected_state: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    actual_state: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    unit: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    range_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    test_status: Mapped[str] = mapped_column(String(30), default="NOT_TESTED", nullable=False, index=True)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)

    station: Mapped[StationModel] = relationship()
    test_results: Mapped[list["IoTestResultModel"]] = relationship(back_populates="io_point")


class IoTestResultModel(TimestampMixin, Base):
    __tablename__ = "io_test_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    io_point_id: Mapped[int] = mapped_column(
        ForeignKey("io_points.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    actual_value: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_path: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    tested_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    tested_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    io_point: Mapped[IoPointModel] = relationship(back_populates="test_results")


class BackupModel(TimestampMixin, Base):
    __tablename__ = "backups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True
    )
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    versions: Mapped[list["BackupVersionModel"]] = relationship(back_populates="backup")


class BackupVersionModel(TimestampMixin, Base):
    __tablename__ = "backup_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    backup_id: Mapped[int] = mapped_column(
        ForeignKey("backups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    file_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)

    backup: Mapped[BackupModel] = relationship(back_populates="versions")


class AlarmModel(TimestampMixin, Base):
    __tablename__ = "alarms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alarm_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    station_id: Mapped[int | None] = mapped_column(
        ForeignKey("stations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True
    )
    severity: Mapped[str] = mapped_column(String(20), default="WARNING", nullable=False, index=True)
    root_cause: Mapped[str] = mapped_column(Text, default="", nullable=False)
    diagnostic_evidence: Mapped[str] = mapped_column(Text, default="", nullable=False)
    corrective_action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    preventive_action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resolution_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    related_document: Mapped[str] = mapped_column(String(1000), default="", nullable=False)

    records: Mapped[list["TroubleshootingRecordModel"]] = relationship(back_populates="alarm")


class TroubleshootingRecordModel(TimestampMixin, Base):
    __tablename__ = "troubleshooting_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alarm_id: Mapped[int] = mapped_column(
        ForeignKey("alarms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    occurred_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resolved_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)

    alarm: Mapped[AlarmModel] = relationship(back_populates="records")


class ChecklistModel(TimestampMixin, Base):
    __tablename__ = "checklists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    checklist_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(30), default="DRAFT", nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    signed_off_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    signed_off_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    items: Mapped[list["ChecklistItemModel"]] = relationship(back_populates="checklist")


class ChecklistItemModel(TimestampMixin, Base):
    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checklist_id: Mapped[int] = mapped_column(
        ForeignKey("checklists.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    requires_evidence: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="NOT_TESTED", nullable=False, index=True)
    actual_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_path: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    responsible_person: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    tested_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    checklist: Mapped[ChecklistModel] = relationship(back_populates="items")


class ProductionRecordModel(TimestampMixin, Base):
    __tablename__ = "production_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    record_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    planned_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    run_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    downtime_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    units_produced: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    good_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ideal_cycle_time_s: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class DowntimeEventModel(TimestampMixin, Base):
    __tablename__ = "downtime_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    record_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    duration_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class KnowledgeDocumentModel(TimestampMixin, Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), default="Other", nullable=False, index=True)
    tags: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True
    )
