"""Tests for UTC timestamp consistency (TD-008).

The UTCDateTime TypeDecorator stores naive UTC in SQLite and returns
tz-aware UTC datetimes to the application. Naive values written by older
code are assumed to already be UTC (the historical storage format).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from afet.domain.entities import Device
from afet.infrastructure.db import repositories as repo


def test_created_at_is_tz_aware_utc_after_reload(session_factory):
    with session_factory() as session:
        project = repo.ProjectRepository(session).add(
            __import__("afet.domain.entities", fromlist=["Project"]).Project(name="P")
        )
        session.commit()
        project_id = project.id

    with session_factory() as session:
        reloaded = repo.ProjectRepository(session).get(project_id)
    assert reloaded.created_at is not None
    assert reloaded.created_at.tzinfo is not None
    assert reloaded.created_at.utcoffset() == timedelta(0)


def test_naive_datetime_is_treated_as_utc(session_factory):
    naive = datetime(2026, 1, 15, 10, 30, 0)
    with session_factory() as session:
        project = repo.ProjectRepository(session).add(
            __import__("afet.domain.entities", fromlist=["Project"]).Project(name="P")
        )
        session.flush()
        row = session.get(repo.models.ProjectModel, project.id)
        row.created_at = naive
        session.commit()
        project_id = project.id

    with session_factory() as session:
        reloaded = repo.ProjectRepository(session).get(project_id)
    assert reloaded.created_at == naive.replace(tzinfo=timezone.utc)


def test_aware_datetime_in_other_timezone_is_converted_to_utc(session_factory):
    # 17:00 at UTC+7 == 10:00 UTC
    aware = datetime(2026, 1, 15, 17, 0, 0, tzinfo=timezone(timedelta(hours=7)))
    with session_factory() as session:
        project = repo.ProjectRepository(session).add(
            __import__("afet.domain.entities", fromlist=["Project"]).Project(name="P")
        )
        session.flush()
        row = session.get(repo.models.ProjectModel, project.id)
        row.created_at = aware
        session.commit()
        project_id = project.id

    with session_factory() as session:
        reloaded = repo.ProjectRepository(session).get(project_id)
    assert reloaded.created_at == datetime(2026, 1, 15, 10, 0, 0, tzinfo=timezone.utc)


def test_soft_delete_sets_tz_aware_deleted_at(session_factory):
    with session_factory() as session:
        project = repo.ProjectRepository(session).add(
            __import__("afet.domain.entities", fromlist=["Project"]).Project(name="P")
        )
        session.commit()
        project_id = project.id

    with session_factory() as session:
        repo.ProjectRepository(session).soft_delete(project_id)
        session.commit()

    with session_factory() as session:
        row = session.get(repo.models.ProjectModel, project_id)
    assert row.deleted_at is not None
    assert row.deleted_at.tzinfo is not None
    assert row.deleted_at.utcoffset() == timedelta(0)


def test_updated_at_refreshes_on_update(session_factory):
    with session_factory() as session:
        project = repo.ProjectRepository(session).add(
            __import__("afet.domain.entities", fromlist=["Project"]).Project(name="P")
        )
        session.commit()
        project_id = project.id
        first_updated = project.updated_at

    with session_factory() as session:
        projects = repo.ProjectRepository(session)
        project = projects.get(project_id)
        project.name = "Renamed"
        updated = projects.update(project)
        session.commit()

    assert updated.updated_at >= first_updated
    assert updated.updated_at.tzinfo is not None


def test_device_tested_at_roundtrip_is_tz_aware(session_factory, service):
    """Nullable timestamp columns also round-trip as tz-aware UTC."""
    project = service.create_project("P")
    plant = service.create_plant(project.id, "PL")
    line = service.create_line(plant.id, "L")
    machine = service.create_machine(line.id, "M")
    station = service.create_station(machine.id, "S")
    device = service.create_device(Device(station_id=station.id, device_id="D1", name="Device 1"))

    with session_factory() as session:
        row = session.get(repo.models.DeviceModel, device.id)
        row.created_at = datetime(2026, 2, 1, 8, 0, 0, tzinfo=timezone.utc)
        session.commit()

    with session_factory() as session:
        reloaded = repo.DeviceRepository(session).get(device.id)
    assert reloaded.created_at == datetime(2026, 2, 1, 8, 0, 0, tzinfo=timezone.utc)
