"""Integration tests for the alarm & troubleshooting knowledge base."""

from __future__ import annotations

import csv

import pytest

from afet.application.troubleshooting_service import TroubleshootingService
from afet.domain.entities import Alarm, Device
from afet.domain.enums import AlarmSeverity
from afet.domain.validation import ValidationError


@pytest.fixture()
def troubleshooting(session_factory, audit_logger):
    return TroubleshootingService(session_factory, audit_logger)


@pytest.fixture()
def device(service):
    project = service.create_project("Factory A")
    plant = service.create_plant(project.id, "Plant 1")
    line = service.create_line(plant.id, "Line 1")
    machine = service.create_machine(line.id, "Machine 01")
    station = service.create_station(machine.id, "Station A")
    return service.create_device(Device(station_id=station.id, device_id="PLC-100", name="Main PLC"))


def _alarm(**kwargs) -> Alarm:
    defaults = dict(
        alarm_code="ALM-001",
        description="Servo overload",
        severity=AlarmSeverity.CRITICAL.value,
        root_cause="Mechanical binding on axis 2",
        corrective_action="Clear obstruction, reset drive",
        preventive_action="Add lubrication schedule",
        resolution_time_minutes=45,
    )
    defaults.update(kwargs)
    return Alarm(**defaults)


def test_create_alarm(troubleshooting):
    alarm = troubleshooting.create_alarm(_alarm())
    assert alarm.id is not None
    assert troubleshooting.get_alarm(alarm.id).alarm_code == "ALM-001"


def test_create_alarm_requires_code_and_description(troubleshooting):
    with pytest.raises(ValidationError):
        troubleshooting.create_alarm(_alarm(alarm_code="", description=""))
    with pytest.raises(ValidationError):
        troubleshooting.create_alarm(_alarm(severity="MAYBE"))


def test_create_alarm_rejects_unknown_device(troubleshooting):
    with pytest.raises(ValidationError):
        troubleshooting.create_alarm(_alarm(device_id=9999))


def test_update_alarm(troubleshooting):
    alarm = troubleshooting.create_alarm(_alarm())
    alarm.root_cause = "Updated root cause"
    updated = troubleshooting.update_alarm(alarm)
    assert updated.root_cause == "Updated root cause"
    assert troubleshooting.get_alarm(alarm.id).root_cause == "Updated root cause"


def test_search_and_filters(troubleshooting, device):
    troubleshooting.create_alarm(_alarm(alarm_code="ALM-001", description="Servo overload", device_id=device.id))
    troubleshooting.create_alarm(_alarm(alarm_code="ALM-002", description="Air pressure low", severity="WARNING"))
    assert len(troubleshooting.list_alarms(text="Servo")) == 1
    assert len(troubleshooting.list_alarms(text="ALM-002")) == 1
    assert len(troubleshooting.list_alarms(device_id=device.id)) == 1
    assert len(troubleshooting.list_alarms(severity="WARNING")) == 1
    assert len(troubleshooting.list_alarms()) == 2


def test_add_record_and_history(troubleshooting):
    alarm = troubleshooting.create_alarm(_alarm())
    record = troubleshooting.add_record(alarm.id, notes="Replaced coupling", resolved_by="Engineer B")
    assert record.id is not None
    history = troubleshooting.list_records(alarm.id)
    assert len(history) == 1
    assert history[0].resolved_by == "Engineer B"


def test_add_record_rejects_unknown_alarm(troubleshooting):
    with pytest.raises(ValidationError):
        troubleshooting.add_record(9999, notes="x")


def test_delete_alarm_cascades_records(troubleshooting):
    alarm = troubleshooting.create_alarm(_alarm())
    troubleshooting.add_record(alarm.id, notes="x")
    troubleshooting.delete_alarm(alarm.id)
    assert troubleshooting.list_alarms() == []
    assert troubleshooting.list_records(alarm.id) == []


def test_export_csv(troubleshooting, tmp_path):
    troubleshooting.create_alarm(_alarm())
    export_path = tmp_path / "alarms.csv"
    count = troubleshooting.export_alarms(export_path)
    assert count == 1
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["Alarm Code"] == "ALM-001"
    assert rows[0]["Root Cause"] == "Mechanical binding on axis 2"
    assert rows[0]["Resolution Time (min)"] == "45"


def test_export_sanitizes_formula_injection(troubleshooting, tmp_path):
    troubleshooting.create_alarm(_alarm(description="=HYPERLINK(\"http://evil\")"))
    export_path = tmp_path / "alarms.csv"
    troubleshooting.export_alarms(export_path)
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["Description"].startswith("'=")


def test_writes_audit_log(troubleshooting, service):
    troubleshooting.create_alarm(_alarm())
    logs = service.recent_audit_logs()
    assert any(log.action == "CREATE" and log.entity_type == "Alarm" for log in logs)


# -- regression tests after independent review ---------------------------------


def test_update_alarm_validates_device_ref(troubleshooting):
    alarm = troubleshooting.create_alarm(_alarm())
    alarm.device_id = 9999
    with pytest.raises(ValidationError):
        troubleshooting.update_alarm(alarm)


def test_export_record_counts_single_query(troubleshooting, tmp_path):
    alarm = troubleshooting.create_alarm(_alarm())
    troubleshooting.add_record(alarm.id, notes="first")
    troubleshooting.add_record(alarm.id, notes="second")
    export_path = tmp_path / "alarms.csv"
    troubleshooting.export_alarms(export_path)
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["Records"] == "2"


def test_alarm_pareto_counts_records_per_code(troubleshooting):
    from afet.domain.entities import Alarm

    alarm_a = troubleshooting.create_alarm(
        Alarm(alarm_code="ALM-101", description="Overheat", severity="CRITICAL")
    )
    alarm_b = troubleshooting.create_alarm(
        Alarm(alarm_code="ALM-202", description="Sensor fault", severity="WARNING")
    )
    # ALM-101 occurs 3 times, ALM-202 once
    for _ in range(3):
        troubleshooting.add_record(alarm_a.id, notes="reset")
    troubleshooting.add_record(alarm_b.id, notes="replace sensor")

    pareto = troubleshooting.alarm_pareto()
    assert pareto[0] == ("ALM-101", 3)
    assert pareto[1] == ("ALM-202", 1)


def test_alarm_pareto_empty_when_no_records(troubleshooting):
    from afet.domain.entities import Alarm

    troubleshooting.create_alarm(
        Alarm(alarm_code="ALM-303", description="No records yet", severity="INFO")
    )
    assert troubleshooting.alarm_pareto() == []
