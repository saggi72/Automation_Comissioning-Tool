"""Integration tests for repositories against a migrated SQLite database."""

from __future__ import annotations

import pytest

from afet.domain.entities import Device, Machine, Plant, ProductionLine, Project, Station
from afet.infrastructure.db import repositories as repo


def test_project_crud(session_factory):
    with session_factory() as session:
        repository = repo.ProjectRepository(session)
        created = repository.add(Project(name="Factory A", description="demo"))
        session.commit()
        assert created.id is not None

        fetched = repository.get(created.id)
        assert fetched.name == "Factory A"

        created.name = "Factory A2"
        updated = repository.update(created)
        session.commit()
        assert updated.name == "Factory A2"

        repository.soft_delete(created.id)
        session.commit()
        assert repository.get(created.id) is None
        assert repository.list_all() == []


def test_soft_deleted_rows_are_hidden(session_factory):
    with session_factory() as session:
        repository = repo.ProjectRepository(session)
        first = repository.add(Project(name="P1"))
        second = repository.add(Project(name="P2"))
        session.commit()
        repository.soft_delete(first.id)
        session.commit()
        remaining = repository.list_all()
        assert [p.name for p in remaining] == ["P2"]
        assert repository.count() == 1


def test_update_missing_entity_raises(session_factory):
    with session_factory() as session:
        repository = repo.ProjectRepository(session)
        with pytest.raises(LookupError):
            repository.update(Project(id=999, name="ghost"))


def test_device_search(session_factory):
    with session_factory() as session:
        projects = repo.ProjectRepository(session)
        project = projects.add(Project(name="P"))
        plants = repo.PlantRepository(session)
        plant = plants.add(Plant(project_id=project.id, name="PL"))
        lines = repo.ProductionLineRepository(session)
        line = lines.add(ProductionLine(plant_id=plant.id, name="L"))
        machines = repo.MachineRepository(session)
        machine = machines.add(Machine(line_id=line.id, name="M"))
        stations = repo.StationRepository(session)
        station = stations.add(Station(machine_id=machine.id, name="S"))
        devices = repo.DeviceRepository(session)
        devices.add(Device(station_id=station.id, device_id="PLC-100", name="Main PLC", manufacturer="Siemens", device_type="PLC"))
        devices.add(Device(station_id=station.id, device_id="HMI-200", name="Panel", manufacturer="Omron", device_type="HMI"))
        session.commit()

        assert len(devices.search(text="PLC")) == 1
        assert len(devices.search(text="Omron")) == 1
        assert len(devices.search(device_type="HMI")) == 1
        assert len(devices.search(station_id=station.id)) == 2
        assert len(devices.search(text="nothing")) == 0


def test_device_search_escapes_like_wildcards(session_factory):
    with session_factory() as session:
        projects = repo.ProjectRepository(session)
        project = projects.add(Project(name="P"))
        plants = repo.PlantRepository(session)
        plant = plants.add(Plant(project_id=project.id, name="PL"))
        lines = repo.ProductionLineRepository(session)
        line = lines.add(ProductionLine(plant_id=plant.id, name="L"))
        machines = repo.MachineRepository(session)
        machine = machines.add(Machine(line_id=line.id, name="M"))
        stations = repo.StationRepository(session)
        station = stations.add(Station(machine_id=machine.id, name="S"))
        devices = repo.DeviceRepository(session)
        devices.add(Device(station_id=station.id, device_id="PLC-100", name="Main PLC"))
        session.commit()

        # "%" must be treated as a literal, not a wildcard matching everything
        assert len(devices.search(text="%")) == 0
        assert len(devices.search(text="_")) == 0
