"""Integration tests for the technical report generator."""

from __future__ import annotations

import csv

import pytest

from afet.application.checklist_service import ChecklistService
from afet.application.report_service import ReportService
from afet.domain.entities import Alarm, Device, IoPoint
from afet.domain.enums import ChecklistType


@pytest.fixture()
def report_service(session_factory, audit_logger):
    return ReportService(session_factory, audit_logger)


@pytest.fixture()
def populated(service, session_factory, audit_logger):
    """Create a small but realistic dataset across modules."""
    project = service.create_project("Factory A")
    plant = service.create_plant(project.id, "Plant 1")
    line = service.create_line(plant.id, "Line 1")
    machine = service.create_machine(line.id, "Machine 01")
    station = service.create_station(machine.id, "Station A")
    device = service.create_device(
        Device(station_id=station.id, device_id="PLC-100", name="Main PLC", ip_address="192.168.1.10")
    )
    from afet.application.io_service import IoService

    io_service = IoService(session_factory, audit_logger)
    io_service.import_io_list(
        station.id,
        _write_csv_file(
            station.id,
            "Tag,Type,PLC Address\nDI-001,DI,%I0.0\nDO-001,DO,%Q0.0\n",
        ),
    )
    point = io_service.list_points(station_id=station.id)[0]
    io_service.record_test(point.id, "PASS", actual_value="ON")
    from afet.application.troubleshooting_service import TroubleshootingService

    troubleshooting = TroubleshootingService(session_factory, audit_logger)
    troubleshooting.create_alarm(Alarm(alarm_code="ALM-001", description="Servo overload", severity="CRITICAL"))
    checklist_service = ChecklistService(session_factory, audit_logger)
    checklist_service.create_checklist("FAT Machine 01", ChecklistType.FAT.value, machine_id=machine.id)
    return {"machine": machine, "device": device, "station": station}


def _write_csv_file(station_id, content: str):
    import tempfile
    from pathlib import Path

    path = Path(tempfile.mkdtemp()) / "io.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_commissioning_report(report_service, populated):
    report = report_service.build_commissioning_report()
    assert report.title == "Commissioning Report"
    assert report.generated_at is not None
    assert report.summary["I/O points"] == "2"
    assert report.summary["I/O PASS"] == "1"
    assert any(section.title == "I/O Status" for section in report.sections)


def test_io_test_report_lists_failed_separately(report_service, populated, session_factory):
    from afet.application.io_service import IoService

    io_service = IoService(session_factory, _null_logger())
    points = io_service.list_points()
    io_service.record_test(points[1].id, "FAIL", actual_value="OFF", comment="No signal")
    report = report_service.build_io_test_report()
    assert report.summary["FAIL"] == "1"
    failed = next(section for section in report.sections if section.title == "Failed Items")
    assert len(failed.rows) == 1
    assert failed.rows[0][0] == "DO-001"


def _null_logger():
    import logging

    logger = logging.getLogger("afet.audit.test.report")
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return logger


def test_device_inventory_report(report_service, populated):
    report = report_service.build_device_inventory_report()
    assert report.summary["Total devices"] == "1"
    devices = next(section for section in report.sections if section.title == "Devices")
    assert devices.rows[0][0] == "PLC-100"
    assert devices.rows[0][7] == "192.168.1.10"


def test_troubleshooting_report(report_service, populated):
    report = report_service.build_troubleshooting_report()
    assert report.summary["Alarms"] == "1"
    alarms = next(section for section in report.sections if section.title == "Alarms")
    assert alarms.rows[0][0] == "ALM-001"


def test_fat_sat_report(report_service, populated):
    report = report_service.build_fat_sat_report()
    assert report.summary["Checklists"] == "1"
    assert report.summary["Signed off"] == "0"
    items = next(section for section in report.sections if section.title == "Items")
    assert len(items.rows) > 0


def test_backup_and_maintenance_and_network_reports(report_service, populated):
    assert report_service.build_backup_report().title == "Backup Report"
    assert report_service.build_maintenance_report().title == "Maintenance Report"
    network = report_service.build_network_report()
    assert network.summary["Devices with IP"] == "1"


def test_render_html_escapes_content(report_service, populated, session_factory, audit_logger):
    from afet.application.troubleshooting_service import TroubleshootingService

    troubleshooting = TroubleshootingService(session_factory, audit_logger)
    troubleshooting.create_alarm(Alarm(alarm_code="ALM-002", description="Pressure < 5 bar & rising"))
    html_text = report_service.render_html(report_service.build_troubleshooting_report())
    assert "&lt; 5 bar &amp; rising" in html_text
    assert "<h1>Troubleshooting Report</h1>" in html_text


def test_export_html_csv_excel_pdf(report_service, populated, tmp_path):
    report = report_service.build_commissioning_report()

    html_path = tmp_path / "report.html"
    report_service.export(report, html_path)
    assert "Commissioning Report" in html_path.read_text(encoding="utf-8")

    csv_path = tmp_path / "report.csv"
    report_service.export(report, csv_path)
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0][0] == "Commissioning Report"

    openpyxl = pytest.importorskip("openpyxl")
    xlsx_path = tmp_path / "report.xlsx"
    report_service.export(report, xlsx_path)
    workbook = openpyxl.load_workbook(xlsx_path)
    assert workbook.active.cell(row=1, column=1).value == "Commissioning Report"

    pytest.importorskip("reportlab")
    pdf_path = tmp_path / "report.pdf"
    report_service.export(report, pdf_path)
    assert pdf_path.stat().st_size > 500
    assert pdf_path.read_bytes()[:4] == b"%PDF"


def test_export_rejects_unknown_format(report_service, populated, tmp_path):
    report = report_service.build_commissioning_report()
    with pytest.raises(ValueError):
        report_service.export(report, tmp_path / "report.docx")


def test_export_writes_audit_log(report_service, populated, service, tmp_path):
    report = report_service.build_commissioning_report()
    report_service.export(report, tmp_path / "report.html")
    logs = service.recent_audit_logs()
    assert any(log.action == "EXPORT" and log.entity_type == "Report" for log in logs)


def test_formula_injection_sanitized_in_project_info(report_service, service, tmp_path):
    service.create_project('=HYPERLINK("http://evil","click")')
    report = report_service.build_commissioning_report()

    csv_path = tmp_path / "report.csv"
    report_service.export(report, csv_path)
    csv_text = csv_path.read_text(encoding="utf-8-sig")
    assert "=HYPERLINK" not in csv_text.replace("'=HYPERLINK", "")
    assert "'=HYPERLINK" in csv_text

    openpyxl = pytest.importorskip("openpyxl")
    xlsx_path = tmp_path / "report.xlsx"
    report_service.export(report, xlsx_path)
    workbook = openpyxl.load_workbook(xlsx_path)
    formula_cells = [
        cell
        for row in workbook.active.iter_rows()
        for cell in row
        if cell.data_type == "f"
    ]
    assert formula_cells == []


def test_sanitize_cell_handles_leading_whitespace():
    from afet.application.report_service import _sanitize_cell

    assert _sanitize_cell("\t=1+1").startswith("'")
    assert _sanitize_cell("\r=1+1").startswith("'")
    assert _sanitize_cell(" =1+1").startswith("'")
    assert _sanitize_cell("-12.5") == "-12.5"


def test_maintenance_report_uses_performed_on(report_service, service, session_factory, audit_logger):
    from afet.domain.entities import MaintenanceRecord

    project = service.create_project("P")
    plant = service.create_plant(project.id, "PL")
    line = service.create_line(plant.id, "L")
    machine = service.create_machine(line.id, "M")
    station = service.create_station(machine.id, "S")
    device = service.create_device(Device(station_id=station.id, device_id="D1", name="Device 1"))
    service.add_maintenance_record(
        MaintenanceRecord(device_id=device.id, description="Grease", performed_by="Tech", performed_on="2020-01-15")
    )
    report = report_service.build_maintenance_report()
    records = next(section for section in report.sections if section.title == "Maintenance Records")
    assert records.rows[0][3] == "2020-01-15"


def test_fat_sat_report_has_warning_section(report_service, populated, session_factory, audit_logger):
    from afet.application.checklist_service import ChecklistService

    checklist_service = ChecklistService(session_factory, audit_logger)
    checklist = checklist_service.list_checklists()[0]
    item = checklist_service.list_items(checklist.id)[0]
    checklist_service.set_item_result(item.id, "WARNING", comment="Marginal")
    report = report_service.build_fat_sat_report()
    warning_section = next(section for section in report.sections if section.title == "Warning Items")
    assert len(warning_section.rows) == 1


def test_pdf_export_includes_all_rows(report_service, populated, tmp_path):
    pytest.importorskip("reportlab")
    report = report_service.build_commissioning_report()
    small_path = tmp_path / "small.pdf"
    report_service.export(report, small_path)

    # A section with many rows must not be silently truncated.
    from afet.application.report_service import ReportSection

    big_section = ReportSection(
        "Big", ["A", "B"], [[f"row-{index}", "Nghiệm thu nhà máy — đạt"] for index in range(250)]
    )
    report.sections.append(big_section)
    big_path = tmp_path / "big.pdf"
    report_service.export(report, big_path)
    assert big_path.stat().st_size > small_path.stat().st_size
    assert big_path.read_bytes()[:4] == b"%PDF"
