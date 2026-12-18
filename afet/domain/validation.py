"""Domain validation rules."""

from __future__ import annotations

import ipaddress

from afet.domain.entities import (
    Alarm,
    Backup,
    Checklist,
    ChecklistItem,
    Device,
    DowntimeEvent,
    IoPoint,
    KnowledgeDocument,
    ProductionRecord,
)
from afet.domain.enums import (
    AlarmSeverity,
    BackupCategory,
    ChecklistItemStatus,
    ChecklistStatus,
    ChecklistType,
    IoTestStatus,
    IoType,
    KnowledgeCategory,
)


class ValidationError(ValueError):
    """Raised when an entity fails domain validation."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_required(value: object, field: str) -> list[str]:
    """Return an error when a required value is missing or blank."""
    if value is None or not str(value).strip():
        return [f"{field} is required"]
    return []


def validate_ip_address(value: str) -> list[str]:
    """Validate an optional IPv4/IPv6 address string."""
    if not value or not value.strip():
        return []
    try:
        ipaddress.ip_address(value.strip())
    except ValueError:
        return [f"Invalid IP address: {value}"]
    return []


def validate_device(device: Device) -> list[str]:
    """Validate a device entity."""
    errors: list[str] = []
    errors += validate_required(device.device_id, "Device ID")
    errors += validate_required(device.name, "Name")
    errors += validate_required(device.station_id, "Station")
    errors += validate_ip_address(device.ip_address)
    return errors


def validate_io_point(point: IoPoint) -> list[str]:
    """Validate an I/O point entity."""
    errors: list[str] = []
    errors += validate_required(point.tag, "Tag")
    errors += validate_required(point.station_id, "Station")
    if point.io_type not in {io_type.value for io_type in IoType}:
        errors.append(f"Invalid I/O type: {point.io_type}")
    if point.test_status not in {status.value for status in IoTestStatus}:
        errors.append(f"Invalid test status: {point.test_status}")
    if point.range_min is not None and point.range_max is not None and point.range_min >= point.range_max:
        errors.append("Range min must be less than range max")
    return errors


def validate_backup(backup: Backup) -> list[str]:
    """Validate a backup entity."""
    errors: list[str] = []
    errors += validate_required(backup.name, "Name")
    if backup.category not in {category.value for category in BackupCategory}:
        errors.append(f"Invalid backup category: {backup.category}")
    return errors


def validate_alarm(alarm: Alarm) -> list[str]:
    """Validate an alarm knowledge-base entry."""
    errors: list[str] = []
    errors += validate_required(alarm.alarm_code, "Alarm code")
    errors += validate_required(alarm.description, "Description")
    if alarm.severity not in {severity.value for severity in AlarmSeverity}:
        errors.append(f"Invalid severity: {alarm.severity}")
    if alarm.resolution_time_minutes is not None and alarm.resolution_time_minutes < 0:
        errors.append("Resolution time cannot be negative")
    return errors


def validate_checklist(checklist: Checklist) -> list[str]:
    """Validate a checklist entity."""
    errors: list[str] = []
    errors += validate_required(checklist.name, "Name")
    if checklist.checklist_type not in {t.value for t in ChecklistType}:
        errors.append(f"Invalid checklist type: {checklist.checklist_type}")
    if checklist.status not in {s.value for s in ChecklistStatus}:
        errors.append(f"Invalid checklist status: {checklist.status}")
    return errors


def validate_checklist_item(item: ChecklistItem) -> list[str]:
    """Validate a checklist item entity."""
    errors: list[str] = []
    errors += validate_required(item.item_id, "Item ID")
    errors += validate_required(item.description, "Description")
    if item.status not in {s.value for s in ChecklistItemStatus}:
        errors.append(f"Invalid item status: {item.status}")
    return errors


def validate_production_record(record: ProductionRecord) -> list[str]:
    """Validate a production record entity."""
    errors: list[str] = []
    errors += validate_required(record.record_date, "Date")
    errors += validate_required(record.machine_id, "Machine")
    if record.planned_minutes <= 0:
        errors.append("Planned minutes must be greater than 0")
    if record.run_minutes < 0 or record.downtime_minutes < 0:
        errors.append("Run and downtime minutes cannot be negative")
    if record.run_minutes > record.planned_minutes:
        errors.append("Run minutes cannot exceed planned minutes")
    if record.units_produced < 0 or record.good_units < 0:
        errors.append("Unit counts cannot be negative")
    if record.good_units > record.units_produced:
        errors.append("Good units cannot exceed units produced")
    if record.ideal_cycle_time_s < 0:
        errors.append("Ideal cycle time cannot be negative")
    return errors


def validate_downtime_event(event: DowntimeEvent) -> list[str]:
    """Validate a downtime event entity."""
    errors: list[str] = []
    errors += validate_required(event.record_date, "Date")
    errors += validate_required(event.machine_id, "Machine")
    errors += validate_required(event.reason, "Reason")
    if event.duration_minutes <= 0:
        errors.append("Duration must be greater than 0")
    return errors


def validate_knowledge_document(document: KnowledgeDocument) -> list[str]:
    """Validate a knowledge base document entity."""
    errors: list[str] = []
    errors += validate_required(document.title, "Title")
    if document.category not in {c.value for c in KnowledgeCategory}:
        errors.append(f"Invalid category: {document.category}")
    return errors
