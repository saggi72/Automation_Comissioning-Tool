"""SQLAlchemy repositories for the project/machine hierarchy.

All queries exclude soft-deleted rows. Deletes are soft deletes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from afet.domain import entities
from afet.infrastructure.db import models

T = TypeVar("T")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BaseRepository(Generic[T]):
    """Generic repository with CRUD and soft delete for a model/entity pair."""

    model: type
    entity: type

    def __init__(self, session: Session):
        self.session = session

    # -- mapping ---------------------------------------------------------
    def _to_entity(self, row) -> T:
        data = {
            column.name: getattr(row, column.name)
            for column in row.__table__.columns
            if column.name != "deleted_at"
        }
        return self.entity(**data)

    def _apply_entity(self, row, entity: T) -> None:
        for column in row.__table__.columns:
            if column.name in ("id", "created_at", "updated_at", "deleted_at"):
                continue
            setattr(row, column.name, getattr(entity, column.name))

    # -- queries ---------------------------------------------------------
    def _active(self):
        return select(self.model).where(self.model.deleted_at.is_(None))

    def get(self, entity_id: int) -> T | None:
        row = self.session.get(self.model, entity_id)
        if row is None or row.deleted_at is not None:
            return None
        return self._to_entity(row)

    def list_all(self) -> list[T]:
        rows = self.session.scalars(self._active().order_by(self.model.id)).all()
        return [self._to_entity(row) for row in rows]

    def list_by_parent(self, parent_field: str, parent_id: int) -> list[T]:
        column = getattr(self.model, parent_field)
        rows = self.session.scalars(
            self._active().where(column == parent_id).order_by(self.model.id)
        ).all()
        return [self._to_entity(row) for row in rows]

    def count(self) -> int:
        from sqlalchemy import func

        return self.session.scalar(select(func.count()).select_from(self.model).where(self.model.deleted_at.is_(None))) or 0

    # -- mutations -------------------------------------------------------
    def add(self, entity: T) -> T:
        row = self.model()
        self._apply_entity(row, entity)
        self.session.add(row)
        self.session.flush()
        return self._to_entity(row)

    def update(self, entity: T) -> T:
        if entity.id is None:
            raise ValueError("Cannot update an entity without id")
        row = self.session.get(self.model, entity.id)
        if row is None or row.deleted_at is not None:
            raise LookupError(f"{self.model.__name__} {entity.id} not found")
        self._apply_entity(row, entity)
        row.updated_at = _utcnow()
        self.session.flush()
        return self._to_entity(row)

    def soft_delete(self, entity_id: int) -> None:
        row = self.session.get(self.model, entity_id)
        if row is None or row.deleted_at is not None:
            raise LookupError(f"{self.model.__name__} {entity_id} not found")
        now = _utcnow()
        row.deleted_at = now
        row.updated_at = now
        self.session.flush()


class ProjectRepository(BaseRepository[entities.Project]):
    model = models.ProjectModel
    entity = entities.Project


class PlantRepository(BaseRepository[entities.Plant]):
    model = models.PlantModel
    entity = entities.Plant


class ProductionLineRepository(BaseRepository[entities.ProductionLine]):
    model = models.ProductionLineModel
    entity = entities.ProductionLine


class MachineRepository(BaseRepository[entities.Machine]):
    model = models.MachineModel
    entity = entities.Machine


class StationRepository(BaseRepository[entities.Station]):
    model = models.StationModel
    entity = entities.Station


class DeviceRepository(BaseRepository[entities.Device]):
    model = models.DeviceModel
    entity = entities.Device

    def search(
        self,
        text: str = "",
        device_type: str = "",
        station_id: int | None = None,
    ) -> list[entities.Device]:
        """Search devices by text (name/device_id/manufacturer/model), type and station."""
        query = self._active()
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.DeviceModel.name.ilike(pattern, escape="\\")
                | models.DeviceModel.device_id.ilike(pattern, escape="\\")
                | models.DeviceModel.manufacturer.ilike(pattern, escape="\\")
                | models.DeviceModel.model.ilike(pattern, escape="\\")
            )
        if device_type:
            query = query.where(models.DeviceModel.device_type == device_type)
        if station_id is not None:
            query = query.where(models.DeviceModel.station_id == station_id)
        rows = self.session.scalars(query.order_by(models.DeviceModel.id)).all()
        return [self._to_entity(row) for row in rows]

    def get_by_device_id(self, device_id: str) -> entities.Device | None:
        """Find an active device by its business Device ID."""
        row = self.session.scalars(
            self._active().where(models.DeviceModel.device_id == device_id)
        ).first()
        return self._to_entity(row) if row else None


class DeviceDocumentRepository(BaseRepository[entities.DeviceDocument]):
    model = models.DeviceDocumentModel
    entity = entities.DeviceDocument


class MaintenanceRecordRepository(BaseRepository[entities.MaintenanceRecord]):
    model = models.MaintenanceRecordModel
    entity = entities.MaintenanceRecord


class AuditLogRepository(BaseRepository[entities.AuditLog]):
    model = models.AuditLogModel
    entity = entities.AuditLog

    def recent(self, limit: int = 50) -> list[entities.AuditLog]:
        rows = self.session.scalars(
            self._active().order_by(models.AuditLogModel.id.desc()).limit(limit)
        ).all()
        return [self._to_entity(row) for row in rows]


class IoPointRepository(BaseRepository[entities.IoPoint]):
    model = models.IoPointModel
    entity = entities.IoPoint

    def search(
        self,
        station_id: int | None = None,
        text: str = "",
        io_type: str = "",
        module: str = "",
        status: str = "",
    ) -> list[entities.IoPoint]:
        """Search I/O points by station, text, type, module and test status."""
        query = self._active()
        if station_id is not None:
            query = query.where(models.IoPointModel.station_id == station_id)
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.IoPointModel.tag.ilike(pattern, escape="\\")
                | models.IoPointModel.description.ilike(pattern, escape="\\")
                | models.IoPointModel.plc_address.ilike(pattern, escape="\\")
            )
        if io_type:
            query = query.where(models.IoPointModel.io_type == io_type)
        if module:
            query = query.where(models.IoPointModel.module == module)
        if status:
            query = query.where(models.IoPointModel.test_status == status)
        rows = self.session.scalars(query.order_by(models.IoPointModel.tag)).all()
        return [self._to_entity(row) for row in rows]

    def get_by_tag(self, station_id: int, tag: str) -> entities.IoPoint | None:
        row = self.session.scalars(
            self._active().where(
                models.IoPointModel.station_id == station_id,
                models.IoPointModel.tag == tag,
            )
        ).first()
        return self._to_entity(row) if row else None

    def modules(self, station_id: int) -> list[str]:
        """Distinct module names for a station."""
        rows = self.session.scalars(
            select(models.IoPointModel.module)
            .where(
                models.IoPointModel.deleted_at.is_(None),
                models.IoPointModel.station_id == station_id,
                models.IoPointModel.module != "",
            )
            .distinct()
            .order_by(models.IoPointModel.module)
        ).all()
        return list(rows)

    def status_counts(self, station_id: int | None = None) -> dict[str, int]:
        """Count active I/O points per test status (single GROUP BY query)."""
        from sqlalchemy import func

        query = (
            select(models.IoPointModel.test_status, func.count())
            .where(models.IoPointModel.deleted_at.is_(None))
            .group_by(models.IoPointModel.test_status)
        )
        if station_id is not None:
            query = query.where(models.IoPointModel.station_id == station_id)
        return {status: count for status, count in self.session.execute(query).all()}


class IoTestResultRepository(BaseRepository[entities.IoTestResult]):
    model = models.IoTestResultModel
    entity = entities.IoTestResult

    def list_for_point(self, io_point_id: int) -> list[entities.IoTestResult]:
        rows = self.session.scalars(
            self._active()
            .where(models.IoTestResultModel.io_point_id == io_point_id)
            .order_by(models.IoTestResultModel.id.desc())
        ).all()
        return [self._to_entity(row) for row in rows]

    def latest_for_points(self, point_ids: list[int]) -> dict[int, entities.IoTestResult]:
        """Return the newest active test result per point in one query."""
        if not point_ids:
            return {}
        rows = self.session.scalars(
            self._active()
            .where(models.IoTestResultModel.io_point_id.in_(point_ids))
            .order_by(models.IoTestResultModel.id.desc())
        ).all()
        latest: dict[int, entities.IoTestResult] = {}
        for row in rows:
            if row.io_point_id not in latest:
                latest[row.io_point_id] = self._to_entity(row)
        return latest


class BackupRepository(BaseRepository[entities.Backup]):
    model = models.BackupModel
    entity = entities.Backup

    def search(self, text: str = "", category: str = "") -> list[entities.Backup]:
        """Search backups by text (name/description) and category."""
        query = self._active()
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.BackupModel.name.ilike(pattern, escape="\\")
                | models.BackupModel.description.ilike(pattern, escape="\\")
            )
        if category:
            query = query.where(models.BackupModel.category == category)
        rows = self.session.scalars(query.order_by(models.BackupModel.name)).all()
        return [self._to_entity(row) for row in rows]


class BackupVersionRepository(BaseRepository[entities.BackupVersion]):
    model = models.BackupVersionModel
    entity = entities.BackupVersion

    def list_for_backup(self, backup_id: int) -> list[entities.BackupVersion]:
        rows = self.session.scalars(
            self._active()
            .where(models.BackupVersionModel.backup_id == backup_id)
            .order_by(models.BackupVersionModel.version_number.desc())
        ).all()
        return [self._to_entity(row) for row in rows]

    def next_version_number(self, backup_id: int) -> int:
        from sqlalchemy import func

        current = self.session.scalar(
            select(func.max(models.BackupVersionModel.version_number)).where(
                models.BackupVersionModel.backup_id == backup_id,
                models.BackupVersionModel.deleted_at.is_(None),
            )
        )
        return (current or 0) + 1


class AlarmRepository(BaseRepository[entities.Alarm]):
    model = models.AlarmModel
    entity = entities.Alarm

    def search(
        self,
        text: str = "",
        machine_id: int | None = None,
        device_id: int | None = None,
        severity: str = "",
    ) -> list[entities.Alarm]:
        """Search alarms by text (code/description/root cause) and filters."""
        query = self._active()
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.AlarmModel.alarm_code.ilike(pattern, escape="\\")
                | models.AlarmModel.description.ilike(pattern, escape="\\")
                | models.AlarmModel.root_cause.ilike(pattern, escape="\\")
            )
        if machine_id is not None:
            query = query.where(models.AlarmModel.machine_id == machine_id)
        if device_id is not None:
            query = query.where(models.AlarmModel.device_id == device_id)
        if severity:
            query = query.where(models.AlarmModel.severity == severity)
        rows = self.session.scalars(query.order_by(models.AlarmModel.alarm_code)).all()
        return [self._to_entity(row) for row in rows]


class TroubleshootingRecordRepository(BaseRepository[entities.TroubleshootingRecord]):
    model = models.TroubleshootingRecordModel
    entity = entities.TroubleshootingRecord

    def list_for_alarm(self, alarm_id: int) -> list[entities.TroubleshootingRecord]:
        rows = self.session.scalars(
            self._active()
            .where(models.TroubleshootingRecordModel.alarm_id == alarm_id)
            .order_by(models.TroubleshootingRecordModel.id.desc())
        ).all()
        return [self._to_entity(row) for row in rows]

    def counts_by_alarm(self) -> dict[int, int]:
        """Count active records per alarm in one GROUP BY query."""
        from sqlalchemy import func

        query = (
            select(models.TroubleshootingRecordModel.alarm_id, func.count())
            .where(models.TroubleshootingRecordModel.deleted_at.is_(None))
            .group_by(models.TroubleshootingRecordModel.alarm_id)
        )
        return {alarm_id: count for alarm_id, count in self.session.execute(query).all()}


class ChecklistRepository(BaseRepository[entities.Checklist]):
    model = models.ChecklistModel
    entity = entities.Checklist

    def search(
        self,
        text: str = "",
        checklist_type: str = "",
        machine_id: int | None = None,
    ) -> list[entities.Checklist]:
        """Search checklists by text (name/description), type and machine."""
        query = self._active()
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.ChecklistModel.name.ilike(pattern, escape="\\")
                | models.ChecklistModel.description.ilike(pattern, escape="\\")
            )
        if checklist_type:
            query = query.where(models.ChecklistModel.checklist_type == checklist_type)
        if machine_id is not None:
            query = query.where(models.ChecklistModel.machine_id == machine_id)
        rows = self.session.scalars(query.order_by(models.ChecklistModel.id.desc())).all()
        return [self._to_entity(row) for row in rows]


class ChecklistItemRepository(BaseRepository[entities.ChecklistItem]):
    model = models.ChecklistItemModel
    entity = entities.ChecklistItem

    def list_for_checklist(self, checklist_id: int) -> list[entities.ChecklistItem]:
        rows = self.session.scalars(
            self._active()
            .where(models.ChecklistItemModel.checklist_id == checklist_id)
            .order_by(models.ChecklistItemModel.id)
        ).all()
        return [self._to_entity(row) for row in rows]

    def status_counts(self, checklist_id: int) -> dict[str, int]:
        """Count active items per status in one GROUP BY query."""
        from sqlalchemy import func

        query = (
            select(models.ChecklistItemModel.status, func.count())
            .where(
                models.ChecklistItemModel.deleted_at.is_(None),
                models.ChecklistItemModel.checklist_id == checklist_id,
            )
            .group_by(models.ChecklistItemModel.status)
        )
        return {status: count for status, count in self.session.execute(query).all()}


class ProductionRecordRepository(BaseRepository[entities.ProductionRecord]):
    model = models.ProductionRecordModel
    entity = entities.ProductionRecord

    def list_for_machine(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> list[entities.ProductionRecord]:
        query = self._active()
        if machine_id is not None:
            query = query.where(models.ProductionRecordModel.machine_id == machine_id)
        if date_from:
            query = query.where(models.ProductionRecordModel.record_date >= date_from)
        if date_to:
            query = query.where(models.ProductionRecordModel.record_date <= date_to)
        rows = self.session.scalars(query.order_by(models.ProductionRecordModel.record_date)).all()
        return [self._to_entity(row) for row in rows]


class DowntimeEventRepository(BaseRepository[entities.DowntimeEvent]):
    model = models.DowntimeEventModel
    entity = entities.DowntimeEvent

    def list_for_machine(
        self,
        machine_id: int | None = None,
        date_from: str = "",
        date_to: str = "",
    ) -> list[entities.DowntimeEvent]:
        query = self._active()
        if machine_id is not None:
            query = query.where(models.DowntimeEventModel.machine_id == machine_id)
        if date_from:
            query = query.where(models.DowntimeEventModel.record_date >= date_from)
        if date_to:
            query = query.where(models.DowntimeEventModel.record_date <= date_to)
        rows = self.session.scalars(query.order_by(models.DowntimeEventModel.record_date)).all()
        return [self._to_entity(row) for row in rows]


class KnowledgeDocumentRepository(BaseRepository[entities.KnowledgeDocument]):
    model = models.KnowledgeDocumentModel
    entity = entities.KnowledgeDocument

    def search(
        self,
        text: str = "",
        category: str = "",
        machine_id: int | None = None,
        device_id: int | None = None,
    ) -> list[entities.KnowledgeDocument]:
        """Search documents by text (title/tags/description), category and links."""
        query = self._active()
        if text:
            escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(
                models.KnowledgeDocumentModel.title.ilike(pattern, escape="\\")
                | models.KnowledgeDocumentModel.tags.ilike(pattern, escape="\\")
                | models.KnowledgeDocumentModel.description.ilike(pattern, escape="\\")
            )
        if category:
            query = query.where(models.KnowledgeDocumentModel.category == category)
        if machine_id is not None:
            query = query.where(models.KnowledgeDocumentModel.machine_id == machine_id)
        if device_id is not None:
            query = query.where(models.KnowledgeDocumentModel.device_id == device_id)
        rows = self.session.scalars(query.order_by(models.KnowledgeDocumentModel.id.desc())).all()
        return [self._to_entity(row) for row in rows]
