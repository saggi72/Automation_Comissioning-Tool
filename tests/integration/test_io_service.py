"""Integration tests for the I/O commissioning service."""

from __future__ import annotations

import csv

import pytest

from afet.application.io_service import IoService
from afet.domain.entities import Device, IoPoint
from afet.domain.enums import IoTestStatus
from afet.domain.validation import ValidationError


@pytest.fixture()
def io_service(session_factory, audit_logger):
    return IoService(session_factory, audit_logger)


@pytest.fixture()
def station(service):
    project = service.create_project("Factory A")
    plant = service.create_plant(project.id, "Plant 1")
    line = service.create_line(plant.id, "Line 1")
    machine = service.create_machine(line.id, "Machine 01")
    return service.create_station(machine.id, "Station A")


SAMPLE_CSV = (
    "Tag,Description,Type,PLC Address,Terminal,Module,Channel,Expected State,Unit,Range Min,Range Max,Comment\n"
    "DI-001,Start button,DI,%I0.0,X1-1,DI16-1,0,ON,,,,\n"
    "DO-001,Conveyor motor,DO,%Q0.0,X2-1,DO16-1,0,ON,,,,\n"
    "AI-001,Pressure transmitter,AI,%IW64,X3-1,AI8-1,0,4-20mA,bar,0,10,\n"
)


def _write_csv(tmp_path, content: str, name: str = "io.csv"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_import_csv_creates_points(io_service, station, tmp_path):
    result = io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    assert result.created == 3
    assert result.updated == 0
    assert result.errors == []
    points = io_service.list_points(station_id=station.id)
    assert [p.tag for p in points] == ["AI-001", "DI-001", "DO-001"]
    ai = next(p for p in points if p.tag == "AI-001")
    assert ai.io_type == "AI"
    assert ai.range_min == 0.0
    assert ai.range_max == 10.0
    assert ai.unit == "bar"


def test_import_maps_device_by_device_id(io_service, service, station, tmp_path):
    service.create_device(Device(station_id=station.id, device_id="PLC-100", name="Main PLC"))
    content = "Tag,Type,Device\nDI-001,DI,PLC-100\n"
    io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    points = io_service.list_points(station_id=station.id)
    assert all(p.device_id is not None for p in points)


def test_import_reports_row_errors_and_continues(io_service, station, tmp_path):
    content = (
        "Tag,Description,Type,PLC Address\n"
        "DI-001,Good row,DI,%I0.0\n"
        ",Missing tag,DI,%I0.1\n"
        "DI-003,Bad type,XX,%I0.2\n"
        "DI-004,Another good row,DI,%I0.3\n"
    )
    result = io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    assert result.created == 2
    assert len(result.errors) == 2
    assert "Row 3" in result.errors[0]
    assert "Row 4" in result.errors[1]


def test_reimport_updates_existing_and_preserves_status(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    io_service.record_test(point.id, IoTestStatus.PASS.value, actual_value="ON")

    updated_csv = SAMPLE_CSV.replace("Start button", "Start button v2")
    result = io_service.import_io_list(station.id, _write_csv(tmp_path, updated_csv, "io2.csv"))
    assert result.updated == 3
    assert result.created == 0
    refreshed = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    assert refreshed.description == "Start button v2"
    assert refreshed.test_status == IoTestStatus.PASS.value


def test_import_rejects_unknown_station(io_service, tmp_path):
    with pytest.raises(ValidationError):
        io_service.import_io_list(9999, _write_csv(tmp_path, SAMPLE_CSV))


def test_import_rejects_unsupported_file_type(io_service, station, tmp_path):
    path = tmp_path / "io.txt"
    path.write_text("Tag\nDI-001\n", encoding="utf-8")
    with pytest.raises(ValidationError):
        io_service.import_io_list(station.id, path)


def test_record_test_updates_point_and_creates_result(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    result = io_service.record_test(
        point.id,
        IoTestStatus.FAIL.value,
        actual_value="OFF",
        comment="No signal at terminal",
        tested_by="Engineer A",
    )
    assert result.id is not None
    assert result.status == IoTestStatus.FAIL.value
    refreshed = io_service.get_point(point.id)
    assert refreshed.test_status == IoTestStatus.FAIL.value
    assert refreshed.actual_state == "OFF"
    history = io_service.list_test_results(point.id)
    assert len(history) == 1
    assert history[0].tested_by == "Engineer A"


def test_record_test_rejects_invalid_status(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = io_service.list_points(station_id=station.id)[0]
    with pytest.raises(ValidationError):
        io_service.record_test(point.id, "MAYBE")


def test_record_test_rejects_unknown_point(io_service):
    with pytest.raises(ValidationError):
        io_service.record_test(9999, IoTestStatus.PASS.value)


def test_summary_counts_by_status(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    points = io_service.list_points(station_id=station.id)
    io_service.record_test(points[0].id, IoTestStatus.PASS.value)
    io_service.record_test(points[1].id, IoTestStatus.FAIL.value)
    counts = io_service.summary(station.id)
    assert counts[IoTestStatus.PASS.value] == 1
    assert counts[IoTestStatus.FAIL.value] == 1
    assert counts[IoTestStatus.NOT_TESTED.value] == 1


def test_filters_by_type_module_status_and_text(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    assert len(io_service.list_points(station_id=station.id, io_type="DI")) == 1
    assert len(io_service.list_points(station_id=station.id, module="DI16-1")) == 1
    assert len(io_service.list_points(station_id=station.id, text="Pressure")) == 1
    point = io_service.list_points(station_id=station.id, io_type="DO")[0]
    io_service.record_test(point.id, IoTestStatus.PASS.value)
    assert len(io_service.list_points(station_id=station.id, status=IoTestStatus.PASS.value)) == 1
    assert len(io_service.list_points(station_id=station.id, status=IoTestStatus.FAIL.value)) == 0


def test_export_csv_contains_results(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    io_service.record_test(point.id, IoTestStatus.PASS.value, actual_value="ON", tested_by="Engineer A")
    export_path = tmp_path / "results.csv"
    count = io_service.export_results(export_path, station_id=station.id)
    assert count == 3
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3
    di_row = next(row for row in rows if row["Tag"] == "DI-001")
    assert di_row["Status"] == "PASS"
    assert di_row["Actual State"] == "ON"
    assert di_row["Last Tested By"] == "Engineer A"


def test_export_excel_roundtrip(io_service, station, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    export_path = tmp_path / "results.xlsx"
    count = io_service.export_results(export_path, station_id=station.id)
    assert count == 3
    workbook = openpyxl.load_workbook(export_path)
    sheet = workbook.active
    assert sheet.max_row == 4  # header + 3 points
    assert sheet.cell(row=1, column=1).value == "Tag"


def test_import_excel(io_service, station, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Tag", "Description", "Type", "PLC Address"])
    sheet.append(["DI-001", "Start button", "DI", "%I0.0"])
    sheet.append(["DO-001", "Motor", "DO", "%Q0.0"])
    path = tmp_path / "io.xlsx"
    workbook.save(path)
    result = io_service.import_io_list(station.id, path)
    assert result.created == 2
    assert result.errors == []


def test_delete_point_soft_deletes(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = io_service.list_points(station_id=station.id)[0]
    io_service.delete_point(point.id)
    assert io_service.get_point(point.id) is None
    assert len(io_service.list_points(station_id=station.id)) == 2


def test_import_writes_audit_log(io_service, service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    logs = service.recent_audit_logs()
    assert any(log.action == "IMPORT" and log.entity_type == "IoPoint" for log in logs)


def test_record_test_writes_audit_log(io_service, service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = io_service.list_points(station_id=station.id)[0]
    io_service.record_test(point.id, IoTestStatus.PASS.value)
    logs = service.recent_audit_logs()
    assert any(log.action == "TEST" for log in logs)


# -- regression tests after independent review ---------------------------------


def test_duplicate_tag_in_file_is_row_error(io_service, station, tmp_path):
    content = (
        "Tag,Description,Type\n"
        "DI-001,First,DI\n"
        "DI-001,Second,DI\n"
    )
    result = io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    assert result.created == 1
    assert len(result.errors) == 1
    assert "duplicate tag" in result.errors[0]
    points = io_service.list_points(station_id=station.id)
    assert points[0].description == "First"


def test_reimport_preserves_comment_when_column_absent(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    io_service.record_test(point.id, IoTestStatus.PASS.value, comment="Verified at panel")

    partial = "Tag,Description\nDI-001,Start button renamed\n"
    io_service.import_io_list(station.id, _write_csv(tmp_path, partial, "partial.csv"))
    refreshed = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    assert refreshed.description == "Start button renamed"
    assert refreshed.comment == "Verified at panel"
    assert refreshed.test_status == IoTestStatus.PASS.value


def test_missing_tag_column_raises(io_service, station, tmp_path):
    content = "Description,Type\nNo tag column,DI\n"
    with pytest.raises(ValidationError):
        io_service.import_io_list(station.id, _write_csv(tmp_path, content))


def test_unknown_device_ref_is_row_error(io_service, station, tmp_path):
    content = "Tag,Type,Device\nDI-001,DI,UNKNOWN-DEV\n"
    result = io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    assert result.created == 0
    assert len(result.errors) == 1
    assert "unknown device" in result.errors[0]


def test_export_sanitizes_formula_injection(io_service, station, tmp_path):
    content = 'Tag,Description,Type\nDI-001,=HYPERLINK("http://evil"),DI\n'
    io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    export_path = tmp_path / "results.csv"
    io_service.export_results(export_path, station_id=station.id)
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["Description"].startswith("'=")


def test_export_keeps_negative_numbers_unsanitized(io_service, station, tmp_path):
    content = "Tag,Type,Range Min\nAI-001,AI,-5\n"
    io_service.import_io_list(station.id, _write_csv(tmp_path, content))
    export_path = tmp_path / "results.csv"
    io_service.export_results(export_path, station_id=station.id)
    with export_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["Range Min"] == "-5"


def test_excel_numeric_cells_normalized(io_service, station, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Tag", "Type", "Channel"])
    sheet.append(["DI-001", "DI", 3])
    path = tmp_path / "io.xlsx"
    workbook.save(path)
    io_service.import_io_list(station.id, path)
    point = io_service.list_points(station_id=station.id)[0]
    assert point.channel == "3"


def test_record_test_preserves_actual_state_when_value_empty(io_service, station, tmp_path):
    io_service.import_io_list(station.id, _write_csv(tmp_path, SAMPLE_CSV))
    point = next(p for p in io_service.list_points(station_id=station.id) if p.tag == "DI-001")
    io_service.record_test(point.id, IoTestStatus.PASS.value, actual_value="ON")
    io_service.record_test(point.id, IoTestStatus.WARNING.value, actual_value="")
    refreshed = io_service.get_point(point.id)
    assert refreshed.test_status == IoTestStatus.WARNING.value
    assert refreshed.actual_state == "ON"


def test_import_rejects_oversized_file(io_service, station, tmp_path, monkeypatch):
    io_service.MAX_IMPORT_BYTES = 10
    path = _write_csv(tmp_path, SAMPLE_CSV)
    with pytest.raises(ValidationError):
        io_service.import_io_list(station.id, path)
