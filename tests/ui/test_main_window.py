"""UI smoke tests: main window builds, navigation works, pages refresh.

Runs with the offscreen Qt platform (no display required).
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from afet.application.backup_service import BackupService
from afet.application.checklist_service import ChecklistService
from afet.application.io_service import IoService
from afet.application.knowledge_service import KnowledgeService
from afet.application.network_service import NetworkService
from afet.application.production_service import ProductionService
from afet.application.project_service import ProjectService
from afet.application.report_service import ReportService
from afet.application.troubleshooting_service import TroubleshootingService
from afet.config import AppPaths
from afet.domain.entities import Device
from afet.infrastructure.db.session import init_database, make_session_factory
from afet.ui.main_window import NAV_ITEMS, MainWindow


@pytest.fixture()
def window(qtbot, tmp_path, audit_logger, comm_logger):
    engine = init_database(tmp_path / "ui.db")
    factory = make_session_factory(engine)
    service = ProjectService(factory, audit_logger)
    io_service = IoService(factory, audit_logger)
    network_service = NetworkService(comm_logger)
    paths = AppPaths.from_data_dir(tmp_path)
    paths.ensure()
    backup_service = BackupService(factory, audit_logger, paths.backups_dir)
    troubleshooting_service = TroubleshootingService(factory, audit_logger)
    checklist_service = ChecklistService(factory, audit_logger)
    report_service = ReportService(factory, audit_logger)
    production_service = ProductionService(factory, audit_logger)
    knowledge_service = KnowledgeService(factory, audit_logger, paths.documents_dir)
    main_window = MainWindow(
        service,
        io_service,
        network_service,
        backup_service,
        troubleshooting_service,
        checklist_service,
        report_service,
        production_service,
        knowledge_service,
        paths,
    )
    qtbot.addWidget(main_window)
    yield main_window, service, io_service
    engine.dispose()


def _build_station(service):
    project = service.create_project("Factory A")
    plant = service.create_plant(project.id, "Plant 1")
    line = service.create_line(plant.id, "Line 1")
    machine = service.create_machine(line.id, "Machine 01")
    return service.create_station(machine.id, "Station A")


def test_main_window_builds_with_all_pages(window):
    main_window, _, _ = window
    assert main_window._stack.count() == len(NAV_ITEMS)
    for name, _icon in NAV_ITEMS:
        assert name in main_window._pages


def test_navigation_switches_pages(window):
    main_window, _, _ = window
    for name, _icon in NAV_ITEMS:
        main_window.navigate(name)
        assert main_window._stack.currentWidget() is main_window._pages[name]


def test_explorer_shows_empty_state(window):
    main_window, _, _ = window
    assert main_window._explorer.topLevelItemCount() == 1
    assert "No projects" in main_window._explorer.topLevelItem(0).text(0)


def test_explorer_reflects_database(window):
    main_window, service, _ = window
    station = _build_station(service)
    service.create_device(Device(station_id=station.id, device_id="PLC-100", name="Main PLC"))

    main_window.refresh_all()

    top = main_window._explorer.topLevelItem(0)
    assert top.text(0) == "Factory A"
    plant_item = top.child(0)
    line_item = plant_item.child(0)
    machine_item = line_item.child(0)
    station_item = machine_item.child(0)
    device_item = station_item.child(0)
    assert "PLC-100" in device_item.text(0)


def test_dashboard_updates_after_data(window):
    main_window, service, _ = window
    service.create_project("Factory A")
    main_window.refresh_all()
    assert main_window._dashboard._card_projects.value_label.text() == "1"


def test_commissioning_page_lists_stations(window):
    main_window, service, _ = window
    _build_station(service)
    main_window.refresh_all()
    page = main_window._pages["Commissioning"]
    assert page._station_combo.count() == 1
    assert "Station A" in page._station_combo.currentText()


def test_commissioning_page_shows_imported_points(window, tmp_path):
    main_window, service, io_service = window
    station = _build_station(service)
    csv_path = tmp_path / "io.csv"
    csv_path.write_text(
        "Tag,Description,Type,PLC Address\nDI-001,Start button,DI,%I0.0\nDO-001,Motor,DO,%Q0.0\n",
        encoding="utf-8",
    )
    io_service.import_io_list(station.id, csv_path)
    main_window.refresh_all()
    page = main_window._pages["Commissioning"]
    assert page._table.rowCount() == 2
    assert page._table.item(0, 0).text() == "DI-001"


def test_network_page_shows_interfaces_and_adapters(window):
    main_window, _, _ = window
    page = main_window._pages["Network"]
    assert page._interfaces_table.rowCount() >= 1
    assert page._adapters_table.rowCount() >= 4
    capability_by_id = {
        page._adapters_table.item(row, 0).text(): page._adapters_table.item(row, 4).text()
        for row in range(page._adapters_table.rowCount())
    }
    # Implemented adapters report IMPLEMENTED; the rest stay NOT_AVAILABLE.
    assert capability_by_id["modbus_tcp"] == "IMPLEMENTED"
    assert capability_by_id["mqtt"] == "IMPLEMENTED"
    assert capability_by_id["opc_ua"] == "NOT_AVAILABLE"


def test_backup_page_shows_backups_and_versions(window, tmp_path):
    main_window, _, _ = window
    page = main_window._pages["Backup"]
    assert page._backups_table.rowCount() == 0
    assert page._backups_empty.isVisible() or not page._backups_table.isVisible()

    backup_service = main_window._backup_service
    backup = backup_service.create_backup("PLC program")
    source = tmp_path / "program.txt"
    source.write_text("line 1\n", encoding="utf-8")
    backup_service.import_version(backup.id, source, created_by="Engineer A")
    page.refresh()

    assert page._backups_table.rowCount() == 1
    assert page._backups_table.item(0, 0).text() == "PLC program"
    assert page._backups_table.item(0, 3).text() == "1"
    page._backups_table.selectRow(0)
    assert page._versions_table.rowCount() == 1
    assert page._versions_table.item(0, 0).text() == "v1"
    assert page._versions_table.item(0, 5).text() != ""  # Created timestamp column


def test_backup_page_buttons_enable_on_version_selection(window, tmp_path):
    main_window, _, _ = window
    page = main_window._pages["Backup"]
    backup_service = main_window._backup_service
    backup = backup_service.create_backup("PLC program")
    source = tmp_path / "program.txt"
    source.write_text("line 1\n", encoding="utf-8")
    backup_service.import_version(backup.id, source)
    page.refresh()
    page._backups_table.selectRow(0)

    assert page._btn_verify.isEnabled() is False
    page._versions_table.selectRow(0)
    assert page._btn_verify.isEnabled() is True
    assert page._btn_compare.isEnabled() is True
    assert page._btn_checklist.isEnabled() is True


def test_troubleshooting_page_shows_alarms(window):
    main_window, _, _ = window
    page = main_window._pages["Troubleshooting"]
    assert page._alarms_table.rowCount() == 0

    from afet.domain.entities import Alarm

    main_window._troubleshooting_service.create_alarm(
        Alarm(alarm_code="ALM-001", description="Servo overload", severity="CRITICAL")
    )
    page.refresh()
    assert page._alarms_table.rowCount() == 1
    assert page._alarms_table.item(0, 0).text() == "ALM-001"
    page._alarms_table.selectRow(0)
    assert "Servo overload" in page._details.toHtml()


def test_troubleshooting_details_escape_html(window):
    main_window, _, _ = window
    page = main_window._pages["Troubleshooting"]

    from afet.domain.entities import Alarm

    main_window._troubleshooting_service.create_alarm(
        Alarm(alarm_code="ALM-002", description="Pressure < 5 bar & rising", severity="WARNING")
    )
    page.refresh()
    page._alarms_table.selectRow(0)
    rendered = page._details.toHtml()
    assert "&lt; 5 bar &amp; rising" in rendered
    assert "<b>Pressure < 5 bar" not in rendered


def test_electrical_page_computes_ohms_law(window):
    main_window, _, _ = window
    page = main_window._pages["Electrical"]
    panel = page._panel
    panel.set_input("ohms_law", "voltage", 24.0)
    panel.set_input("ohms_law", "resistance", 100.0)
    text = panel.compute("ohms_law")
    assert "0.24" in text
    assert "Formula:" in text


def test_electrical_page_shows_fuse_warning(window):
    main_window, _, _ = window
    panel = main_window._pages["Electrical"]._panel
    panel.set_input("fuse_reference", "load_current", 10.0)
    text = panel.compute("fuse_reference")
    assert "WARNING:" in text
    assert "16" in text


def test_motion_page_computes_and_draws_profile(window):
    main_window, _, _ = window
    page = main_window._pages["Motion"]
    panel = page._panel
    panel.set_input("motor_torque", "power_kw", 1.5)
    panel.set_input("motor_torque", "rpm", 1500.0)
    text = panel.compute("motor_torque")
    assert "9.55" in text

    page._profile_distance.setValue(100.0)
    page._profile_vmax.setValue(100.0)
    page._profile_accel.setValue(500.0)
    page._profile_decel.setValue(500.0)
    page._compute_profile()
    assert "1.200" in page._profile_summary.text()
    assert page._profile_chart._profile is not None
    assert page._profile_chart._profile.triangular is False


def test_motion_profile_chart_paints_without_crash(window):
    from afet.application.motion_calcs import MotionProfile, motion_profile

    main_window, _, _ = window
    chart = main_window._pages["Motion"]._profile_chart

    chart.set_profile(motion_profile(100.0, 100.0, 500.0, 500.0))
    assert not chart.grab().isNull()

    chart.set_profile(motion_profile(5.0, 100.0, 500.0, 500.0))  # triangular
    assert not chart.grab().isNull()

    # Degenerate profile with zero peak must not crash the paint path.
    chart.set_profile(MotionProfile(total_time=1.0, peak_velocity=0.0))
    assert not chart.grab().isNull()


def test_electrical_page_combo_inputs(window):
    main_window, _, _ = window
    panel = main_window._pages["Electrical"]._panel
    from afet.application.electrical_calcs import ALUMINUM_RESISTIVITY

    panel.set_input("cable_drop", "length_m", 50.0)
    panel.set_input("cable_drop", "current_a", 10.0)
    panel.set_input("cable_drop", "cross_section_mm2", 2.5)
    panel.set_input("cable_drop", "resistivity", ALUMINUM_RESISTIVITY)
    panel.set_input("cable_drop", "phases", 3.0)
    panel.set_input("cable_drop", "supply_voltage", 400.0)
    text = panel.compute("cable_drop")
    assert "9.699" in text


def test_checklist_page_shows_checklists_and_items(window):
    main_window, _, _ = window
    page = main_window._pages["Checklist"]
    assert page._checklists_table.rowCount() == 0

    main_window._checklist_service.create_checklist("FAT Machine 01", "FAT")
    page.refresh()
    assert page._checklists_table.rowCount() == 1
    assert page._checklists_table.item(0, 0).text() == "FAT Machine 01"
    page._checklists_table.selectRow(0)
    assert page._items_table.rowCount() > 0
    assert page._items_table.item(0, 0).text() == "FAT-01"


def test_checklist_page_result_flow(window):
    main_window, _, _ = window
    page = main_window._pages["Checklist"]
    checklist = main_window._checklist_service.create_checklist("FAT", "FAT")
    page.refresh()
    page._checklists_table.selectRow(0)

    items = main_window._checklist_service.list_items(checklist.id)
    main_window._checklist_service.set_item_result(
        items[0].id, "PASS", evidence_path="evidence/psu.jpg"
    )
    page._refresh_items()
    assert page._items_table.item(0, 3).text() == "PASS"
    assert "PASS: 1" in page._summary_label.text()


def test_reports_page_previews_report(window):
    main_window, service, _ = window
    service.create_project("Factory A")
    page = main_window._pages["Reports"]
    page._preview()
    text = page._preview_box.toPlainText()
    assert "Commissioning Report" in text
    assert "Factory A" in text


def test_reports_page_exports_html(window, tmp_path):
    main_window, service, _ = window
    service.create_project("Factory A")
    page = main_window._pages["Reports"]
    report = page._build_report()
    out = tmp_path / "report.html"
    main_window._report_service.export(report, out)
    assert "Commissioning Report" in out.read_text(encoding="utf-8")


def test_production_page_shows_oee_after_import(window, tmp_path):
    main_window, service, _ = window
    project = service.create_project("P")
    plant = service.create_plant(project.id, "PL")
    line = service.create_line(plant.id, "L")
    machine = service.create_machine(line.id, "M")
    csv_path = tmp_path / "prod.csv"
    csv_path.write_text(
        "Date,Planned Minutes,Run Minutes,Units Produced,Good Units,Ideal Cycle Time (s)\n"
        "2026-12-01,480,400,1000,950,20\n",
        encoding="utf-8",
    )
    main_window._production_service.import_production_data(machine.id, csv_path)
    page = main_window._pages["Production"]
    page.refresh()
    index = page._machine_combo.findData(machine.id)
    page._machine_combo.setCurrentIndex(index)
    assert page._card_oee.value_label.text() != "—"
    assert page._card_records.value_label.text() == "1"


def test_knowledge_page_lists_and_searches(window):
    main_window, _, _ = window
    from afet.domain.entities import KnowledgeDocument

    page = main_window._pages["Knowledge Base"]
    assert page._table.rowCount() == 0
    main_window._knowledge_service.create_document(
        KnowledgeDocument(title="Servo Manual", category="Manual", tags="omron, servo")
    )
    page.refresh()
    assert page._table.rowCount() == 1
    page._table.selectRow(0)
    assert "Servo Manual" in page._details.toHtml()
    page._search.setText("omron")
    page.refresh()
    assert page._table.rowCount() == 1
    page._search.setText("nothing-matches")
    page.refresh()
    assert page._table.rowCount() == 0
