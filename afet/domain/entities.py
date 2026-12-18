"""Domain entities for the project/machine hierarchy.

Plain dataclasses with no infrastructure dependencies. Repositories map these
to and from database models.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Project:
    id: int | None = None
    name: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Plant:
    id: int | None = None
    project_id: int | None = None
    name: str = ""
    location: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ProductionLine:
    id: int | None = None
    plant_id: int | None = None
    name: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Machine:
    id: int | None = None
    line_id: int | None = None
    name: str = ""
    manufacturer: str = ""
    model: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Station:
    id: int | None = None
    machine_id: int | None = None
    name: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Device:
    id: int | None = None
    station_id: int | None = None
    device_id: str = ""
    name: str = ""
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    device_type: str = "Other"
    firmware_version: str = ""
    ip_address: str = ""
    protocol: str = ""
    location: str = ""
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class DeviceDocument:
    id: int | None = None
    device_id: int | None = None
    title: str = ""
    file_path: str = ""
    doc_type: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class MaintenanceRecord:
    id: int | None = None
    device_id: int | None = None
    performed_on: str = ""
    description: str = ""
    performed_by: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class AuditLog:
    id: int | None = None
    action: str = ""
    entity_type: str = ""
    entity_id: int | None = None
    details: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class IoPoint:
    id: int | None = None
    station_id: int | None = None
    tag: str = ""
    description: str = ""
    io_type: str = "DI"
    plc_address: str = ""
    terminal: str = ""
    module: str = ""
    channel: str = ""
    device_id: int | None = None
    expected_state: str = ""
    actual_state: str = ""
    unit: str = ""
    range_min: float | None = None
    range_max: float | None = None
    test_status: str = "NOT_TESTED"
    comment: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class IoTestResult:
    id: int | None = None
    io_point_id: int | None = None
    status: str = "NOT_TESTED"
    actual_value: str = ""
    comment: str = ""
    evidence_path: str = ""
    tested_by: str = ""
    tested_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Backup:
    id: int | None = None
    name: str = ""
    category: str = "PLC Project"
    machine_id: int | None = None
    device_id: int | None = None
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class BackupVersion:
    id: int | None = None
    backup_id: int | None = None
    version_number: int = 1
    file_name: str = ""
    file_path: str = ""
    file_hash: str = ""
    file_size: int = 0
    notes: str = ""
    created_by: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Alarm:
    id: int | None = None
    alarm_code: str = ""
    description: str = ""
    machine_id: int | None = None
    station_id: int | None = None
    device_id: int | None = None
    severity: str = "WARNING"
    root_cause: str = ""
    diagnostic_evidence: str = ""
    corrective_action: str = ""
    preventive_action: str = ""
    resolution_time_minutes: int | None = None
    related_document: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class TroubleshootingRecord:
    id: int | None = None
    alarm_id: int | None = None
    occurred_at: datetime | None = None
    resolved_at: datetime | None = None
    notes: str = ""
    resolved_by: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Checklist:
    id: int | None = None
    name: str = ""
    checklist_type: str = "FAT"
    machine_id: int | None = None
    status: str = "DRAFT"
    description: str = ""
    signed_off_by: str = ""
    signed_off_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ChecklistItem:
    id: int | None = None
    checklist_id: int | None = None
    item_id: str = ""
    description: str = ""
    expected_result: str = ""
    requires_evidence: bool = False
    status: str = "NOT_TESTED"
    actual_result: str = ""
    comment: str = ""
    evidence_path: str = ""
    responsible_person: str = ""
    tested_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ProductionRecord:
    id: int | None = None
    machine_id: int | None = None
    record_date: str = ""  # ISO date, e.g. 2026-12-01
    planned_minutes: float = 0.0
    run_minutes: float = 0.0
    downtime_minutes: float = 0.0
    units_produced: int = 0
    good_units: int = 0
    ideal_cycle_time_s: float = 0.0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class DowntimeEvent:
    id: int | None = None
    machine_id: int | None = None
    record_date: str = ""  # ISO date
    reason: str = ""
    duration_minutes: float = 0.0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class KnowledgeDocument:
    id: int | None = None
    title: str = ""
    category: str = "Other"
    tags: str = ""  # comma-separated
    description: str = ""
    file_path: str = ""
    machine_id: int | None = None
    device_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
