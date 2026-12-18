"""I/O commissioning service: import, test records, export and summary.

Baseline is read-only with respect to real hardware: this service only stores
and checks data. It never activates outputs on a real machine.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from afet.domain import entities
from afet.domain.enums import IoTestStatus, IoType
from afet.domain.validation import ValidationError, validate_io_point
from afet.infrastructure.db import repositories as repo

logger = logging.getLogger(__name__)

IMPORT_COLUMNS = {
    "tag": "tag",
    "description": "description",
    "type": "io_type",
    "io type": "io_type",
    "plc address": "plc_address",
    "address": "plc_address",
    "terminal": "terminal",
    "module": "module",
    "channel": "channel",
    "device": "device",
    "expected state": "expected_state",
    "expected": "expected_state",
    "unit": "unit",
    "range min": "range_min",
    "range max": "range_max",
    "comment": "comment",
}

EXPORT_HEADERS = [
    "Tag",
    "Description",
    "Type",
    "PLC Address",
    "Terminal",
    "Module",
    "Channel",
    "Device",
    "Expected State",
    "Actual State",
    "Unit",
    "Range Min",
    "Range Max",
    "Status",
    "Comment",
    "Last Tested By",
    "Last Tested At",
]


@dataclass
class ImportResult:
    created: int = 0
    updated: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def total_ok(self) -> int:
        return self.created + self.updated


def _parse_float(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    return float(value)


class IoService:
    """Use cases for I/O commissioning."""

    def __init__(self, session_factory: sessionmaker[Session], audit_logger: logging.Logger):
        self._session_factory = session_factory
        self._audit = audit_logger

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        safe = str(details).replace("\r", "\\r").replace("\n", "\\n")
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, safe)

    # -- import ----------------------------------------------------------
    MAX_IMPORT_BYTES = 50 * 1024 * 1024  # 50 MB hardening cap for imported lists

    def import_io_list(self, station_id: int, file_path: Path | str) -> ImportResult:
        """Import an I/O list from CSV or Excel into a station.

        Row-level errors are collected and reported; the import continues.
        Existing tags in the same station are updated. Only fields whose
        columns are present in the file are overwritten; commissioning state
        (test status, actual state, comment) is always preserved.
        """
        file_path = Path(file_path)
        if file_path.is_file() and file_path.stat().st_size > self.MAX_IMPORT_BYTES:
            raise ValidationError(
                [f"File too large: {file_path.name} exceeds the {self.MAX_IMPORT_BYTES // (1024 * 1024)} MB import limit"]
            )
        rows, present = self._read_rows(file_path)
        if "tag" not in present:
            raise ValidationError(["Missing required column: Tag"])
        result = ImportResult()

        with self._session_factory() as session:
            station = repo.StationRepository(session).get(station_id)
            if station is None:
                raise ValidationError([f"Station {station_id} not found"])
            points = repo.IoPointRepository(session)
            devices = repo.DeviceRepository(session)
            device_lookup = {
                d.device_id: d.id
                for d in devices.list_by_parent("station_id", station_id)
            }
            seen_tags: set[str] = set()

            for row_number, raw in enumerate(rows, start=2):
                try:
                    point = self._row_to_point(raw, station_id, device_lookup)
                    errors = validate_io_point(point)
                    if errors:
                        raise ValidationError(errors)
                    if point.tag in seen_tags:
                        raise ValueError(f"duplicate tag '{point.tag}' in file")
                    seen_tags.add(point.tag)
                    existing = points.get_by_tag(station_id, point.tag)
                    if existing is not None:
                        merged = self._merge_point(existing, point, present)
                        points.update(merged)
                        result.updated += 1
                    else:
                        points.add(point)
                        result.created += 1
                except (ValidationError, ValueError) as error:
                    result.errors.append(f"Row {row_number}: {error}")

            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="IMPORT",
                    entity_type="IoPoint",
                    entity_id=station_id,
                    details=f"{file_path.name}: {result.created} created, {result.updated} updated, {len(result.errors)} errors",
                )
            )
            session.commit()

        self._audit_write(
            "IMPORT", "IoPoint", station_id,
            f"{file_path.name}: {result.created} created, {result.updated} updated, {len(result.errors)} errors",
        )
        return result

    @staticmethod
    def _merge_point(existing: entities.IoPoint, incoming: entities.IoPoint, present: set[str]) -> entities.IoPoint:
        """Overwrite only fields whose columns were present in the imported file."""
        merged = entities.IoPoint(**{**existing.__dict__})
        for field_name in present:
            if field_name in ("tag", "device"):
                continue
            setattr(merged, field_name, getattr(incoming, field_name))
        if "device" in present:
            merged.device_id = incoming.device_id
        merged.test_status = existing.test_status
        merged.actual_state = existing.actual_state
        merged.comment = existing.comment
        return merged

    def _read_rows(self, file_path: Path) -> tuple[list[dict[str, str]], set[str]]:
        suffix = file_path.suffix.lower()
        if suffix in (".xlsx", ".xlsm"):
            return self._read_excel(file_path)
        if suffix == ".csv":
            return self._read_csv(file_path)
        raise ValidationError([f"Unsupported file type: {suffix} (use .csv or .xlsx)"])

    @staticmethod
    def _present_fields(header: list[str]) -> set[str]:
        present: set[str] = set()
        for name in header:
            mapped = IMPORT_COLUMNS.get(name.strip().lower())
            if mapped:
                present.add(mapped)
        return present

    def _read_csv(self, file_path: Path) -> tuple[list[dict[str, str]], set[str]]:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                header = [name for name in (reader.fieldnames or []) if name]
                rows = [
                    dict(row)
                    for row in reader
                    if any((value or "").strip() for value in row.values() if value is not None)
                ]
        except UnicodeDecodeError as error:
            raise ValidationError([f"Cannot decode {file_path.name}: {error}"]) from error
        return rows, self._present_fields(header)

    def _read_excel(self, file_path: Path) -> tuple[list[dict[str, str]], set[str]]:
        try:
            from openpyxl import load_workbook
        except ImportError as error:  # pragma: no cover - depends on environment
            raise ValidationError(["openpyxl is not installed; Excel import unavailable"]) from error
        workbook = load_workbook(file_path, read_only=True, data_only=True)
        try:
            sheet = workbook.active
            rows_iter = sheet.iter_rows(values_only=True)
            try:
                header = [str(cell).strip() if cell is not None else "" for cell in next(rows_iter)]
            except StopIteration:
                return [], set()
            rows: list[dict[str, str]] = []
            for values in rows_iter:
                if values is None or all(value is None for value in values):
                    continue
                row = {}
                for index, cell in enumerate(values):
                    if index < len(header) and header[index]:
                        row[header[index]] = self._cell_to_text(cell)
                rows.append(row)
        finally:
            workbook.close()
        return rows, self._present_fields(header)

    @staticmethod
    def _cell_to_text(cell: object) -> str:
        """Normalize an Excel cell to text; whole-number floats become integers."""
        if cell is None:
            return ""
        if isinstance(cell, float) and cell.is_integer():
            return str(int(cell))
        return str(cell)

    def _row_to_point(
        self, raw: dict[str, str], station_id: int, device_lookup: dict[str, int]
    ) -> entities.IoPoint:
        normalized: dict[str, str] = {}
        for key, value in raw.items():
            if key is None:
                continue
            mapped = IMPORT_COLUMNS.get(str(key).strip().lower())
            if mapped:
                normalized[mapped] = str(value).strip() if value is not None else ""

        io_type = normalized.get("io_type", "").upper() or IoType.DI.value
        if io_type not in {t.value for t in IoType}:
            raise ValueError(f"invalid I/O type '{io_type}'")

        device_ref = normalized.get("device", "")
        device_id = None
        if device_ref:
            device_id = device_lookup.get(device_ref)
            if device_id is None:
                raise ValueError(f"unknown device '{device_ref}' in station")

        return entities.IoPoint(
            station_id=station_id,
            tag=normalized.get("tag", ""),
            description=normalized.get("description", ""),
            io_type=io_type,
            plc_address=normalized.get("plc_address", ""),
            terminal=normalized.get("terminal", ""),
            module=normalized.get("module", ""),
            channel=normalized.get("channel", ""),
            device_id=device_id,
            expected_state=normalized.get("expected_state", ""),
            unit=normalized.get("unit", ""),
            range_min=_parse_float(normalized.get("range_min", "")),
            range_max=_parse_float(normalized.get("range_max", "")),
            comment=normalized.get("comment", ""),
        )

    # -- queries ---------------------------------------------------------
    def list_points(
        self,
        station_id: int | None = None,
        text: str = "",
        io_type: str = "",
        module: str = "",
        status: str = "",
    ) -> list[entities.IoPoint]:
        with self._session_factory() as session:
            return repo.IoPointRepository(session).search(station_id, text, io_type, module, status)

    def list_modules(self, station_id: int) -> list[str]:
        with self._session_factory() as session:
            return repo.IoPointRepository(session).modules(station_id)

    def get_point(self, point_id: int) -> entities.IoPoint | None:
        with self._session_factory() as session:
            return repo.IoPointRepository(session).get(point_id)

    def summary(self, station_id: int | None = None) -> dict[str, int]:
        """Count I/O points per test status (single GROUP BY query)."""
        counts = {status.value: 0 for status in IoTestStatus}
        with self._session_factory() as session:
            for status, count in repo.IoPointRepository(session).status_counts(station_id).items():
                counts[status] = count
        return counts

    # -- test records ----------------------------------------------------
    def record_test(
        self,
        point_id: int,
        status: str,
        actual_value: str = "",
        comment: str = "",
        tested_by: str = "",
        evidence_path: str = "",
    ) -> entities.IoTestResult:
        """Record a test result and update the point's status."""
        if status not in {s.value for s in IoTestStatus}:
            raise ValidationError([f"Invalid test status: {status}"])
        with self._session_factory() as session:
            points = repo.IoPointRepository(session)
            point = points.get(point_id)
            if point is None:
                raise ValidationError([f"I/O point {point_id} not found"])
            result = repo.IoTestResultRepository(session).add(
                entities.IoTestResult(
                    io_point_id=point_id,
                    status=status,
                    actual_value=actual_value,
                    comment=comment,
                    evidence_path=evidence_path,
                    tested_by=tested_by,
                    tested_at=datetime.now(timezone.utc),
                )
            )
            point.test_status = status
            if actual_value:
                point.actual_state = actual_value
            if comment:
                point.comment = comment
            points.update(point)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="TEST",
                    entity_type="IoPoint",
                    entity_id=point_id,
                    details=f"{point.tag}: {status}",
                )
            )
            session.commit()
        self._audit_write("TEST", "IoPoint", point_id, f"{point.tag}: {status}")
        return result

    def list_test_results(self, point_id: int) -> list[entities.IoTestResult]:
        with self._session_factory() as session:
            return repo.IoTestResultRepository(session).list_for_point(point_id)

    def delete_point(self, point_id: int) -> None:
        with self._session_factory() as session:
            repo.IoPointRepository(session).soft_delete(point_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE",
                    entity_type="IoPoint",
                    entity_id=point_id,
                    details="soft delete",
                )
            )
            session.commit()
        self._audit_write("DELETE", "IoPoint", point_id, "soft delete")

    # -- export ----------------------------------------------------------
    @staticmethod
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

    @staticmethod
    def _format_number(value: float | None) -> str:
        if value is None:
            return ""
        return str(int(value)) if float(value).is_integer() else str(value)

    def _export_rows(self, points: list[entities.IoPoint]) -> list[list[str]]:
        rows: list[list[str]] = []
        with self._session_factory() as session:
            latest = repo.IoTestResultRepository(session).latest_for_points(
                [point.id for point in points]
            )
            devices = {d.id: d.device_id for d in repo.DeviceRepository(session).list_all()}
            for point in points:
                last = latest.get(point.id)
                rows.append(
                    [
                        self._sanitize_cell(point.tag),
                        self._sanitize_cell(point.description),
                        point.io_type,
                        self._sanitize_cell(point.plc_address),
                        self._sanitize_cell(point.terminal),
                        self._sanitize_cell(point.module),
                        self._sanitize_cell(point.channel),
                        self._sanitize_cell(devices.get(point.device_id, "") if point.device_id else ""),
                        self._sanitize_cell(point.expected_state),
                        self._sanitize_cell(point.actual_state),
                        self._sanitize_cell(point.unit),
                        self._format_number(point.range_min),
                        self._format_number(point.range_max),
                        point.test_status,
                        self._sanitize_cell(point.comment),
                        self._sanitize_cell(last.tested_by if last else ""),
                        last.tested_at.strftime("%Y-%m-%d %H:%M:%S") if last and last.tested_at else "",
                    ]
                )
        return rows

    def export_results(self, file_path: Path | str, station_id: int | None = None) -> int:
        """Export I/O points with their latest test result to CSV or Excel."""
        file_path = Path(file_path)
        points = self.list_points(station_id=station_id)
        rows = self._export_rows(points)
        suffix = file_path.suffix.lower()
        if suffix in (".xlsx", ".xlsm"):
            self._write_excel(file_path, rows)
        elif suffix == ".csv":
            with file_path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(EXPORT_HEADERS)
                writer.writerows(rows)
        else:
            raise ValidationError([f"Unsupported file type: {suffix} (use .csv or .xlsx)"])
        with self._session_factory() as session:
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="EXPORT",
                    entity_type="IoPoint",
                    entity_id=station_id,
                    details=f"{file_path.name}: {len(rows)} rows",
                )
            )
            session.commit()
        self._audit_write("EXPORT", "IoPoint", station_id, f"{file_path.name}: {len(rows)} rows")
        return len(rows)

    def _write_excel(self, file_path: Path, rows: list[list[str]]) -> None:
        try:
            from openpyxl import Workbook
        except ImportError as error:  # pragma: no cover - depends on environment
            raise ValidationError(["openpyxl is not installed; Excel export unavailable"]) from error
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "IO Results"
        sheet.append(EXPORT_HEADERS)
        for row in rows:
            sheet.append(row)
        workbook.save(file_path)
