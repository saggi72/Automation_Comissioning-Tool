"""Production analyzer service.

Imports production data and downtime events from CSV/Excel, then computes
OEE (Availability × Performance × Quality), UPH, MTBF, MTTR, downtime
Pareto and cycle-time distribution from real stored data.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from afet.domain import entities
from afet.domain.validation import (
    ValidationError,
    validate_downtime_event,
    validate_production_record,
)
from afet.infrastructure.db import repositories as repo

PRODUCTION_COLUMNS = {
    "date": "record_date",
    "planned minutes": "planned_minutes",
    "planned": "planned_minutes",
    "run minutes": "run_minutes",
    "run": "run_minutes",
    "downtime minutes": "downtime_minutes",
    "downtime": "downtime_minutes",
    "units produced": "units_produced",
    "units": "units_produced",
    "good units": "good_units",
    "good": "good_units",
    "ideal cycle time": "ideal_cycle_time_s",
    "ideal cycle time (s)": "ideal_cycle_time_s",
    "ideal cycle": "ideal_cycle_time_s",
}

DOWNTIME_COLUMNS = {
    "date": "record_date",
    "reason": "reason",
    "duration minutes": "duration_minutes",
    "duration": "duration_minutes",
}


@dataclass
class ImportResult:
    """Outcome of a production data import."""

    created: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass
class OeeSummary:
    """Aggregated production KPIs for a machine and date range."""

    availability: float = 0.0
    performance: float = 0.0
    quality: float = 0.0
    oee: float = 0.0
    uph: float = 0.0
    total_units: int = 0
    good_units: int = 0
    planned_minutes: float = 0.0
    run_minutes: float = 0.0
    downtime_minutes: float = 0.0
    records: int = 0


@dataclass
class MtbfMttr:
    """Mean time between failures and mean time to repair, in minutes."""

    mtbf_minutes: float = 0.0
    mttr_minutes: float = 0.0
    failures: int = 0


class ProductionService:
    """Use cases for production data analysis."""

    MAX_IMPORT_BYTES = 50 * 1024 * 1024

    def __init__(self, session_factory, audit_logger: logging.Logger):
        self._session_factory = session_factory
        self._audit = audit_logger

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        safe = str(details).replace("\r", "\\r").replace("\n", "\\n")
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, safe)

    # -- import ----------------------------------------------------------
    def import_production_data(self, machine_id: int, file_path: Path | str) -> ImportResult:
        """Import production records from CSV or Excel into a machine."""
        file_path = Path(file_path)
        if file_path.is_file() and file_path.stat().st_size > self.MAX_IMPORT_BYTES:
            raise ValidationError([f"File too large: {file_path.name} exceeds the import limit"])
        rows, present = self._read_rows(file_path, PRODUCTION_COLUMNS)
        required = {"record_date", "planned_minutes", "run_minutes", "units_produced", "good_units"}
        missing = required - present
        if missing:
            raise ValidationError([f"Missing required column(s): {', '.join(sorted(missing))}"])
        result = ImportResult()
        with self._session_factory() as session:
            if repo.MachineRepository(session).get(machine_id) is None:
                raise ValidationError([f"Machine {machine_id} not found"])
            records = repo.ProductionRecordRepository(session)
            for row_number, raw in enumerate(rows, start=2):
                try:
                    record = entities.ProductionRecord(
                        machine_id=machine_id,
                        record_date=str(raw.get("record_date", "")).strip(),
                        planned_minutes=_to_float(raw.get("planned_minutes")),
                        run_minutes=_to_float(raw.get("run_minutes")),
                        downtime_minutes=_to_float(raw.get("downtime_minutes")),
                        units_produced=_to_int(raw.get("units_produced")),
                        good_units=_to_int(raw.get("good_units")),
                        ideal_cycle_time_s=_to_float(raw.get("ideal_cycle_time_s")),
                    )
                    errors = validate_production_record(record)
                    if errors:
                        raise ValidationError(errors)
                    records.add(record)
                    result.created += 1
                except (ValidationError, ValueError) as error:
                    result.errors.append(f"Row {row_number}: {error}")
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="IMPORT", entity_type="ProductionRecord", entity_id=machine_id,
                    details=f"{file_path.name}: {result.created} created, {len(result.errors)} errors",
                )
            )
            session.commit()
        self._audit_write(
            "IMPORT", "ProductionRecord", machine_id,
            f"{file_path.name}: {result.created} created, {len(result.errors)} errors",
        )
        return result

    def import_downtime_events(self, machine_id: int, file_path: Path | str) -> ImportResult:
        """Import downtime events from CSV or Excel into a machine."""
        file_path = Path(file_path)
        if file_path.is_file() and file_path.stat().st_size > self.MAX_IMPORT_BYTES:
            raise ValidationError([f"File too large: {file_path.name} exceeds the import limit"])
        rows, present = self._read_rows(file_path, DOWNTIME_COLUMNS)
        required = {"record_date", "reason", "duration_minutes"}
        missing = required - present
        if missing:
            raise ValidationError([f"Missing required column(s): {', '.join(sorted(missing))}"])
        result = ImportResult()
        with self._session_factory() as session:
            if repo.MachineRepository(session).get(machine_id) is None:
                raise ValidationError([f"Machine {machine_id} not found"])
            events = repo.DowntimeEventRepository(session)
            for row_number, raw in enumerate(rows, start=2):
                try:
                    event = entities.DowntimeEvent(
                        machine_id=machine_id,
                        record_date=str(raw.get("record_date", "")).strip(),
                        reason=str(raw.get("reason", "")).strip(),
                        duration_minutes=_to_float(raw.get("duration_minutes")),
                    )
                    errors = validate_downtime_event(event)
                    if errors:
                        raise ValidationError(errors)
                    events.add(event)
                    result.created += 1
                except (ValidationError, ValueError) as error:
                    result.errors.append(f"Row {row_number}: {error}")
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="IMPORT", entity_type="DowntimeEvent", entity_id=machine_id,
                    details=f"{file_path.name}: {result.created} created, {len(result.errors)} errors",
                )
            )
            session.commit()
        self._audit_write(
            "IMPORT", "DowntimeEvent", machine_id,
            f"{file_path.name}: {result.created} created, {len(result.errors)} errors",
        )
        return result

    # -- analysis --------------------------------------------------------
    def oee_summary(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> OeeSummary:
        """Aggregate OEE components over the selected records."""
        with self._session_factory() as session:
            records = repo.ProductionRecordRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
        summary = OeeSummary(records=len(records))
        if not records:
            return summary
        summary.planned_minutes = sum(r.planned_minutes for r in records)
        summary.run_minutes = sum(r.run_minutes for r in records)
        summary.downtime_minutes = sum(r.downtime_minutes for r in records)
        summary.total_units = sum(r.units_produced for r in records)
        summary.good_units = sum(r.good_units for r in records)
        ideal_seconds = sum(r.ideal_cycle_time_s * r.units_produced for r in records)

        if summary.planned_minutes > 0:
            summary.availability = summary.run_minutes / summary.planned_minutes
        if summary.run_minutes > 0:
            summary.performance = (ideal_seconds / 60.0) / summary.run_minutes
        if summary.total_units > 0:
            summary.quality = summary.good_units / summary.total_units
        summary.oee = summary.availability * summary.performance * summary.quality
        if summary.run_minutes > 0:
            summary.uph = summary.total_units / (summary.run_minutes / 60.0)
        return summary

    def mtbf_mttr(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> MtbfMttr:
        """Mean time between failures and mean time to repair from downtime events."""
        with self._session_factory() as session:
            events = repo.DowntimeEventRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
            records = repo.ProductionRecordRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
        result = MtbfMttr(failures=len(events))
        if not events:
            return result
        total_downtime = sum(e.duration_minutes for e in events)
        result.mttr_minutes = total_downtime / len(events)
        total_run = sum(r.run_minutes for r in records)
        if total_run > 0:
            result.mtbf_minutes = total_run / len(events)
        return result

    def downtime_pareto(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> list[tuple[str, float]]:
        """Downtime minutes grouped by reason, sorted descending (Pareto)."""
        with self._session_factory() as session:
            events = repo.DowntimeEventRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
        totals: dict[str, float] = {}
        for event in events:
            totals[event.reason] = totals.get(event.reason, 0.0) + event.duration_minutes
        return sorted(totals.items(), key=lambda item: item[1], reverse=True)

    def cycle_time_distribution(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> list[tuple[str, float]]:
        """Actual cycle time (seconds per unit) per record date."""
        with self._session_factory() as session:
            records = repo.ProductionRecordRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
        points: list[tuple[str, float]] = []
        for record in records:
            if record.units_produced > 0:
                cycle_seconds = (record.run_minutes * 60.0) / record.units_produced
                points.append((record.record_date, round(cycle_seconds, 2)))
        return points

    def oee_trend(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> list[tuple[str, float]]:
        """Daily OEE values for the trend chart."""
        with self._session_factory() as session:
            records = repo.ProductionRecordRepository(session).list_for_machine(
                machine_id, date_from, date_to
            )
        by_date: dict[str, list[entities.ProductionRecord]] = {}
        for record in records:
            by_date.setdefault(record.record_date, []).append(record)
        trend: list[tuple[str, float]] = []
        for date in sorted(by_date):
            day_records = by_date[date]
            planned = sum(r.planned_minutes for r in day_records)
            run = sum(r.run_minutes for r in day_records)
            units = sum(r.units_produced for r in day_records)
            good = sum(r.good_units for r in day_records)
            ideal = sum(r.ideal_cycle_time_s * r.units_produced for r in day_records)
            availability = run / planned if planned > 0 else 0.0
            performance = (ideal / 60.0) / run if run > 0 else 0.0
            quality = good / units if units > 0 else 0.0
            trend.append((date, round(availability * performance * quality, 4)))
        return trend

    # -- file reading ----------------------------------------------------
    @staticmethod
    def _read_rows(file_path: Path, column_map: dict[str, str]) -> tuple[list[dict[str, str]], set[str]]:
        suffix = file_path.suffix.lower()
        if suffix in (".xlsx", ".xlsm"):
            raw_rows = _read_excel_rows(file_path)
        elif suffix == ".csv":
            raw_rows = _read_csv_rows(file_path)
        else:
            raise ValidationError([f"Unsupported file type: {suffix} (use .csv or .xlsx)"])
        if not raw_rows:
            raise ValidationError(["File is empty"])
        header = [str(cell).strip().lower() for cell in raw_rows[0]]
        mapped = [column_map.get(name) for name in header]
        present = {name for name in mapped if name}
        rows: list[dict[str, str]] = []
        for raw in raw_rows[1:]:
            if not any(str(cell).strip() for cell in raw):
                continue
            row: dict[str, str] = {}
            for index, key in enumerate(mapped):
                if key and index < len(raw):
                    row[key] = str(raw[index]).strip()
            rows.append(row)
        return rows, present


def _read_csv_rows(file_path: Path) -> list[list[str]]:
    try:
        with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [row for row in csv.reader(handle)]
    except UnicodeDecodeError as error:
        raise ValidationError([f"Cannot decode {file_path.name}: {error}"]) from error


def _read_excel_rows(file_path: Path) -> list[list[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError as error:  # pragma: no cover - depends on environment
        raise ValidationError(["openpyxl is not installed; Excel import unavailable"]) from error
    workbook = load_workbook(file_path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        return [[_cell_to_text(cell) for cell in row] for row in sheet.iter_rows(values_only=True)]
    finally:
        workbook.close()


def _cell_to_text(cell: object) -> str:
    if cell is None:
        return ""
    if isinstance(cell, datetime):
        return cell.date().isoformat()
    if isinstance(cell, date):
        return cell.isoformat()
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    return str(cell)


def _to_float(value: object) -> float:
    text = str(value or "").strip().replace(",", ".")
    if not text:
        return 0.0
    return float(text)


def _to_int(value: object) -> int:
    text = str(value or "").strip().replace(",", ".")
    if not text:
        return 0
    return int(float(text))
