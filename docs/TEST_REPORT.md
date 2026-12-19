# AFET — Test Report

## M10 stage 2 — OPC UA adapter (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Static checks (ruff) | — | PASS — All checks passed |
| Unit tests | 87 | PASS |
| Integration tests (bao gồm 9 OPC UA tests mới) | 188 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **298** | **PASS** |

### Lệnh đã chạy

```bash
ruff check afet tests scripts
# All checks passed!

python -m pytest tests/ -q
# 298 passed
```

### Phạm vi — OPC UA adapter (TD-006 stage 2)

- **OPC UA** (`afet/infrastructure/network/opc_ua.py`): read-only node value; event loop riêng trong background thread (asyncua là asyncio-based); diagnostics; validate endpoint + node_id.
- **Simulator tests:** asyncua server trong thread — 9 tests (đọc node value 42.5, lỗi kết nối, node không tồn tại, thiếu node_id, diagnostics, registry).

### Quality Gate

| Hạng mục | Trạng thái |
|---|---|
| Static checks | PASS |
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS |
| UI smoke tests | PASS |
| **Real hardware validation** | **NOT_VERIFIED** — chỉ test với simulator |
| Modbus RTU / PROFINET / EtherNet/IP | NOT_AVAILABLE — chưa triển khai |

### CI trên GitHub — runtime verified

| Run | Kết quả |
|---|---|
| CI runs #1–#4 | **success** (ruff + pytest + pip-audit trên windows-latest) |
| CI run #5 (OPC UA commit) | in_progress tại thời điểm ghi nhận |

TD-003 (CI/CD) chuyển từ "runtime NOT_VERIFIED" → **RESOLVED** với bằng chứng 4/4 runs success.

## M12 — Performance & Distribution (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Static checks (ruff) | — | PASS — All checks passed |
| Unit tests | 87 | PASS |
| Integration tests (bao gồm 3 performance benchmarks mới) | 179 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **289** | **PASS** |

### Lệnh đã chạy

```bash
ruff check afet tests scripts
# All checks passed!

python -m pytest tests/ -q
# 289 passed
```

### Phạm vi M12 — Performance & Distribution

- **TD-009 (query optimization):** `hierarchy_snapshot()` load toàn bộ cây trong 6 queries cố định; benchmark xác nhận đúng 6 queries bất kể kích thước cây (test với 64 devices), load <1s với cây 486 nodes.
- **TD-010 (distribution):**
  - `scripts/installer.iss` — Inno Setup installer script (giữ dữ liệu `%LOCALAPPDATA%\AFET` khi uninstall).
  - Code signing preparation — signtool commands trong release checklist.
  - Update architecture — manual update qua GitHub Releases, không auto-update âm thầm; rollback an toàn (migrations chỉ thêm).

### Quality Gate M12

| Hạng mục | Trạng thái |
|---|---|
| Static checks | PASS |
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS |
| UI smoke tests | PASS |
| Performance benchmarks | PASS — 6 queries cố định, <1s |
| Database migration tests | NOT_APPLICABLE — không đổi schema |
| Packaging validation | PASS (PyInstaller từ M07/M09) |
| Installer build | NOT_VERIFIED — chưa cài Inno Setup |
| Code signing | NOT_APPLICABLE — chưa có chứng chỉ |
| Documentation update | PASS |

## M11 — Production & Knowledge (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Static checks (ruff) | — | PASS — All checks passed |
| Unit tests | 87 | PASS |
| Integration tests (bao gồm 2 alarm Pareto tests mới) | 176 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **286** | **PASS** |

### Lệnh đã chạy

```bash
ruff check afet tests scripts
# All checks passed!

python -m pytest tests/ -q
# 286 passed
```

### Phạm vi M11 — Production & Knowledge

TD-007 đã được triển khai ở commit `e7a15ef` (Production Analyzer + Knowledge Base). M11 xác minh lại 7 workflow theo yêu cầu và bổ sung phần còn thiếu:

| Workflow | Trạng thái | Bằng chứng |
|---|---|---|
| Production data import | PASS | 8 records + 12 downtime events, 0 errors (verify script) |
| Cycle Time Analysis | PASS | 8 điểm s/unit theo ngày |
| OEE calculations | PASS | A=0.918, P=0.957, Q=0.972, OEE=0.854 (hand-checked) |
| Downtime analysis | PASS | Pareto sorted descending |
| Alarm Pareto | PASS (mới) | `alarm_pareto()` + 2 tests |
| Knowledge Base search | PASS | Tìm theo text/tag/category |
| Troubleshooting records | PASS | 3 records cho ALM-101 |

### Quality Gate M11

| Hạng mục | Trạng thái |
|---|---|
| Static checks | PASS |
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS |
| UI smoke tests | PASS |
| Database migration tests | NOT_APPLICABLE — không đổi schema |
| Packaging validation | NOT_APPLICABLE — không đổi packaging |
| Documentation update | PASS |
| Demo data as verified production data | NOT_APPLICABLE — sample CSVs là minh họa, không phải dữ liệu production đã xác minh |

## M10 — Industrial Protocol Integration (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Static checks (ruff) | — | PASS — All checks passed |
| Unit tests | 87 | PASS |
| Integration tests (bao gồm 17 adapter tests mới) | 174 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **284** | **PASS** |

### Lệnh đã chạy

```bash
ruff check afet tests scripts
# All checks passed!

python -m pytest tests/ -q
# 284 passed
```

### Phạm vi M10 — Industrial Protocol Integration

- **Adapter contract** (`afet/domain/adapters.py`): metadata, connection lifecycle (`ConnectionState`), read-only operations (`ReadResult`), diagnostic events (`DiagnosticEvent`), error handling (`AdapterError`), connection status, test interface.
- **Modbus TCP** (`afet/infrastructure/network/modbus_tcp.py`): read-only holding/input registers; validate range 1..125; diagnostics; tương thích pymodbus cũ/mới.
- **MQTT** (`afet/infrastructure/network/mqtt.py`): read-only subscriber; subscribe + latest payload; diagnostics.
- **Simulator tests:**
  - Modbus: pymodbus server trong thread — 9 tests (đọc registers, lỗi kết nối, range validation, diagnostics, registry).
  - MQTT: amqtt broker trong thread — 8 tests (subscribe + message, lỗi kết nối, diagnostics, registry).

### Quality Gate M10

| Hạng mục | Trạng thái |
|---|---|
| Static checks | PASS |
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS |
| UI smoke tests | PASS |
| Database migration tests | NOT_APPLICABLE — không đổi schema |
| Packaging validation | NOT_VERIFIED — pymodbus/paho-mqtt chưa verify trong bản build PyInstaller |
| Documentation update | PASS |
| **Real hardware validation** | **NOT_VERIFIED** — chỉ test với simulator; chưa có thiết bị thật |
| OPC UA adapter | NOT_AVAILABLE — stage tiếp theo |
| Modbus RTU / PROFINET / EtherNet/IP | NOT_AVAILABLE — chưa triển khai |

## M09 — CI/CD & Release Engineering (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Static checks (ruff) | — | PASS — All checks passed |
| Unit tests | 87 | PASS |
| Integration tests | 157 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **267** | **PASS** |

### Lệnh đã chạy

```bash
ruff check afet tests scripts
# All checks passed!

python -m pytest tests/ -q
# 267 passed
```

### Phạm vi M09 — CI/CD & Release Engineering

- **CI workflow** (`.github/workflows/ci.yml`): chạy trên `windows-latest` — ruff, pytest offscreen, pip-audit. Trigger: push/PR vào `master`.
- **Release workflow** (`.github/workflows/release.yml`): trigger khi push tag `v*` — test → icon → PyInstaller one-folder → verify `AFET.exe` + migrations (≥7 files) → zip → GitHub Release với release notes tự động.
- **Ruff config** (`ruff.toml`): py312, line-length 120; ignore false positive tiếng Việt (RUF001-003) và pattern cố ý (UP042 str+Enum).
- **Lint fixes:** 116 auto-fix + 9 thủ công (unused imports/variables, import order, `datetime.timezone.utc` → `UTC`, quoted annotations, loop variable shadowing).

### Quality Gate M09

| Hạng mục | Trạng thái |
|---|---|
| Static checks | PASS |
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS |
| UI smoke tests | PASS |
| CI workflow validation | NOT_VERIFIED — cần push lên GitHub để chạy thật |
| Release workflow validation | NOT_VERIFIED — cần tag mới để chạy thật |
| Packaging validation | PASS (local) — PyInstaller build đã verify ở M07; workflow verify tự động |
| Documentation update | PASS |

## M08 — Security & Quality (2026-12-19)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests | 87 | PASS |
| Integration tests (bao gồm 6 timestamp tests mới) | 157 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **267** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 267 passed

pip-audit -r requirements.txt
# No known vulnerabilities found
```

### Phạm vi M08 — Security & Quality

- **TD-008 (timestamp consistency):** `UTCDateTime` TypeDecorator — naive UTC trong DB, tz-aware UTC trong ứng dụng. 6 tests: reload tz-aware, naive→UTC, aware(+7)→UTC, soft-delete, update refresh, nullable round-trip.
- **Tương thích ngược:** DB thực tế tại `%LOCALAPPDATA%\AFET\afet.db` (naive timestamps) đọc ra tz-aware UTC đúng — không cần migration.
- **TD-011 (security review):** `docs/SECURITY_REVIEW.md` — audit thủ công + pip-audit PASS. ANBM chính thức: NOT_VERIFIED (cần Sandbox).
- **Dependency audit:** pip-audit không phát hiện lỗ hổng.

### Quality Gate M08

| Hạng mục | Trạng thái |
|---|---|
| Unit tests | PASS |
| Integration tests | PASS |
| Regression tests | PASS (toàn bộ suite) |
| UI smoke tests | PASS |
| Database migration tests | NOT_APPLICABLE — không đổi schema |
| Packaging validation | NOT_APPLICABLE — không đổi packaging ở M08 |
| Documentation update | PASS |
| ANBM security review chính thức | NOT_VERIFIED |

## M08 — Production Analyzer & Knowledge Base (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests | 87 | PASS |
| Integration tests (production, knowledge, checklist, report, backup, troubleshooting, repositories, project/I/O/network) | 151 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 23 | PASS |
| **Tổng** | **261** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 261 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0.
- Migration `0007_production_knowledge` áp dụng thành công.
- Điều hướng đủ 14 khu vực — không còn placeholder.

### Phạm vi M08

- Production Analyzer: import CSV/Excel, OEE/UPH/MTBF/MTTR, Pareto, cycle time, trend; 3 chart.
- Knowledge Base: CRUD + attach + search theo text/tag/category + liên kết machine/device.
- OEE được kiểm chứng với giá trị tính tay (A×P×Q) trong integration test.

### Sau review độc lập — các fix đã áp dụng

- **Important:** Excel date cells chuyển thành ISO date (trước đó thành datetime string, phá date-range filter); thêm Excel roundtrip test với date cell thật.
- **Minor:** `_to_int` xử lý comma decimals; detail panel refresh sau edit; xóa dead code (`PLACEHOLDERS`, `placeholder.py`); `html` import lên đầu module; docs counts chính xác.

## M07 — Integration & Release (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests | 87 | PASS |
| Integration tests | 126 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 21 | PASS |
| **Tổng** | **234** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 234 passed

python scripts/make_icon.py
# Created assets/afet.ico, assets/afet.png

pyinstaller --noconfirm --clean afet.spec
# Build complete! dist/AFET/AFET.exe (12.4 MB exe, 125 MB folder)
```

### Kiểm tra bản build

- `dist/AFET/AFET.exe` khởi chạy với `AFET_DATA_DIR` tạm: process chạy ổn định (EXE_RUNNING_OK).
- Migrations 0001→0006 áp dụng đầy đủ trên DB mới trong bản build.
- Main window hiển thị, log ghi đúng.
- Version resource: FileVersion 1.0.0, ProductVersion 1.0.0, FileDescription "Automation Field Engineer Toolkit".

### Sau review độc lập — các fix đã áp dụng

- **Important:** `requirements.txt` bổ sung `pillow` + `pyinstaller` (build tái lập từ môi trường sạch); `build.ps1` kiểm tra exit code bước icon + xác minh output.
- **Minor:** version resource cho exe (`scripts/version_info.txt`); USER_GUIDE sửa 4 mô tả không khớp code; `import math` chuyển lên đầu module.
- Build lại thành công sau fix; exe mới chạy ổn định, version info hiển thị đúng.

### Phạm vi M07

- Version 1.0.0; icon sinh tự động; PyInstaller spec one-folder + build script.
- User guide (14 khu vực UI), release checklist, README cập nhật.
- Code signing / installer MSI: NOT_APPLICABLE (bước tương lai).

## M06 — FAT/SAT & Report (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (electrical, motion, validation, config, logging, network) | 87 | PASS |
| Integration tests (checklist, report, backup, troubleshooting, repositories, project/I/O/network) | 126 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 21 | PASS |
| **Tổng** | **234** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 234 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0.
- Migration `0006_checklists` áp dụng thành công trên DB mới.
- Checklist + Reports pages hiển thị và điều hướng được.

### Phạm vi M06

- Checklist: 6 templates chuẩn, evidence rule (PASS cần evidence nếu item yêu cầu), WAIVED cần comment, sign-off chỉ khi mọi item đã có kết quả.
- Report Generator: 8 loại báo cáo từ dữ liệu thật; HTML/CSV/Excel/PDF; failed/warning items liệt kê riêng; audit log.
- UI: Checklist page + Reports page (preview + export).

### Ghi chú

- reportlab cài thành công; PDF test kiểm tra magic bytes %PDF.
- Production Analyzer giữ placeholder (chưa có nguồn dữ liệu sản xuất).

## M05 — Electrical & Motion Utilities (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (electrical calcs, motion calcs, validation, config, logging, network) | 87 | PASS |
| Integration tests (backup, troubleshooting, repositories, project/I/O/network) | 88 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 17 | PASS |
| **Tổng** | **192** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 192 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0 (trước và sau khi sửa review).
- Electrical + Motion pages hiển thị và điều hướng được.
- Ohm's Law tính qua UI: V=24, R=100 → 0.24 A.
- Motion profile tính qua UI: 100 mm / 100 mm/s / 500 mm/s² → total 1.2 s.

### Phạm vi M05

- 11 phép tính điện + 9 phép tính motion, mỗi phép tính có input/unit/formula/result/note/validation/warning.
- Warning khi vượt giới hạn: voltage drop > 5%, 4–20 mA ngoài range, margin < 20%, profile triangular.
- Fuse selection reference-only với warning bắt buộc.
- Motion profile visualization (trapezoidal/triangular) vẽ bằng QPainter.
- NPN/PNP & sensor wiring reference tab.

### Sau review độc lập — các fix đã áp dụng

- **Important:** fuse reference cho load > 420 A không còn tự mâu thuẫn (warning riêng, không claim 1.5×); MotionProfileChart guard `peak_velocity <= 0` chống crash paint path.
- **Minor:** validate phases (1/3); electronic gear ratio không render "1/0"; formula 4–20 mA / 0–10 V hiển thị đúng công thức engineering; `negative_input_errors` dùng chung trong domain; merge QtCore imports; regression tests (fuse lớn, chart grab trapezoidal/triangular/degenerate, combo inputs, Al/3-phase).

### Ghi chú

- Unit test dùng giá trị tính tay cho từng công thức; reviewer xác nhận toàn bộ 20 công thức đúng.
- Không gửi lệnh tới servo/PLC thật (NOT_APPLICABLE).

## M04 — Backup & Troubleshooting (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (validation, config, logging, network) | 34 | PASS |
| Integration tests (backup service, troubleshooting service, repositories, project/I/O/network) | 88 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 12 | PASS |
| **Tổng** | **134** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 134 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0.
- Migration `0004_backup_troubleshooting` + `0005_backup_version_unique` áp dụng thành công trên DB mới.
- Backup + Troubleshooting pages hiển thị và điều hướng được.
- `backups/` storage directory được tạo.

### Phạm vi M04

- Backup: create, import version (copy + SHA-256 streaming), version history (kèm timestamp), verify (PASS/FAIL/MISSING), compare (hash/size/text diff), restore checklist thủ công.
- Alarm KB: CRUD đầy đủ trường theo spec, search text, filter machine/device/severity, troubleshooting records, export CSV.
- Audit log cho mọi thao tác ghi; soft delete cascade.

### Sau review độc lập — các fix đã áp dụng

- **Critical:** nút Verify/Compare/Restore Checklist bật đúng khi chọn version (`itemSelectionChanged` connection) + regression test.
- **Important:** HTML escape cho alarm detail panel; thêm cột Created vào version history; `update_alarm` kiểm tra FK như create; sanitize audit log chống CR/LF injection; export record counts dùng 1 query GROUP BY; migration 0005 unique index `(backup_id, version_number)` chống race.
- **Minor:** compare báo "file missing" rõ ràng; diff truncation có marker; orphan file cleanup khi import fail; `_create_backup` gọi `get_entity()` 1 lần; export emit `data_changed`; bỏ unused imports; tooltip full SHA-256.

### Ghi chú

- Baseline read-only: không tự động restore hoặc download xuống máy thật.
- Text diff giới hạn 2000 dòng đọc / 500 dòng hiển thị.

## M03 — Network Diagnostic (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (network domain, ping parser, host validation, registry, logging) | 34 | PASS |
| Integration tests (network service, repositories, project/I/O service) | 57 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 8 | PASS |
| **Tổng** | **99** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 99 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0.
- `comm.log` được tạo và ghi log chẩn đoán.
- Network page hiển thị interfaces thật và adapter table.
- Đóng cửa sổ khi ping series đang chạy: exit code 0 (không crash).

### Phạm vi M03

- Interfaces: tên, up/down, IPv4, netmask, MAC, speed (psutil).
- Ping: đơn + series (sent/received/loss/min/avg/max), QThread worker interruptible.
- TCP port check: open/closed + response time.
- Protocol adapter registry: khai báo NOT_AVAILABLE trung thực.
- Host validation chống command injection; không shell=True.
- Communication log `comm.log` với sanitize chống log injection.

### Sau review độc lập — các fix đã áp dụng

- **Critical:** PingWorker interruptible (`should_stop` giữa các lần ping) + `shutdown()` khi đóng cửa sổ — không còn abort khi đóng lúc ping đang chạy (đã kiểm chứng exit code 0).
- **Important:** thêm `psutil>=5.9` vào requirements; sanitize log injection (`\r`/`\n` escape) trong comm.log.
- **Minor:** `errors="replace"` + regex RTT fallback đa ngôn ngữ; validate timeout dương; netmask alignment; hiển thị "n/a" khi thiếu RTT; `deleteLater` cho worker; `refresh()` khi navigate; psutil exception fallback; ping stderr trong error; registry từ chối duplicate; clamp timeout; regression tests (aggregation deterministic, interruption, log injection, IPv6, duplicate registration).

### Ghi chú

- Test ping chỉ assert không exception (phụ thuộc môi trường mạng), không assert success.
- Port check test dùng socket thật trên localhost.

## M02 — I/O Commissioning Manager (2026-12-18)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (validation I/O, config, logging) | 20 | PASS |
| Integration tests (repositories, project service, I/O service) | 45 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 7 | PASS |
| **Tổng** | **72** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -q
# 72 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0 (trước và sau khi sửa review).
- Migration `0002_io_commissioning` + `0003_io_tag_unique` áp dụng thành công trên DB mới.
- Commissioning page hiển thị và điều hướng được.

### Phạm vi M02

- Import CSV/Excel (lỗi từng dòng được báo cáo, không abort).
- Re-import cập nhật point theo tag; chỉ ghi đè cột có trong file; giữ test status/actual state/comment.
- Record test: status chuẩn, actual value, tested by, comment, evidence.
- Filter: station, type, module, status, text search.
- Export CSV/Excel kèm kết quả test gần nhất (1 query, sanitize formula injection).
- Audit log: IMPORT/TEST/EXPORT/DELETE.

### Sau review độc lập — các fix đã áp dụng

- **Important:** cascade delete I/O points + test results khi xóa station/device (regression test); sanitize CSV/Excel formula injection (`=`, `+`, `@`, `-` không phải số); export dùng 1 query `latest_for_points` thay vì N+1; unique partial index `(station_id, tag)` cho active rows (migration 0003) + duplicate tag trong file là row error; re-import chỉ ghi đè cột có trong file (giữ comment/test state).
- **Minor:** header validation (thiếu cột Tag → lỗi rõ ràng); skip blank rows; wrap UnicodeDecodeError; Excel numeric cells chuẩn hóa (3 thay vì 3.0); workbook close trong finally; summary dùng GROUP BY; modules dùng DISTINCT; device ref scope theo station + unknown ref là row error; record_test giữ actual_state khi actual_value rỗng; UI thêm cột Device/Unit; nút export đổi tên "Export All…".

### Ghi chú

- Baseline read-only: không kích hoạt output trên máy thật (NOT_APPLICABLE).
- openpyxl cài thành công; Excel import/export có test roundtrip.
- Migration 0003 tạo unique index; nếu DB dev cũ có tag trùng trong cùng station, migration sẽ fail — xóa DB dev hoặc dọn dữ liệu trùng trước khi nâng cấp.

## M01 — Foundation & Project/Machine Manager (2026-12-17)

### Kết quả

| Loại test | Số lượng | Kết quả |
|---|---|---|
| Unit tests (validation, config, logging) | 17 | PASS |
| Integration tests (repositories, service) | 19 | PASS |
| UI smoke tests (pytest-qt, offscreen) | 5 | PASS |
| **Tổng** | **41** | **PASS** |

### Lệnh đã chạy

```bash
python -m pytest tests/ -v
# 41 passed
```

### Kiểm tra khởi chạy ứng dụng

- Chạy offscreen với `AFET_DATA_DIR` tạm: exit code 0 (chạy 2 lần, trước và sau khi sửa review).
- Alembic migration `0001_initial` áp dụng thành công.
- Database `afet.db` và log files (`app.log`, `error.log`, `audit.log`) được tạo.

### Sau review độc lập — các fix đã áp dụng

- **Critical:** soft delete cascade (Project → Plant → Line → Machine → Station → Device + documents/maintenance) + regression tests.
- **Important:** Devices page bắt mọi exception (không crash app); UI tài liệu & lịch sử bảo trì cho thiết bị (tab Documents + Maintenance History, copy file vào documents dir); `create_*` kiểm tra parent tồn tại (ValidationError thay vì IntegrityError).
- **Minor:** strip whitespace khi update; escape LIKE wildcards; `count()` dùng SQL COUNT; `soft_delete` cập nhật `updated_at`; audit logger reconfig theo thư mục; log handler được gỡ trong `closeEvent`; dialog giữ giá trị type/protocol ngoài enum; bỏ QAction thừa; README cập nhật M01.

### Ghi chú

- PyQt6-Charts không cài được do proxy mạng chặn (403 MediaTypeBlocked) → đã chuyển sang chart tự vẽ bằng QPainter (không phụ thuộc thư viện ngoài).
- Hardware adapters: NOT_AVAILABLE — chưa có adapter thiết bị thật nào được triển khai (đúng baseline read-only).
