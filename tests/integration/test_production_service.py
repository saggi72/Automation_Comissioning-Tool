"""Integration tests for the production analyzer service."""

from __future__ import annotations

import pytest

from afet.application.production_service import ProductionService
from afet.domain.validation import ValidationError


@pytest.fixture()
def production_service(session_factory, audit_logger):
    return ProductionService(session_factory, audit_logger)


@pytest.fixture()
def machine(service):
    project = service.create_project("Factory A")
    plant = service.create_plant(project.id, "Plant 1")
    line = service.create_line(plant.id, "Line 1")
    return service.create_machine(line.id, "Machine 01")


PRODUCTION_CSV = (
    "Date,Planned Minutes,Run Minutes,Downtime Minutes,Units Produced,Good Units,Ideal Cycle Time (s)\n"
    "2026-12-01,480,400,80,1000,950,20\n"
    "2026-12-02,480,450,30,1200,1180,20\n"
)

DOWNTIME_CSV = (
    "Date,Reason,Duration Minutes\n"
    "2026-12-01,Material shortage,50\n"
    "2026-12-01,Sensor fault,30\n"
    "2026-12-02,Material shortage,30\n"
)


def _write(tmp_path, name: str, content: str):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_import_production_data(production_service, machine, tmp_path):
    result = production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    assert result.created == 2
    assert result.errors == []


def test_import_rejects_missing_columns(production_service, machine, tmp_path):
    path = _write(tmp_path, "bad.csv", "Date,Units\n2026-12-01,100\n")
    with pytest.raises(ValidationError):
        production_service.import_production_data(machine.id, path)


def test_import_reports_row_errors(production_service, machine, tmp_path):
    content = (
        "Date,Planned Minutes,Run Minutes,Units Produced,Good Units\n"
        "2026-12-01,480,400,1000,950\n"
        "2026-12-02,480,500,1000,950\n"  # run > planned -> row error
    )
    result = production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", content))
    assert result.created == 1
    assert len(result.errors) == 1


def test_oee_hand_computed(production_service, machine, tmp_path):
    production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    summary = production_service.oee_summary(machine.id)
    # Day 1: A=400/480, P=(20*1000/60)/400, Q=950/1000
    # Day 2: A=450/480, P=(20*1200/60)/450, Q=1180/1200
    planned = 960.0
    run = 850.0
    units = 2200
    good = 2130
    ideal_seconds = 20 * 2200
    expected_a = run / planned
    expected_p = (ideal_seconds / 60.0) / run
    expected_q = good / units
    assert summary.availability == pytest.approx(expected_a, rel=1e-6)
    assert summary.performance == pytest.approx(expected_p, rel=1e-6)
    assert summary.quality == pytest.approx(expected_q, rel=1e-6)
    assert summary.oee == pytest.approx(expected_a * expected_p * expected_q, rel=1e-6)
    assert summary.uph == pytest.approx(units / (run / 60.0), rel=1e-6)


def test_oee_empty_returns_zeros(production_service, machine):
    summary = production_service.oee_summary(machine.id)
    assert summary.oee == 0.0
    assert summary.records == 0


def test_mtbf_mttr(production_service, machine, tmp_path):
    production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    production_service.import_downtime_events(machine.id, _write(tmp_path, "d.csv", DOWNTIME_CSV))
    result = production_service.mtbf_mttr(machine.id)
    assert result.failures == 3
    assert result.mttr_minutes == pytest.approx((50 + 30 + 30) / 3)
    assert result.mtbf_minutes == pytest.approx(850.0 / 3)


def test_downtime_pareto_sorted(production_service, machine, tmp_path):
    production_service.import_downtime_events(machine.id, _write(tmp_path, "d.csv", DOWNTIME_CSV))
    pareto = production_service.downtime_pareto(machine.id)
    assert pareto[0] == ("Material shortage", 80.0)
    assert pareto[1] == ("Sensor fault", 30.0)


def test_cycle_time_distribution(production_service, machine, tmp_path):
    production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    points = production_service.cycle_time_distribution(machine.id)
    assert points[0][0] == "2026-12-01"
    assert points[0][1] == pytest.approx(400 * 60 / 1000, rel=1e-3)


def test_oee_trend_daily(production_service, machine, tmp_path):
    production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    trend = production_service.oee_trend(machine.id)
    assert len(trend) == 2
    assert trend[0][0] == "2026-12-01"
    assert 0.0 < trend[0][1] < 1.0


def test_import_writes_audit_log(production_service, machine, tmp_path, service):
    production_service.import_production_data(machine.id, _write(tmp_path, "p.csv", PRODUCTION_CSV))
    logs = service.recent_audit_logs()
    assert any(log.action == "IMPORT" and log.entity_type == "ProductionRecord" for log in logs)


def test_import_rejects_unknown_machine(production_service, tmp_path):
    with pytest.raises(ValidationError):
        production_service.import_production_data(9999, _write(tmp_path, "p.csv", PRODUCTION_CSV))


def test_import_excel_with_real_date_cells(production_service, machine, tmp_path):
    """Excel date cells must become ISO dates, not datetime strings."""
    openpyxl = pytest.importorskip("openpyxl")
    from datetime import date

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Date", "Planned Minutes", "Run Minutes", "Units Produced", "Good Units", "Ideal Cycle Time (s)"])
    sheet.append([date(2026, 12, 1), 480, 400, 1000, 950, 20])
    sheet.append([date(2026, 12, 2), 480, 450, 1200, 1180, 20])
    path = tmp_path / "prod.xlsx"
    workbook.save(path)

    result = production_service.import_production_data(machine.id, path)
    assert result.created == 2
    assert result.errors == []

    summary = production_service.oee_summary(machine.id, date_to="2026-12-02")
    assert summary.records == 2  # date-range filter includes the last day

    trend = production_service.oee_trend(machine.id)
    assert trend[0][0] == "2026-12-01"
    assert trend[1][0] == "2026-12-02"


def test_to_int_handles_comma_decimals():
    from afet.application.production_service import _to_int

    assert _to_int("1,5") == 1
    assert _to_int("1000") == 1000
