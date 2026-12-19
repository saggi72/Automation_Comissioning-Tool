"""Alarm & troubleshooting knowledge-base service.

Stores reusable alarm knowledge (root cause, corrective and preventive
actions) and the troubleshooting history of each alarm. Export is CSV with
formula-injection sanitization.
"""

from __future__ import annotations

import csv
import logging
from datetime import UTC, datetime
from pathlib import Path

from afet.domain import entities
from afet.domain.validation import ValidationError, validate_alarm
from afet.infrastructure.db import repositories as repo

EXPORT_HEADERS = [
    "Alarm Code",
    "Description",
    "Severity",
    "Machine ID",
    "Station ID",
    "Device ID",
    "Root Cause",
    "Diagnostic Evidence",
    "Corrective Action",
    "Preventive Action",
    "Resolution Time (min)",
    "Related Document",
    "Records",
]


def _sanitize_cell(value: str) -> str:
    """Neutralize spreadsheet formula injection (=, +, @, and non-numeric -)."""
    if not value:
        return value
    first = value[0]
    if first in ("=", "+", "@"):
        return "'" + value
    if first == "-":
        try:
            float(value)
        except ValueError:
            return "'" + value
    return value


def _log_safe(value: object) -> str:
    """Escape control characters so user input cannot forge log lines."""
    return str(value).replace("\r", "\\r").replace("\n", "\\n")


class TroubleshootingService:
    """Use cases for the alarm and troubleshooting knowledge base."""

    def __init__(self, session_factory, audit_logger: logging.Logger):
        self._session_factory = session_factory
        self._audit = audit_logger

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, _log_safe(details))

    def _check_alarm_refs(self, session, alarm: entities.Alarm) -> None:
        """Validate that referenced machine/station/device exist."""
        if alarm.machine_id is not None and repo.MachineRepository(session).get(alarm.machine_id) is None:
            raise ValidationError([f"Machine {alarm.machine_id} not found"])
        if alarm.station_id is not None and repo.StationRepository(session).get(alarm.station_id) is None:
            raise ValidationError([f"Station {alarm.station_id} not found"])
        if alarm.device_id is not None and repo.DeviceRepository(session).get(alarm.device_id) is None:
            raise ValidationError([f"Device {alarm.device_id} not found"])

    # -- alarms ----------------------------------------------------------
    def create_alarm(self, alarm: entities.Alarm) -> entities.Alarm:
        alarm.alarm_code = alarm.alarm_code.strip()
        alarm.description = alarm.description.strip()
        errors = validate_alarm(alarm)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            self._check_alarm_refs(session, alarm)
            created = repo.AlarmRepository(session).add(alarm)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE", entity_type="Alarm", entity_id=created.id,
                    details=f"{created.alarm_code}: {created.description[:80]}",
                )
            )
            session.commit()
        self._audit_write("CREATE", "Alarm", created.id, f"{created.alarm_code}")
        return created

    def update_alarm(self, alarm: entities.Alarm) -> entities.Alarm:
        if alarm.id is None:
            raise ValidationError(["Alarm id is required for update"])
        alarm.alarm_code = alarm.alarm_code.strip()
        alarm.description = alarm.description.strip()
        errors = validate_alarm(alarm)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            alarms = repo.AlarmRepository(session)
            if alarms.get(alarm.id) is None:
                raise ValidationError([f"Alarm {alarm.id} not found"])
            self._check_alarm_refs(session, alarm)
            updated = alarms.update(alarm)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="UPDATE", entity_type="Alarm", entity_id=alarm.id,
                    details=f"{updated.alarm_code}",
                )
            )
            session.commit()
        self._audit_write("UPDATE", "Alarm", alarm.id, updated.alarm_code)
        return updated

    def delete_alarm(self, alarm_id: int) -> None:
        """Soft-delete an alarm and its troubleshooting records."""
        with self._session_factory() as session:
            records = repo.TroubleshootingRecordRepository(session)
            for record in records.list_for_alarm(alarm_id):
                records.soft_delete(record.id)
            repo.AlarmRepository(session).soft_delete(alarm_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE", entity_type="Alarm", entity_id=alarm_id,
                    details="soft delete cascade",
                )
            )
            session.commit()
        self._audit_write("DELETE", "Alarm", alarm_id, "soft delete cascade")

    def list_alarms(
        self,
        text: str = "",
        machine_id: int | None = None,
        device_id: int | None = None,
        severity: str = "",
    ) -> list[entities.Alarm]:
        with self._session_factory() as session:
            return repo.AlarmRepository(session).search(text, machine_id, device_id, severity)

    def get_alarm(self, alarm_id: int) -> entities.Alarm | None:
        with self._session_factory() as session:
            return repo.AlarmRepository(session).get(alarm_id)

    def alarm_pareto(
        self,
        machine_id: int | None = None,
        device_id: int | None = None,
    ) -> list[tuple[str, int]]:
        """Alarm frequency grouped by alarm code, sorted descending (Pareto).

        Counts troubleshooting records per alarm code: each record is one
        occurrence of that alarm.
        """
        with self._session_factory() as session:
            alarms = repo.AlarmRepository(session).search(
                machine_id=machine_id, device_id=device_id
            )
            records = repo.TroubleshootingRecordRepository(session)
            counts: dict[str, int] = {}
            for alarm in alarms:
                occurrences = len(records.list_for_alarm(alarm.id))
                if occurrences:
                    counts[alarm.alarm_code] = counts.get(alarm.alarm_code, 0) + occurrences
        return sorted(counts.items(), key=lambda item: item[1], reverse=True)

    # -- records ---------------------------------------------------------
    def add_record(
        self,
        alarm_id: int,
        notes: str = "",
        resolved_by: str = "",
        occurred_at: datetime | None = None,
        resolved_at: datetime | None = None,
    ) -> entities.TroubleshootingRecord:
        with self._session_factory() as session:
            if repo.AlarmRepository(session).get(alarm_id) is None:
                raise ValidationError([f"Alarm {alarm_id} not found"])
            record = repo.TroubleshootingRecordRepository(session).add(
                entities.TroubleshootingRecord(
                    alarm_id=alarm_id,
                    occurred_at=occurred_at or datetime.now(UTC),
                    resolved_at=resolved_at,
                    notes=notes.strip(),
                    resolved_by=resolved_by.strip(),
                )
            )
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="RECORD", entity_type="TroubleshootingRecord", entity_id=record.id,
                    details=f"alarm {alarm_id}",
                )
            )
            session.commit()
        self._audit_write("RECORD", "TroubleshootingRecord", record.id, f"alarm {alarm_id}")
        return record

    def list_records(self, alarm_id: int) -> list[entities.TroubleshootingRecord]:
        with self._session_factory() as session:
            return repo.TroubleshootingRecordRepository(session).list_for_alarm(alarm_id)

    # -- export ----------------------------------------------------------
    def export_alarms(self, file_path: Path | str, alarms: list[entities.Alarm] | None = None) -> int:
        """Export alarms to CSV (UTF-8 with BOM, formula-injection safe)."""
        file_path = Path(file_path)
        if alarms is None:
            alarms = self.list_alarms()
        with self._session_factory() as session:
            record_counts = repo.TroubleshootingRecordRepository(session).counts_by_alarm()
        rows = []
        for alarm in alarms:
            rows.append(
                [
                    _sanitize_cell(alarm.alarm_code),
                    _sanitize_cell(alarm.description),
                    alarm.severity,
                    "" if alarm.machine_id is None else str(alarm.machine_id),
                    "" if alarm.station_id is None else str(alarm.station_id),
                    "" if alarm.device_id is None else str(alarm.device_id),
                    _sanitize_cell(alarm.root_cause),
                    _sanitize_cell(alarm.diagnostic_evidence),
                    _sanitize_cell(alarm.corrective_action),
                    _sanitize_cell(alarm.preventive_action),
                    "" if alarm.resolution_time_minutes is None else str(alarm.resolution_time_minutes),
                    _sanitize_cell(alarm.related_document),
                    str(record_counts.get(alarm.id, 0)),
                ]
            )
        with file_path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(EXPORT_HEADERS)
            writer.writerows(rows)
        with self._session_factory() as session:
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="EXPORT", entity_type="Alarm", entity_id=None,
                    details=f"{file_path.name}: {len(rows)} rows",
                )
            )
            session.commit()
        self._audit_write("EXPORT", "Alarm", None, f"{file_path.name}: {len(rows)} rows")
        return len(rows)
