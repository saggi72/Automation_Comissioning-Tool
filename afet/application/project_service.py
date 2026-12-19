"""Project/machine hierarchy services.

Each service wraps repositories in a transaction, validates input and writes
an audit log entry for every data-changing operation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from afet.domain import entities
from afet.domain.validation import ValidationError, validate_device, validate_required
from afet.infrastructure.db import repositories as repo

logger = logging.getLogger(__name__)


@dataclass
class DashboardStats:
    projects: int = 0
    plants: int = 0
    lines: int = 0
    machines: int = 0
    stations: int = 0
    devices: int = 0


@dataclass
class HierarchySnapshot:
    """All hierarchy rows loaded in one pass (six queries total)."""

    projects: list[entities.Project]
    plants: list[entities.Plant]
    lines: list[entities.ProductionLine]
    machines: list[entities.Machine]
    stations: list[entities.Station]
    devices: list[entities.Device]


class ProjectService:
    """Use cases for the project/machine hierarchy."""

    def __init__(self, session_factory: sessionmaker[Session], audit_logger: logging.Logger):
        self._session_factory = session_factory
        self._audit = audit_logger

    # -- helpers ---------------------------------------------------------
    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        safe = str(details).replace("\r", "\\r").replace("\n", "\\n")
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, safe)

    def _create(self, repository_cls, entity, entity_type: str):
        with self._session_factory() as session:
            created = repository_cls(session).add(entity)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE",
                    entity_type=entity_type,
                    entity_id=created.id,
                    details=getattr(created, "name", "") or getattr(created, "device_id", ""),
                )
            )
            session.commit()
        self._audit_write("CREATE", entity_type, created.id, getattr(created, "name", ""))
        return created

    def _update(self, repository_cls, entity, entity_type: str):
        with self._session_factory() as session:
            updated = repository_cls(session).update(entity)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="UPDATE",
                    entity_type=entity_type,
                    entity_id=updated.id,
                    details=getattr(updated, "name", "") or getattr(updated, "device_id", ""),
                )
            )
            session.commit()
        self._audit_write("UPDATE", entity_type, updated.id, getattr(updated, "name", ""))
        return updated

    def _delete(self, repository_cls, entity_id: int, entity_type: str) -> None:
        with self._session_factory() as session:
            repository_cls(session).soft_delete(entity_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE",
                    entity_type=entity_type,
                    entity_id=entity_id,
                    details="soft delete",
                )
            )
            session.commit()
        self._audit_write("DELETE", entity_type, entity_id, "soft delete")

    def _cascade_delete(self, session: Session, kind: str, entity_id: int) -> int:
        """Soft-delete an entity and all its active descendants. Returns count deleted."""
        deleted = 0

        def delete_io_points(station_id: int) -> None:
            nonlocal deleted
            io_points = repo.IoPointRepository(session)
            results = repo.IoTestResultRepository(session)
            for point in io_points.list_by_parent("station_id", station_id):
                for result in results.list_for_point(point.id):
                    results.soft_delete(result.id)
                io_points.soft_delete(point.id)
                deleted += 1

        def delete_devices(station_id: int) -> None:
            nonlocal deleted
            delete_io_points(station_id)
            for device in repo.DeviceRepository(session).list_by_parent("station_id", station_id):
                for document in repo.DeviceDocumentRepository(session).list_by_parent("device_id", device.id):
                    repo.DeviceDocumentRepository(session).soft_delete(document.id)
                for record in repo.MaintenanceRecordRepository(session).list_by_parent("device_id", device.id):
                    repo.MaintenanceRecordRepository(session).soft_delete(record.id)
                repo.DeviceRepository(session).soft_delete(device.id)
                deleted += 1

        def delete_stations(machine_id: int) -> None:
            nonlocal deleted
            for station in repo.StationRepository(session).list_by_parent("machine_id", machine_id):
                delete_devices(station.id)
                repo.StationRepository(session).soft_delete(station.id)
                deleted += 1

        def delete_machines(line_id: int) -> None:
            nonlocal deleted
            for machine in repo.MachineRepository(session).list_by_parent("line_id", line_id):
                delete_stations(machine.id)
                repo.MachineRepository(session).soft_delete(machine.id)
                deleted += 1

        def delete_lines(plant_id: int) -> None:
            nonlocal deleted
            for line in repo.ProductionLineRepository(session).list_by_parent("plant_id", plant_id):
                delete_machines(line.id)
                repo.ProductionLineRepository(session).soft_delete(line.id)
                deleted += 1

        def delete_plants(project_id: int) -> None:
            nonlocal deleted
            for plant in repo.PlantRepository(session).list_by_parent("project_id", project_id):
                delete_lines(plant.id)
                repo.PlantRepository(session).soft_delete(plant.id)
                deleted += 1

        if kind == "Project":
            delete_plants(entity_id)
            repo.ProjectRepository(session).soft_delete(entity_id)
        elif kind == "Plant":
            delete_lines(entity_id)
            repo.PlantRepository(session).soft_delete(entity_id)
        elif kind == "ProductionLine":
            delete_machines(entity_id)
            repo.ProductionLineRepository(session).soft_delete(entity_id)
        elif kind == "Machine":
            delete_stations(entity_id)
            repo.MachineRepository(session).soft_delete(entity_id)
        elif kind == "Station":
            delete_devices(entity_id)
            repo.StationRepository(session).soft_delete(entity_id)
        elif kind == "Device":
            for document in repo.DeviceDocumentRepository(session).list_by_parent("device_id", entity_id):
                repo.DeviceDocumentRepository(session).soft_delete(document.id)
            for record in repo.MaintenanceRecordRepository(session).list_by_parent("device_id", entity_id):
                repo.MaintenanceRecordRepository(session).soft_delete(record.id)
            repo.DeviceRepository(session).soft_delete(entity_id)
        deleted += 1
        return deleted

    def _delete_cascade(self, kind: str, entity_id: int) -> None:
        with self._session_factory() as session:
            deleted = self._cascade_delete(session, kind, entity_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE",
                    entity_type=kind,
                    entity_id=entity_id,
                    details=f"soft delete cascade ({deleted} rows)",
                )
            )
            session.commit()
        self._audit_write("DELETE", kind, entity_id, f"soft delete cascade ({deleted} rows)")

    def _require_parent(self, repository_cls, parent_id: int, parent_label: str) -> None:
        """Raise ValidationError when a required parent does not exist or is deleted."""
        with self._session_factory() as session:
            if repository_cls(session).get(parent_id) is None:
                raise ValidationError([f"{parent_label} {parent_id} not found"])

    # -- projects --------------------------------------------------------
    def create_project(self, name: str, description: str = "") -> entities.Project:
        errors = validate_required(name, "Project name")
        if errors:
            raise ValidationError(errors)
        return self._create(repo.ProjectRepository, entities.Project(name=name.strip(), description=description), "Project")

    def update_project(self, project: entities.Project) -> entities.Project:
        errors = validate_required(project.name, "Project name")
        if errors:
            raise ValidationError(errors)
        project.name = project.name.strip()
        return self._update(repo.ProjectRepository, project, "Project")

    def delete_project(self, project_id: int) -> None:
        self._delete_cascade("Project", project_id)

    def list_projects(self) -> list[entities.Project]:
        with self._session_factory() as session:
            return repo.ProjectRepository(session).list_all()

    # -- plants ----------------------------------------------------------
    def create_plant(self, project_id: int, name: str, location: str = "", description: str = "") -> entities.Plant:
        errors = validate_required(name, "Plant name") + validate_required(project_id, "Project")
        if errors:
            raise ValidationError(errors)
        self._require_parent(repo.ProjectRepository, project_id, "Project")
        return self._create(
            repo.PlantRepository,
            entities.Plant(project_id=project_id, name=name.strip(), location=location, description=description),
            "Plant",
        )

    def update_plant(self, plant: entities.Plant) -> entities.Plant:
        errors = validate_required(plant.name, "Plant name")
        if errors:
            raise ValidationError(errors)
        plant.name = plant.name.strip()
        return self._update(repo.PlantRepository, plant, "Plant")

    def delete_plant(self, plant_id: int) -> None:
        self._delete_cascade("Plant", plant_id)

    def list_plants(self, project_id: int | None = None) -> list[entities.Plant]:
        with self._session_factory() as session:
            repository = repo.PlantRepository(session)
            if project_id is None:
                return repository.list_all()
            return repository.list_by_parent("project_id", project_id)

    # -- production lines ------------------------------------------------
    def create_line(self, plant_id: int, name: str, description: str = "") -> entities.ProductionLine:
        errors = validate_required(name, "Line name") + validate_required(plant_id, "Plant")
        if errors:
            raise ValidationError(errors)
        self._require_parent(repo.PlantRepository, plant_id, "Plant")
        return self._create(
            repo.ProductionLineRepository,
            entities.ProductionLine(plant_id=plant_id, name=name.strip(), description=description),
            "ProductionLine",
        )

    def update_line(self, line: entities.ProductionLine) -> entities.ProductionLine:
        errors = validate_required(line.name, "Line name")
        if errors:
            raise ValidationError(errors)
        line.name = line.name.strip()
        return self._update(repo.ProductionLineRepository, line, "ProductionLine")

    def delete_line(self, line_id: int) -> None:
        self._delete_cascade("ProductionLine", line_id)

    def list_lines(self, plant_id: int | None = None) -> list[entities.ProductionLine]:
        with self._session_factory() as session:
            repository = repo.ProductionLineRepository(session)
            if plant_id is None:
                return repository.list_all()
            return repository.list_by_parent("plant_id", plant_id)

    # -- machines --------------------------------------------------------
    def create_machine(
        self, line_id: int, name: str, manufacturer: str = "", model: str = "", description: str = ""
    ) -> entities.Machine:
        errors = validate_required(name, "Machine name") + validate_required(line_id, "Line")
        if errors:
            raise ValidationError(errors)
        self._require_parent(repo.ProductionLineRepository, line_id, "Production line")
        return self._create(
            repo.MachineRepository,
            entities.Machine(
                line_id=line_id, name=name.strip(), manufacturer=manufacturer, model=model, description=description
            ),
            "Machine",
        )

    def update_machine(self, machine: entities.Machine) -> entities.Machine:
        errors = validate_required(machine.name, "Machine name")
        if errors:
            raise ValidationError(errors)
        machine.name = machine.name.strip()
        return self._update(repo.MachineRepository, machine, "Machine")

    def delete_machine(self, machine_id: int) -> None:
        self._delete_cascade("Machine", machine_id)

    def list_machines(self, line_id: int | None = None) -> list[entities.Machine]:
        with self._session_factory() as session:
            repository = repo.MachineRepository(session)
            if line_id is None:
                return repository.list_all()
            return repository.list_by_parent("line_id", line_id)

    # -- stations --------------------------------------------------------
    def create_station(self, machine_id: int, name: str, description: str = "") -> entities.Station:
        errors = validate_required(name, "Station name") + validate_required(machine_id, "Machine")
        if errors:
            raise ValidationError(errors)
        self._require_parent(repo.MachineRepository, machine_id, "Machine")
        return self._create(
            repo.StationRepository,
            entities.Station(machine_id=machine_id, name=name.strip(), description=description),
            "Station",
        )

    def update_station(self, station: entities.Station) -> entities.Station:
        errors = validate_required(station.name, "Station name")
        if errors:
            raise ValidationError(errors)
        station.name = station.name.strip()
        return self._update(repo.StationRepository, station, "Station")

    def delete_station(self, station_id: int) -> None:
        self._delete_cascade("Station", station_id)

    def list_stations(self, machine_id: int | None = None) -> list[entities.Station]:
        with self._session_factory() as session:
            repository = repo.StationRepository(session)
            if machine_id is None:
                return repository.list_all()
            return repository.list_by_parent("machine_id", machine_id)

    # -- devices ---------------------------------------------------------
    def create_device(self, device: entities.Device) -> entities.Device:
        errors = validate_device(device)
        if errors:
            raise ValidationError(errors)
        self._require_parent(repo.StationRepository, device.station_id, "Station")
        return self._create(repo.DeviceRepository, device, "Device")

    def update_device(self, device: entities.Device) -> entities.Device:
        errors = validate_device(device)
        if errors:
            raise ValidationError(errors)
        device.device_id = device.device_id.strip()
        device.name = device.name.strip()
        return self._update(repo.DeviceRepository, device, "Device")

    def delete_device(self, device_id: int) -> None:
        self._delete_cascade("Device", device_id)

    def list_devices(self, station_id: int | None = None) -> list[entities.Device]:
        with self._session_factory() as session:
            repository = repo.DeviceRepository(session)
            if station_id is None:
                return repository.list_all()
            return repository.list_by_parent("station_id", station_id)

    def search_devices(
        self, text: str = "", device_type: str = "", station_id: int | None = None
    ) -> list[entities.Device]:
        with self._session_factory() as session:
            return repo.DeviceRepository(session).search(text, device_type, station_id)

    # -- documents & maintenance ----------------------------------------
    def add_document(self, document: entities.DeviceDocument) -> entities.DeviceDocument:
        errors = validate_required(document.title, "Document title") + validate_required(
            document.device_id, "Device"
        )
        if errors:
            raise ValidationError(errors)
        return self._create(repo.DeviceDocumentRepository, document, "DeviceDocument")

    def list_documents(self, device_id: int) -> list[entities.DeviceDocument]:
        with self._session_factory() as session:
            return repo.DeviceDocumentRepository(session).list_by_parent("device_id", device_id)

    def add_maintenance_record(self, record: entities.MaintenanceRecord) -> entities.MaintenanceRecord:
        errors = validate_required(record.description, "Description") + validate_required(
            record.device_id, "Device"
        )
        if errors:
            raise ValidationError(errors)
        return self._create(repo.MaintenanceRecordRepository, record, "MaintenanceRecord")

    def list_maintenance_records(self, device_id: int) -> list[entities.MaintenanceRecord]:
        with self._session_factory() as session:
            return repo.MaintenanceRecordRepository(session).list_by_parent("device_id", device_id)

    # -- dashboard -------------------------------------------------------
    def dashboard_stats(self) -> DashboardStats:
        with self._session_factory() as session:
            return DashboardStats(
                projects=repo.ProjectRepository(session).count(),
                plants=repo.PlantRepository(session).count(),
                lines=repo.ProductionLineRepository(session).count(),
                machines=repo.MachineRepository(session).count(),
                stations=repo.StationRepository(session).count(),
                devices=repo.DeviceRepository(session).count(),
            )

    def recent_audit_logs(self, limit: int = 50) -> list[entities.AuditLog]:
        with self._session_factory() as session:
            return repo.AuditLogRepository(session).recent(limit)

    def list_station_paths(self) -> list[tuple[int, str]]:
        """Return (station_id, 'Project / Plant / Line / Machine / Station') for selectors."""
        paths: list[tuple[int, str]] = []
        with self._session_factory() as session:
            projects = {p.id: p for p in repo.ProjectRepository(session).list_all()}
            plants = {p.id: p for p in repo.PlantRepository(session).list_all()}
            lines = {row.id: row for row in repo.ProductionLineRepository(session).list_all()}
            machines = {m.id: m for m in repo.MachineRepository(session).list_all()}
            for station in repo.StationRepository(session).list_all():
                machine = machines.get(station.machine_id)
                line = lines.get(machine.line_id) if machine else None
                plant = plants.get(line.plant_id) if line else None
                project = projects.get(plant.project_id) if plant else None
                parts = [
                    project.name if project else "?",
                    plant.name if plant else "?",
                    line.name if line else "?",
                    machine.name if machine else "?",
                    station.name,
                ]
                paths.append((station.id, " / ".join(parts)))
        return paths

    def hierarchy_snapshot(self) -> HierarchySnapshot:
        """Load the whole plant hierarchy in six queries (one per table).

        Replaces the per-parent N+1 pattern used by the Project Explorer.
        """
        with self._session_factory() as session:
            snapshot = HierarchySnapshot(
                projects=repo.ProjectRepository(session).list_all(),
                plants=repo.PlantRepository(session).list_all(),
                lines=repo.ProductionLineRepository(session).list_all(),
                machines=repo.MachineRepository(session).list_all(),
                stations=repo.StationRepository(session).list_all(),
                devices=repo.DeviceRepository(session).list_all(),
            )
        return snapshot
