"""AFET demo: create a full demo dataset and exercise every module.

Runs against the real app data dir so the data is visible in the UI.
Idempotent: an existing "Demo Factory" project is soft-deleted first.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from afet.application.backup_service import BackupService
from afet.application.checklist_service import ChecklistService
from afet.application.io_service import IoService
from afet.application.network_service import NetworkService
from afet.application.project_service import ProjectService
from afet.application.report_service import ReportService
from afet.application.troubleshooting_service import TroubleshootingService
from afet.config import get_app_paths
from afet.domain.entities import Alarm, Device, MaintenanceRecord
from afet.infrastructure.db.session import init_database, make_session_factory
from afet.infrastructure.logging.setup import get_audit_logger, get_comm_logger, setup_logging

paths = get_app_paths()
paths.ensure()
setup_logging(paths.logs_dir)
engine = init_database(paths.db_path)
factory = make_session_factory(engine)
audit = get_audit_logger(paths.logs_dir)
comm = get_comm_logger(paths.logs_dir)

projects = ProjectService(factory, audit)
io = IoService(factory, audit)
network = NetworkService(comm)
backups = BackupService(factory, audit, paths.backups_dir)
trouble = TroubleshootingService(factory, audit)
checklists = ChecklistService(factory, audit)
reports = ReportService(factory, audit)

print("=== 0. CLEANUP PREVIOUS DEMO ===")
for existing in projects.list_projects():
    if existing.name == "Demo Factory":
        projects.delete_project(existing.id)
        print(f"  Soft-deleted previous demo project #{existing.id} (cascade)")

print("=== 1. PROJECT HIERARCHY ===")
project = projects.create_project("Demo Factory", "Demo project for AFET v1.0")
plant = projects.create_plant(project.id, "Plant A")
line = projects.create_line(plant.id, "Assembly Line 1")
machine = projects.create_machine(line.id, "Machine 01")
station = projects.create_station(machine.id, "Station A")
print(f"  Project #{project.id} -> Plant #{plant.id} -> Line #{line.id} -> Machine #{machine.id} -> Station #{station.id}")

print("=== 2. DEVICES ===")
devices = [
    Device(station_id=station.id, device_id="PLC-100", name="Main PLC", device_type="PLC",
           manufacturer="Siemens", model="S7-1500", serial_number="SN-001", firmware_version="V3.1",
           ip_address="192.168.1.10", protocol="PROFINET", location="Cabinet 1"),
    Device(station_id=station.id, device_id="HMI-100", name="Operator HMI", device_type="HMI",
           manufacturer="Siemens", model="TP1200", serial_number="SN-002", firmware_version="V17",
           ip_address="192.168.1.11", protocol="PROFINET", location="Cabinet 1"),
    Device(station_id=station.id, device_id="SRV-100", name="Conveyor Servo", device_type="Servo Drive",
           manufacturer="Omron", model="1S", serial_number="SN-003", firmware_version="V2.5",
           ip_address="192.168.1.12", protocol="EtherCAT", location="Axis 1"),
    Device(station_id=station.id, device_id="CAM-100", name="Vision Camera", device_type="Vision Camera",
           manufacturer="Cognex", model="IS8402", serial_number="SN-004", firmware_version="6.1",
           ip_address="192.168.1.13", protocol="Ethernet TCP/IP", location="Station A"),
]
created_devices = [projects.create_device(d) for d in devices]
print(f"  Created {len(created_devices)} devices: {', '.join(d.device_id for d in created_devices)}")

print("=== 3. MAINTENANCE HISTORY ===")
projects.add_maintenance_record(MaintenanceRecord(
    device_id=created_devices[0].id, description="Firmware update to V3.1", performed_by="Nguyen Van A",
    performed_on="2026-12-01"))
print("  1 maintenance record added to PLC-100")

print("=== 4. I/O COMMISSIONING ===")
sample = Path(__file__).resolve().parent.parent / "samples" / "io_list_sample.csv"
result = io.import_io_list(station.id, sample)
print(f"  Imported: {result.created} created, {result.updated} updated, {len(result.errors)} errors")
points = io.list_points(station_id=station.id)
for point in points[:4]:
    status = "PASS" if point.io_type in ("DI", "DO") else "WARNING"
    io.record_test(point.id, status, actual_value="ON" if point.io_type == "DI" else "12.1 mA",
                   tested_by="Nguyen Van A", comment="Demo test")
print(f"  Recorded test results for 4 of {len(points)} points")
summary = io.summary(station.id)
print(f"  Summary: {summary}")

print("=== 5. NETWORK DIAGNOSTIC ===")
ping = network.ping("127.0.0.1")
print(f"  Ping localhost: success={ping.success}, rtt={ping.rtt_ms} ms")
port = network.check_port("127.0.0.1", 445)
print(f"  TCP 127.0.0.1:445 open={port.open} ({port.response_ms} ms)")
interfaces = network.list_interfaces()
print(f"  Interfaces: {len(interfaces)} found")
adapters = network.list_adapters()
print(f"  Protocol adapters: {len(adapters)} declared, available={sum(1 for a in adapters if a.is_available())}")

print("=== 6. BACKUP & VERSION ===")
backup = backups.create_backup("PLC-100 Program", category="PLC Project", machine_id=machine.id,
                               device_id=created_devices[0].id, description="Demo backup")
v1_file = paths.data_dir / "demo_plc_v1.txt"
v1_file.write_text("PROGRAM VERSION 1\nLD I0.0\nOUT Q0.0\n", encoding="utf-8")
v1 = backups.import_version(backup.id, v1_file, notes="Initial program", created_by="Nguyen Van A")
v2_file = paths.data_dir / "demo_plc_v2.txt"
v2_file.write_text("PROGRAM VERSION 2\nLD I0.0\nOUT Q0.0\nLD I0.1\nOUT Q0.1\n", encoding="utf-8")
v2 = backups.import_version(backup.id, v2_file, notes="Added Q0.1", created_by="Nguyen Van A")
print(f"  Backup #{backup.id}: v{v1.version_number} + v{v2.version_number} imported")
verify = backups.verify_version(v2.id)
print(f"  Verify v{v2.version_number}: {verify.status} — {verify.message}")
compare = backups.compare_versions(v1.id, v2.id)
print(f"  Compare v1 vs v2: same_hash={compare.same_hash}, diff lines={len(compare.diff_lines)}")
checklist_steps = backups.restore_checklist(v2.id)
print(f"  Restore checklist: {len(checklist_steps)} manual steps generated")

print("=== 7. TROUBLESHOOTING KB ===")
alarm = trouble.create_alarm(Alarm(
    alarm_code="ALM-101", description="Servo overload on conveyor axis",
    severity="CRITICAL", machine_id=machine.id, device_id=created_devices[2].id,
    root_cause="Mechanical binding in conveyor chain",
    corrective_action="Cleared jam, re-lubricated chain",
    preventive_action="Weekly chain inspection added to PM plan",
    resolution_time_minutes=45, related_document="Maintenance manual p.42"))
trouble.add_record(alarm.id, notes="Occurred during startup, cleared after jam removal",
                   resolved_by="Nguyen Van A")
found = trouble.list_alarms(text="overload")
print(f"  Alarm ALM-101 created; search 'overload' -> {len(found)} result(s)")

print("=== 8. FAT CHECKLIST ===")
checklist = checklists.create_checklist("FAT Machine 01", "FAT", machine_id=machine.id)
items = checklists.list_items(checklist.id)
print(f"  Checklist #{checklist.id} created with {len(items)} template items")
for item in items:
    evidence = "evidence/demo.jpg" if item.requires_evidence else ""
    checklists.set_item_result(item.id, "PASS", actual_result="Verified", evidence_path=evidence,
                               responsible_person="Nguyen Van A")
signed = checklists.sign_off(checklist.id, "Nguyen Van A")
print(f"  All items PASS -> sign-off: {signed.status} by {signed.signed_off_by}")

print("=== 9. ELECTRICAL & MOTION CALCS ===")
from afet.application.electrical_calcs import current_4_20ma, ohm_law  # noqa: E402 - demo script section
from afet.application.motion_calcs import motion_profile  # noqa: E402 - demo script section

ohm = ohm_law(voltage=24.0, resistance=100.0)
print(f"  Ohm's Law: V=24, R=100 -> I={ohm.value} {ohm.unit}")
ma = current_4_20ma(current_ma=12.0)
print(f"  4-20 mA: 12 mA -> {ma.value} {ma.unit}")
profile = motion_profile(distance_mm=100.0, v_max_mm_s=100.0, accel_mm_s2=500.0, decel_mm_s2=500.0)
print(f"  Motion profile: 100 mm @ 100 mm/s -> total {profile.total_time:.3f} s, triangular={profile.triangular}")

print("=== 10. REPORTS ===")
out_dir = paths.data_dir / "demo_reports"
out_dir.mkdir(exist_ok=True)
for name, builder, suffix in [
    ("commissioning", reports.build_commissioning_report, ".html"),
    ("io_test", reports.build_io_test_report, ".csv"),
    ("device_inventory", reports.build_device_inventory_report, ".xlsx"),
    ("fat_sat", reports.build_fat_sat_report, ".pdf"),
]:
    report = builder()
    out = out_dir / f"{name}{suffix}"
    reports.export(report, out)
    print(f"  {report.title}: {out.name} ({out.stat().st_size} bytes)")

print("=== 11. DASHBOARD STATS ===")
stats = projects.dashboard_stats()
print(f"  {stats}")

print()
print("DEMO COMPLETE — open the app to see the data.")
