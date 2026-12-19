# AFET — Changelog

## [M10 stage 2 — OPC UA adapter] — 2026-12-19

### Added

- **OPC UA adapter** (`afet/infrastructure/network/opc_ua.py`): read-only node value reader qua asyncua; event loop riêng trong background thread; diagnostics events; validate endpoint/node_id.
- **Tests với simulator:** `tests/integration/test_opcua_adapter.py` — 9 tests với asyncua server trong thread (đọc node value, lỗi kết nối, node không tồn tại, diagnostics, registry).
- `asyncua>=2.0` trong `requirements.txt`.

### Changed

- Registry: `opc_ua` chuyển từ `NOT_AVAILABLE` → `IMPLEMENTED`. Còn lại `NOT_AVAILABLE`: `modbus_rtu`, `profinet`, `ethernet_ip`.
- Tests cũ cập nhật theo capability mới.

### Verified

- 298/298 tests pass (bao gồm 9 OPC UA tests mới); ruff clean.
- **Lưu ý:** kết quả với **simulator** (asyncua server) — real hardware NOT_VERIFIED.

### Installer build verified (TD-010)

- PyInstaller rebuild với OPC UA: `dist/AFET/AFET.exe` chạy ổn định, migrations 0001→0007 OK.
- Inno Setup build: `dist/installer/AFET-1.1.0-setup.exe` (47 MB) — compile thành công.

## [M12 — Performance & Distribution] — 2026-12-19

### Added

- `ProjectService.hierarchy_snapshot()` + `HierarchySnapshot` — load toàn bộ cây Plant→Device trong **6 queries cố định** (một per table) thay vì N+1.
- `tests/integration/test_performance.py` — 3 benchmarks: đếm query (đúng 6), thời gian load cây trung bình (<1s), đầy đủ các cấp.
- `scripts/installer.iss` — Inno Setup script tạo installer Windows từ `dist/AFET/` (giữ dữ liệu người dùng khi uninstall).
- `docs/RELEASE_CHECKLIST.md` — thêm mục Installer, Code signing (signtool commands), Update architecture (không auto-update âm thầm).

### Changed

- `MainWindow._refresh_explorer()` dùng `hierarchy_snapshot()` — loại bỏ N+1 queries.

### Verified

- 289/289 tests pass; ruff clean.
- Installer build: NOT_VERIFIED (chưa cài Inno Setup trên máy này).
- Code signing: NOT_APPLICABLE (chưa có chứng chỉ doanh nghiệp).

## [M11 — Production & Knowledge] — 2026-12-19

### Verified (TD-007 đã giải quyết ở `e7a15ef`)

Xác minh end-to-end 7 workflow theo yêu cầu M11 — tất cả hoạt động với dữ liệu thật:

| Workflow | Kết quả verify |
|---|---|
| Production data import | 8 records + 12 downtime events, 0 errors |
| Cycle Time Analysis | 8 điểm (s/unit theo ngày) |
| OEE calculations | A=0.918, P=0.957, Q=0.972, OEE=0.854 |
| Downtime analysis | Pareto: Material shortage 130 min, Changeover 85 min |
| Alarm Pareto | ALM-101 ×3, ALM-202 ×1 |
| Knowledge Base search | Tìm theo tag "siemens" → 1 kết quả |
| Troubleshooting records | 3 records cho ALM-101 |

### Added

- `TroubleshootingService.alarm_pareto()` — phân tích tần suất alarm theo alarm code (Pareto), đếm troubleshooting records per alarm.
- 2 tests cho alarm Pareto (`test_alarm_pareto_counts_records_per_code`, `test_alarm_pareto_empty_when_no_records`).

### Notes

- Không dùng dữ liệu demo như dữ liệu production đã xác minh — sample CSVs là dữ liệu minh họa cho import workflow.
- 286/286 tests pass; ruff clean.

## [M10 — Industrial Protocol Integration] — 2026-12-19

### Added

- **Adapter contract mở rộng** (`afet/domain/adapters.py`): `ConnectionState`, `AdapterError`, `DiagnosticEvent`, `ReadResult`; `ProtocolAdapter` ABC đầy đủ lifecycle (connect/disconnect/read/diagnostics/state).
- **Modbus TCP adapter** (`afet/infrastructure/network/modbus_tcp.py`): read-only holding/input registers qua pymodbus, validate range (max 125), diagnostics events, hỗ trợ cả API `device_id` (pymodbus ≥3.10) và `slave` (cũ).
- **MQTT adapter** (`afet/infrastructure/network/mqtt.py`): read-only subscriber qua paho-mqtt, subscribe + latest payload per topic, diagnostics events.
- **Tests với simulator thật:**
  - `tests/integration/test_modbus_adapter.py` — 9 tests với pymodbus server trong thread (đọc holding/input registers, lỗi kết nối, range validation, diagnostics).
  - `tests/integration/test_mqtt_adapter.py` — 8 tests với amqtt broker trong thread (subscribe + nhận message, lỗi kết nối, diagnostics).
- `pymodbus>=3.10`, `paho-mqtt>=2.0` trong `requirements.txt`.

### Changed

- Registry: `modbus_tcp` và `mqtt` chuyển từ `NOT_AVAILABLE` → `IMPLEMENTED`; `modbus_rtu`, `opc_ua`, `profinet`, `ethernet_ip` vẫn `NOT_AVAILABLE` (trung thực).
- Tests cũ cập nhật để phản ánh trạng thái capability mới.

### Verified

- 284/284 tests pass (bao gồm 17 tests adapter mới).
- `ruff check`: All checks passed.
- **Lưu ý:** kết quả adapter là với **simulator** (pymodbus server / amqtt broker) — chưa phải phần cứng thật. Real hardware validation: NOT_VERIFIED.

## [M09 — CI/CD & Release Engineering] — 2026-12-19

### Added

- `.github/workflows/ci.yml` — CI trên `windows-latest`: ruff static checks, pytest (offscreen Qt), pip-audit.
- `.github/workflows/release.yml` — release workflow khi push tag `v*`: test → icon → PyInstaller one-folder → verify exe + migrations → zip artifact → GitHub Release.
- `ruff.toml` — cấu hình lint (py312, line-length 120, rules E/F/W/I/UP/B/S/PLW/RUF; ignore false positive cho tiếng Việt).
- `ruff>=0.8` trong `requirements.txt`.

### Changed

- Toàn bộ codebase pass `ruff check` (116 auto-fix + fix thủ công: unused imports/variables, import order, datetime.timezone.utc → UTC, quoted annotations).
- `scripts/demo_seed.py` — import chuyển vào section với noqa hợp lệ.

### Verified

- `ruff check afet tests scripts`: All checks passed.
- 267/267 tests pass sau khi fix lint.

## [M08 — Security & Quality] — 2026-12-19

### Added

- `UTCDateTime` TypeDecorator (`afet/infrastructure/db/models.py`): timestamps lưu naive UTC trong SQLite, trả tz-aware UTC cho ứng dụng — khắc phục TD-008.
- `tests/integration/test_timestamps.py` — 6 tests cho naive/aware datetime handling.
- `docs/SECURITY_REVIEW.md` — security review thủ công + dependency audit (TD-011).
- `docs/TECHNICAL_DEBT.md` — xác minh lại toàn bộ TD-001→TD-011 với source thực tế.
- `docs/ROADMAP.md` — roadmap post-v1.0.0 (M08–M12).

### Changed

- Tất cả cột `DateTime` trong ORM models chuyển sang `UTCDateTime` (8 cột).

### Verified

- `pip-audit -r requirements.txt`: không có lỗ hổng đã biết.
- Tương thích ngược: DB cũ (naive timestamps) đọc ra tz-aware UTC đúng, không cần migration.
- 267/267 tests pass.

## [M08 — Production & Knowledge] — 2026-12-18

### Added

- Domain: `KnowledgeCategory` (11 loại tài liệu); entities `ProductionRecord`, `DowntimeEvent`, `KnowledgeDocument`; validation đầy đủ.
- Database: bảng `production_records`, `downtime_events`, `knowledge_documents` + Alembic migration `0007_production_knowledge`.
- `ProductionService`: import production data + downtime events (CSV/Excel, lỗi từng dòng), OEE (Availability × Performance × Quality), UPH, MTBF/MTTR, downtime Pareto, cycle time distribution, OEE trend theo ngày.
- `KnowledgeService`: CRUD tài liệu, attach file (copy vào storage), search text/tag/category, liên kết machine/device.
- UI: Production page (machine selector, import, 8 stat cards, 3 chart QPainter) + Knowledge Base page (search/filter, bảng, detail panel HTML-escaped, dialogs) — thay thế 2 placeholder cuối cùng.
- Sample data: `samples/production_sample.csv`, `samples/downtime_sample.csv`.
- Tests: 261 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- Excel date cells chuyển thành ISO date (trước đó thành datetime string phá date-range filter) + Excel roundtrip test.
- `_to_int` xử lý comma decimals; detail panel refresh sau edit; xóa dead code; docs counts chính xác.

### Notes

- OEE được unit test với giá trị tính tay; chia 0 xử lý an toàn.
- Import giới hạn 50 MB; audit log sanitize CR/LF.

## [M07] — 2026-12-18

### Added

- Version bump `1.0.0` — baseline release.
- Icon generator `scripts/make_icon.py` (Pillow) → `assets/afet.ico` + `assets/afet.png`.
- PyInstaller spec `afet.spec` (one-folder, migrations + qtawesome data, hidden imports) + `scripts/build.ps1`.
- `docs/USER_GUIDE.md` — hướng dẫn sử dụng 14 khu vực UI + quy trình làm việc điển hình.
- `docs/RELEASE_CHECKLIST.md` — quy trình phát hành 6 bước.
- README cập nhật: build + chạy + tài liệu.

### Notes

- Code signing / installer MSI / auto-update: ghi trong release checklist như bước tương lai.

### Fixed (sau review độc lập)

- `requirements.txt` bổ sung `pillow` + `pyinstaller` — build tái lập được từ môi trường sạch.
- `scripts/build.ps1`: kiểm tra `$LASTEXITCODE` sau bước icon; bước 4/4 xác minh output tồn tại.
- `afet.spec`: thêm Windows version resource (`scripts/version_info.txt`, v1.0.0).
- USER_GUIDE: sửa các mô tả không khớp code (Devices double-click, cột import I/O, status bar, dashboard, vị trí file mẫu).
- `scripts/make_icon.py`: chuyển `import math` lên đầu module.

## [M06] — 2026-12-18

### Added

- Domain: `ChecklistType` (FAT/SAT/Commissioning/Electrical/Network/Safety), `ChecklistStatus`, `ChecklistItemStatus` (7 trạng thái); entities `Checklist`, `ChecklistItem`; validation.
- Database: bảng `checklists`, `checklist_items` + Alembic migration `0006_checklists`.
- Repositories: `ChecklistRepository` (search type/machine), `ChecklistItemRepository` (status_counts GROUP BY).
- `ChecklistService`: 6 built-in templates, create/add_item/set_item_result (PASS cần evidence nếu item yêu cầu; WAIVED cần comment), sign_off (chỉ khi mọi item đã có kết quả), summary, soft delete cascade.
- `ReportService`: 8 loại báo cáo từ dữ liệu thật (Commissioning, I/O Test, Device Inventory, Backup, Troubleshooting, FAT/SAT, Maintenance, Network); render HTML/CSV/Excel/PDF (reportlab); failed/warning items liệt kê riêng; audit log.
- UI: Checklist page (checklists + items + set result + sign-off) + Reports page (preview + export) + dialogs.
- Tests: 234 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- Formula injection trong CSV/Excel qua project info/summary — sanitize toàn bộ giá trị (kể cả key), chống bypass bằng whitespace đầu chuỗi.
- Checklist đã sign-off không thể sửa (set result/add item bị chặn); re-sign-off bị từ chối; state COMPLETED khi mọi item đã có kết quả; duplicate item_id bị từ chối.
- Maintenance report dùng `performed_on` thay vì `created_at`.
- PDF: đăng ký font TTF hỗ trợ tiếng Việt (Arial/Segoe UI/Tahoma/DejaVuSans), cell dùng Paragraph để wrap, không truncate dòng (reportlab tự phân trang).
- FAT/SAT report thêm section Warning Items; UI disable Set Result/Sign Off khi đã sign-off; reportlab thêm vào requirements.

### Notes

- reportlab cài thành công; PDF export hoạt động (test kiểm tra magic bytes %PDF).
- Production Analyzer giữ placeholder (chưa có nguồn dữ liệu sản xuất).

## [M05] — 2026-12-18

### Added

- Domain: `CalcResult` (value/unit/formula/note/warnings/errors), `CalcInput`, `CalcDef` — calculator declarative.
- Electrical calcs (11): Ohm's Law, Voltage Divider, Power, Cable Voltage Drop (1-phase/3-phase, Cu/Al), Power Supply Sizing, Fuse Selection Reference (warning bắt buộc), Relay Coil, RC Time Constant, Analog Signal Scaling, 4–20 mA Converter, 0–10 V Converter.
- Motion calcs (9): RPM ↔ Linear Speed, Gear Ratio, Motor Torque, Acceleration/Deceleration Time, Pulse-to-Distance, Encoder Resolution, Electronic Gear Ratio + Motion Profile (trapezoidal/triangular).
- UI: CalculatorPanel (form động dùng chung) + MotionProfileChart (QPainter); Electrical page (calculators + NPN/PNP & wiring reference tab) + Motion page (calculators + profile chart).
- Tests: 192 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- Fuse reference cho load lớn không còn tự mâu thuẫn; MotionProfileChart guard peak=0 chống crash.
- Validate phases; electronic gear ratio không render "1/0"; formula 4–20 mA / 0–10 V đúng; helper dùng chung trong domain.

### Notes

- Fuse selection là reference only — warning bắt buộc về datasheet/tiêu chuẩn.
- Không gửi lệnh tới servo/PLC thật.

## [M04] — 2026-12-18

### Added

- Domain: `BackupCategory` (7 loại), `AlarmSeverity` (INFO/WARNING/CRITICAL); entities `Backup`, `BackupVersion`, `Alarm`, `TroubleshootingRecord`; `validate_backup`, `validate_alarm`.
- Database: bảng `backups`, `backup_versions`, `alarms`, `troubleshooting_records` + Alembic migration `0004_backup_troubleshooting`.
- Repositories: `BackupRepository`, `BackupVersionRepository` (next_version_number), `AlarmRepository` (search/filter), `TroubleshootingRecordRepository`.
- `BackupService`: create, import_version (copy vào storage + SHA-256 streaming), verify (PASS/FAIL/MISSING), compare (hash + size + text diff), restore checklist thủ công, soft delete cascade.
- `TroubleshootingService`: CRUD alarm, search/filter theo machine/device/severity, troubleshooting records, export CSV (sanitize formula injection).
- UI: Backup page (backups + version history + verify/compare/checklist) + Troubleshooting page (search/filter, alarm table, detail panel, history) + dialogs.
- Config: `backups_dir` trong AppPaths.
- Tests: 134 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- Nút Verify/Compare/Restore Checklist bật đúng khi chọn version (Critical).
- HTML escape alarm detail panel; cột Created trong version history; `update_alarm` kiểm tra FK; sanitize audit log; export counts 1 query; migration 0005 unique index chống race version number.
- Compare báo file missing; diff truncation marker; orphan file cleanup; export emit data_changed.

### Notes

- Baseline read-only: không tự động restore hoặc download xuống máy thật — restore chỉ là checklist thủ công.
- Text diff giới hạn 2000 dòng đọc / 500 dòng hiển thị.

## [M03] — 2026-12-18

### Added

- Domain: `NetworkInterfaceInfo`, `PingResult`, `PingSeriesResult`, `PortCheckResult`; `AdapterCapability` enum; `ProtocolAdapter` ABC + `AdapterRegistry` khai báo trung thực (Modbus TCP/RTU, OPC UA, MQTT, PROFINET, EtherNet/IP — tất cả NOT_AVAILABLE).
- Infrastructure network: ping qua subprocess (Windows/Linux, không shell=True, validate host chống injection, parser RTT đa ngôn ngữ), TCP port check qua socket, interface info qua psutil (fallback stdlib).
- `NetworkService`: interfaces, ping, ping_series (min/avg/max/loss), check_port, adapter listing; log ra `comm.log`.
- Logging: kênh `comm.log` (Communication Log) với rotation.
- UI: Network page 4 tab — Interfaces, Ping (QThread worker, UI không đơ), TCP Port Check, Protocol Adapters với màu capability.
- Tests: 99 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- PingWorker interruptible + shutdown khi đóng cửa sổ (không abort khi đóng lúc ping chạy).
- Thêm `psutil>=5.9` vào requirements.
- Sanitize log injection trong comm.log.
- RTT parser fallback đa ngôn ngữ, timeout validation, netmask alignment, "n/a" display, deleteLater worker, refresh() khi navigate, psutil exception fallback.

### Notes

- Baseline read-only: không scan ngoài phạm vi mạng được phép, không ghi tham số thiết bị.
- psutil cài thành công.

## [M02] — 2026-12-18

### Added

- Domain: `IoType` (DI/DO/AI/AO), `IoTestStatus` (NOT_TESTED/PASS/FAIL/WARNING/NOT_VERIFIED/NOT_APPLICABLE), entities `IoPoint`/`IoTestResult`, `validate_io_point`.
- Database: bảng `io_points`, `io_test_results` + Alembic migration `0002_io_commissioning`.
- Repositories: `IoPointRepository` (search/filter/get_by_tag/modules), `IoTestResultRepository`.
- `IoService`: import CSV/Excel (lỗi từng dòng không abort), record test, export CSV/Excel, summary theo status, audit log.
- UI: Commissioning page (station selector, import/export, filter theo type/module/status + search, bảng I/O với màu status, summary) + Record Test dialog (status, actual value, tested by, comment, evidence).
- `ProjectService.list_station_paths` cho station selector.
- Sample I/O list: `samples/io_list_sample.csv`.
- Tests: 72 tests (unit + integration + UI smoke) — tất cả PASS.

### Fixed (sau review độc lập)

- Cascade delete I/O points + test results khi xóa station/device.
- Sanitize formula injection trong export CSV/Excel.
- Export dùng 1 query (latest_for_points) thay vì N+1.
- Unique partial index (station_id, tag) + duplicate tag trong file là row error.
- Re-import chỉ ghi đè cột có trong file (giữ comment/test state).
- Header validation, Excel numeric normalization, summary GROUP BY, device ref scope theo station.

### Notes

- Baseline read-only: không kích hoạt output trên máy thật.
- openpyxl cài thành công; Excel import/export hoạt động.

## [M01] — 2026-12-17

### Added

- Project skeleton theo kiến trúc layered: `afet/domain`, `afet/application`, `afet/infrastructure`, `afet/ui`.
- Database: SQLAlchemy models + Alembic migration `0001_initial` cho projects, plants, production_lines, machines, stations, devices, device_documents, maintenance_records, audit_logs.
- Repositories với CRUD, soft delete, search.
- `ProjectService`: use cases cho toàn bộ hierarchy + audit log cho mọi thao tác ghi.
- Logging: rotating handlers (`app.log`, `error.log`, `audit.log`).
- UI shell: main window, top navigation 14 khu vực, Project Explorer, dashboard (stat cards + QPainter charts), Devices inventory (search/filter), Settings, placeholder pages cho M02–M07.
- Dialogs CRUD cho 6 entity.
- Tests: 41 tests (unit + integration + UI smoke) — tất cả PASS.
- UI tài liệu & lịch sử bảo trì cho thiết bị (Documents + Maintenance History).

### Fixed (sau review độc lập)

- Soft delete cascade toàn bộ hierarchy + documents/maintenance.
- Devices page không còn crash khi gặp exception ngoài dự kiến.
- `create_*` trả ValidationError khi parent không tồn tại/đã xóa.
- Escape LIKE wildcards trong tìm kiếm; `count()` dùng SQL COUNT; strip whitespace khi update; audit logger reconfig; log handler cleanup khi đóng cửa sổ.

### Changed

- `main.py` thay thế script mẫu PyCharm bằng entry point AFET.

### Notes

- PyQt6-Charts bị proxy chặn khi cài → dùng chart tự vẽ bằng QPainter.
- Hardware adapters: NOT_AVAILABLE (baseline read-only).

## [M00] — 2026-12-17

### Added

- Baseline docs: `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `TECHNICAL_DEBT.md`, `TEST_STRATEGY.md`.
- `README.md`, `.gitignore`.

### Notes

- Repository audit hoàn tất: project khởi tạo trống, chưa có commit, chưa có dependencies.
