"""Integration tests for the project/machine hierarchy service."""

from __future__ import annotations

import pytest

from afet.application.io_service import IoService
from afet.application.project_service import ProjectService
from afet.domain.entities import Device, DeviceDocument
from afet.domain.validation import ValidationError


def _build_hierarchy(service):
    project = service.create_project("Factory A", "demo project")
    plant = service.create_plant(project.id, "Plant 1", location="Hanoi")
    line = service.create_line(plant.id, "Line 1")
    machine = service.create_machine(line.id, "Machine 01", manufacturer="Siemens")
    station = service.create_station(machine.id, "Station A")
    device = service.create_device(
        Device(
            station_id=station.id,
            device_id="PLC-100",
            name="Main PLC",
            manufacturer="Siemens",
            model="S7-1500",
            device_type="PLC",
            ip_address="192.168.1.10",
            protocol="PROFINET",
        )
    )
    return project, plant, line, machine, station, device


def test_full_hierarchy_creation(service):
    project, plant, line, machine, station, device = _build_hierarchy(service)
    assert project.id and plant.id and line.id and machine.id and station.id and device.id
    assert service.list_plants(project.id)[0].name == "Plant 1"
    assert service.list_lines(plant.id)[0].name == "Line 1"
    assert service.list_machines(line.id)[0].name == "Machine 01"
    assert service.list_stations(machine.id)[0].name == "Station A"
    assert service.list_devices(station.id)[0].device_id == "PLC-100"


def test_create_project_requires_name(service):
    with pytest.raises(ValidationError):
        service.create_project("   ")


def test_create_device_validates_ip(service):
    _, _, _, _, station, _ = _build_hierarchy(service)
    with pytest.raises(ValidationError):
        service.create_device(Device(station_id=station.id, device_id="X", name="Bad IP", ip_address="999.1.1.1"))


def test_soft_delete_hides_from_lists(service):
    project, plant, _, _, _, _ = _build_hierarchy(service)
    service.delete_plant(plant.id)
    assert service.list_plants(project.id) == []


def test_dashboard_stats(service):
    _build_hierarchy(service)
    stats = service.dashboard_stats()
    assert stats.projects == 1
    assert stats.plants == 1
    assert stats.lines == 1
    assert stats.machines == 1
    assert stats.stations == 1
    assert stats.devices == 1


def test_audit_log_written_on_create(service):
    service.create_project("Audited")
    logs = service.recent_audit_logs()
    assert any(log.action == "CREATE" and log.entity_type == "Project" for log in logs)


def test_documents_and_maintenance(service):
    from afet.domain.entities import DeviceDocument, MaintenanceRecord

    *_, device = _build_hierarchy(service)
    service.add_document(DeviceDocument(device_id=device.id, title="Datasheet", doc_type="PDF"))
    service.add_maintenance_record(
        MaintenanceRecord(device_id=device.id, performed_on="2026-12-01", description="Firmware update")
    )
    assert service.list_documents(device.id)[0].title == "Datasheet"
    assert service.list_maintenance_records(device.id)[0].description == "Firmware update"


def test_search_devices(service):
    _build_hierarchy(service)
    assert len(service.search_devices(text="Siemens")) == 1
    assert len(service.search_devices(device_type="PLC")) == 1
    assert len(service.search_devices(device_type="HMI")) == 0


def test_delete_project_cascades_to_descendants(service):
    project, plant, line, machine, station, device = _build_hierarchy(service)
    service.add_document(DeviceDocument(device_id=device.id, title="Datasheet"))
    service.delete_project(project.id)
    assert service.list_projects() == []
    assert service.list_plants() == []
    assert service.list_lines() == []
    assert service.list_machines() == []
    assert service.list_stations() == []
    assert service.list_devices() == []
    assert service.list_documents(device.id) == []
    stats = service.dashboard_stats()
    assert stats.projects == 0 and stats.plants == 0 and stats.devices == 0


def test_delete_station_cascades_to_devices(service):
    _, _, _, _, station, device = _build_hierarchy(service)
    service.delete_station(station.id)
    assert service.list_devices() == []
    assert service.list_documents(device.id) == []


def test_delete_station_cascades_to_io_points(service, session_factory, audit_logger, tmp_path):
    _, _, _, _, station, _ = _build_hierarchy(service)
    io_service = IoService(session_factory, audit_logger)
    csv_path = tmp_path / "io.csv"
    csv_path.write_text("Tag,Type\nDI-001,DI\nDI-002,DI\n", encoding="utf-8")
    io_service.import_io_list(station.id, csv_path)
    point = io_service.list_points(station_id=station.id)[0]
    io_service.record_test(point.id, "PASS")

    service.delete_station(station.id)

    assert io_service.list_points(station_id=station.id) == []
    assert io_service.list_points() == []
    assert io_service.list_test_results(point.id) == []
    assert io_service.summary(station.id)["PASS"] == 0


def test_create_plant_requires_existing_project(service):
    with pytest.raises(ValidationError):
        service.create_plant(9999, "Orphan plant")


def test_create_plant_under_deleted_project_fails(service):
    project = service.create_project("P")
    service.delete_project(project.id)
    with pytest.raises(ValidationError):
        service.create_plant(project.id, "Orphan plant")


def test_update_methods_strip_whitespace(service):
    project = service.create_project("P")
    project.name = "  Renamed  "
    updated = service.update_project(project)
    assert updated.name == "Renamed"


def test_delete_writes_audit_entry(service):
    project = service.create_project("P")
    service.delete_project(project.id)
    logs = service.recent_audit_logs()
    assert any(log.action == "DELETE" and log.entity_type == "Project" for log in logs)


def test_audit_log_sanitizes_newlines_in_names(session_factory, tmp_path):
    """A name containing CR/LF must not forge extra audit log lines."""
    import logging

    log_file = tmp_path / "audit_injection.log"
    handler = logging.FileHandler(log_file, encoding="utf-8")
    logger = logging.getLogger(f"afet.audit.injection.{id(tmp_path)}")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    logger.propagate = False
    service = ProjectService(session_factory, logger)
    service.create_project("Evil\n2026-12-18 | INFO | FORGED ENTRY")
    handler.flush()
    content = log_file.read_text(encoding="utf-8")
    handler.close()
    logger.removeHandler(handler)
    assert len(content.splitlines()) == 1
    assert "\\n" in content
