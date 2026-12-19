# AFET — Project Status & Baseline Report

- **Ngày audit:** 2026-12-17
- **Milestone:** M00 — Repository Audit & Foundation
- **Người thực hiện:** AI Coding Agent (VitaCode)

## 1. Tổng quan repository

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Repository | `C:\Users\sangnm5\PycharmProjects\MasterTool` | Git repo, branch `master`, **chưa có commit nào** |
| Source code | Chỉ có `main.py` mẫu của PyCharm | Không có logic ứng dụng |
| README | Không có | Đã tạo trong M00 |
| Tài liệu | Không có | Đã tạo baseline trong M00 |
| Database | Không có | |
| Tests | Không có | |
| CI/CD | Không có | |
| `.gitignore` | Không có | `.idea/` đang được stage vào git index |
| Dependencies | Chưa cài đặt | `.venv` chỉ có pip 23.2.1 |

## 2. Môi trường

| Hạng mục | Giá trị |
|---|---|
| OS | Windows (win32) |
| Python | 3.12.3 (`.venv`) |
| pip | 23.2.1 |
| Kết nối PyPI | OK (đã kiểm tra `pip index versions PyQt6`) |
| PyQt6 | Chưa cài đặt (PyPI mới nhất: 6.12.1) |

## 3. Baseline test

| Loại test | Kết quả | Ghi chú |
|---|---|---|
| Unit test | NOT_APPLICABLE | Không có test nào |
| Integration test | NOT_APPLICABLE | Không có test nào |
| Chạy ứng dụng | PASS (một phần) | `main.py` chỉ in `Hi, PyCharm`; không có chức năng |

## 4. Gap analysis

| Module | Current Status | Missing Features | Priority | Risk |
|---|---|---|---|---|
| M01 Project & Machine Manager | NOT_IMPLEMENTED | Toàn bộ | P0 | Thấp — nền tảng |
| M02 I/O Commissioning | NOT_IMPLEMENTED | Toàn bộ | P1 | Trung bình |
| M03 Network Diagnostic | NOT_IMPLEMENTED | Toàn bộ | P1 | Cao — phụ thuộc phần cứng/mạng thật |
| M04 Device Inventory & Config | NOT_IMPLEMENTED | Toàn bộ | P1 | Trung bình |
| M05 Backup & Version | NOT_IMPLEMENTED | Toàn bộ | P2 | Trung bình |
| M06 Alarm & Troubleshooting | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp |
| M07 Electrical Utilities | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp — thuần tính toán |
| M08 Motion Utilities | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp — thuần tính toán |
| M09 Production Analyzer | NOT_IMPLEMENTED | Toàn bộ | P3 | Trung bình |
| M10 FAT/SAT Checklist | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp |
| M11 Report Generator | NOT_IMPLEMENTED | Toàn bộ | P3 | Trung bình |
| M12 Document & Knowledge | NOT_IMPLEMENTED | Toàn bộ | P3 | Thấp |

## 5. Kết luận

Repository là project khởi tạo trống. Toàn bộ AFET được xây dựng từ đầu theo `docs/ARCHITECTURE.md` và `docs/ROADMAP.md`. Milestone đầu tiên: **M01 — Foundation & Project/Machine Manager**.

---

# Cập nhật M01 — Foundation & Project/Machine Manager (2026-12-17)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Project skeleton | PASS | `afet/` theo kiến trúc layered |
| Database + migration | PASS | Alembic `0001_initial`, 9 bảng |
| Repositories | PASS | CRUD, soft delete, search |
| Application services | PASS | `ProjectService` + audit log |
| Logging | PASS | `app.log`, `error.log`, `audit.log`, rotation |
| UI shell | PASS | 14 khu vực nav, explorer, dashboard, log viewer |
| M01 CRUD UI | PASS | 6 entity, dialogs, xác nhận xóa |
| Dashboard | PASS | Số liệu thật từ DB, empty state |
| Tests | PASS | 34/34 (unit + integration + UI smoke) |
| Hardware adapters | NOT_AVAILABLE | Baseline read-only |

## Gap analysis cập nhật

| Module | Current Status | Missing Features | Priority | Risk |
|---|---|---|---|---|
| M01 Project & Machine Manager | COMPLETE (chờ review) | — | — | — |
| M02 I/O Commissioning | COMPLETE (chờ review) | — | — | — |
| M03 Network Diagnostic | NOT_IMPLEMENTED | Toàn bộ | P1 | Cao — phụ thuộc phần cứng/mạng thật |
| M04 Backup & Troubleshooting | NOT_IMPLEMENTED | Toàn bộ | P2 | Trung bình |
| M05 Electrical & Motion | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp — thuần tính toán |
| M06 FAT/SAT & Report | NOT_IMPLEMENTED | Toàn bộ | P2 | Thấp |
| M07 Integration & Release | NOT_IMPLEMENTED | Toàn bộ | P3 | Trung bình |

---

# Cập nhật M03 — Network Diagnostic (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain network | PASS | PingResult, PingSeriesResult, PortCheckResult, NetworkInterfaceInfo |
| Adapter foundation | PASS | ProtocolAdapter ABC + AdapterRegistry, capability khai báo trung thực |
| Interfaces | PASS | psutil (fallback stdlib), up/down, IPv4, netmask, MAC, speed |
| Ping | PASS | Đơn + series, QThread worker, parser RTT đa ngôn ngữ |
| TCP port check | PASS | Socket thật, open/closed + response time |
| Host validation | PASS | Chống command injection, không shell=True |
| Communication log | PASS | `comm.log` với rotation |
| UI Network | PASS | 4 tab: Interfaces, Ping, Port Check, Protocol Adapters |
| Tests | PASS | 99/99 (unit + integration + UI smoke) |
| Protocol adapters thực thi | NOT_AVAILABLE | Modbus/OPC UA/MQTT khai báo NOT_AVAILABLE — đúng baseline |

---

# Cập nhật M08 — Production Analyzer & Knowledge Base (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain | PASS | KnowledgeCategory, ProductionRecord, DowntimeEvent, KnowledgeDocument + validation |
| Database + migration | PASS | Alembic `0007_production_knowledge`, 3 bảng mới |
| ProductionService | PASS | Import CSV/Excel, OEE, UPH, MTBF/MTTR, Pareto, cycle time, trend |
| KnowledgeService | PASS | CRUD, attach file, search text/tag/category, liên kết machine/device |
| UI Production | PASS | Machine selector, import, 8 stat cards, 3 chart QPainter |
| UI Knowledge Base | PASS | Search/filter, bảng, detail panel HTML-escaped, dialogs |
| Placeholder còn lại | — | **Không còn** — cả 14 khu vực đều có chức năng thật |
| Tests | PASS | 261/261 (unit + integration + UI smoke) |

---

# Cập nhật M10 stage 2 — OPC UA adapter (post-v1.0.0, 2026-12-19)

## Trạng thái: IMPLEMENTED — Quality Gate PASS (real hardware NOT_VERIFIED)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| OPC UA adapter | PASS (simulator) | Read-only node value; 9 tests với asyncua server |
| Modbus TCP adapter | PASS (simulator) | Từ M10 stage 1 |
| MQTT adapter | PASS (simulator) | Từ M10 stage 1 |
| Modbus RTU / PROFINET / EtherNet/IP | NOT_AVAILABLE | Chưa triển khai |
| Real hardware validation | NOT_VERIFIED | Chưa có thiết bị thật |
| Tests | PASS | 298/298 |
| Static checks | PASS | ruff All checks passed |
| CI runtime trên GitHub | PASS | 6/6 CI runs success (ruff + pytest + pip-audit, windows-latest) |

---

# Cập nhật M12 — Performance & Distribution (post-v1.0.0, 2026-12-19)

## Trạng thái: IMPLEMENTED — Quality Gate PASS (installer build NOT_VERIFIED)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| TD-009 Query optimization | PASS | `hierarchy_snapshot()` — 6 queries cố định; benchmark xác nhận |
| TD-010 Installer script | PASS | `scripts/installer.iss` — build verified: `dist/installer/AFET-1.1.0-setup.exe` (47 MB) |
| TD-010 Code signing prep | PASS (docs) | signtool commands trong release checklist; chưa có chứng chỉ |
| TD-010 Update architecture | PASS (docs) | Manual update, không auto-update âm thầm |
| Tests | PASS | 289/289 |
| Static checks | PASS | ruff All checks passed |

---

# Cập nhật M11 — Production & Knowledge (post-v1.0.0, 2026-12-19)

## Trạng thái: VERIFIED + bổ sung Alarm Pareto — Quality Gate PASS

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| TD-007 Production & Knowledge | PASS | Đã triển khai ở `e7a15ef`; M11 verify lại 7 workflow |
| Production import | PASS | 8 records + 12 downtime events, 0 errors |
| Cycle Time / OEE / Downtime | PASS | OEE=0.854 với sample data (hand-checked) |
| Alarm Pareto | PASS (mới) | `alarm_pareto()` + 2 tests |
| Knowledge Base search | PASS | text/tag/category |
| Troubleshooting records | PASS | Lịch sử theo alarm |
| Tests | PASS | 286/286 |
| Static checks | PASS | ruff All checks passed |

---

# Cập nhật M10 — Industrial Protocol Integration (post-v1.0.0, 2026-12-19)

## Trạng thái: IMPLEMENTED (Modbus TCP + MQTT) — Quality Gate PASS (real hardware NOT_VERIFIED)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Adapter contract | PASS | Lifecycle, capability, read-only ops, diagnostics, error handling |
| Modbus TCP adapter | PASS (simulator) | Read-only holding/input registers; 9 tests với pymodbus server |
| MQTT adapter | PASS (simulator) | Read-only subscriber; 8 tests với amqtt broker |
| OPC UA | NOT_AVAILABLE | Stage tiếp theo |
| Modbus RTU / PROFINET / EtherNet/IP | NOT_AVAILABLE | Chưa triển khai |
| Real hardware validation | NOT_VERIFIED | Chưa có thiết bị thật |
| Tests | PASS | 284/284 |
| Static checks | PASS | ruff All checks passed |

---

# Cập nhật M09 — CI/CD & Release Engineering (post-v1.0.0, 2026-12-19)

## Trạng thái: IMPLEMENTED — Quality Gate PASS (workflow runtime NOT_VERIFIED)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| TD-003 CI/CD | PASS | `.github/workflows/ci.yml` — ruff + pytest + pip-audit trên windows-latest |
| Release workflow | PASS | `.github/workflows/release.yml` — tag `v*` → build → verify → GitHub Release |
| Static checks (ruff) | PASS | `ruff.toml` + toàn bộ codebase pass |
| Lint fixes | PASS | 116 auto-fix + 9 thủ công |
| Tests | PASS | 267/267 |
| CI runtime trên GitHub | NOT_VERIFIED | Cần push để chạy thật |
| Release runtime | NOT_VERIFIED | Cần tag mới để chạy thật |

---

# Cập nhật M08 — Security & Quality (post-v1.0.0, 2026-12-19)

## Trạng thái: IMPLEMENTED — Quality Gate PASS (ANBM review NOT_VERIFIED)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| TD-008 Timestamp consistency | PASS | `UTCDateTime` TypeDecorator — naive UTC trong DB, tz-aware UTC trong app; 6 tests |
| Tương thích ngược DB cũ | PASS | Đọc DB thực tế ra tz-aware UTC đúng; không cần migration |
| TD-011 Security review | PASS (thủ công) | `docs/SECURITY_REVIEW.md`; ANBM chính thức NOT_VERIFIED |
| Dependency audit | PASS | `pip-audit`: không có lỗ hổng đã biết |
| TD audit (001→011) | PASS | `docs/TECHNICAL_DEBT.md` xác minh lại với source |
| Roadmap post-v1.0.0 | PASS | `docs/ROADMAP.md` M08–M12 |
| Tests | PASS | 267/267 (87 unit, 157 integration, 23 UI smoke) |

---

# Cập nhật M07 — Integration & Release (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Version | PASS | 1.0.0 baseline |
| Icon | PASS | `scripts/make_icon.py` → `assets/afet.ico` |
| PyInstaller spec | PASS | `afet.spec` one-folder + migrations data |
| Build script | PASS | `scripts/build.ps1` (icon → test → build) |
| User guide | PASS | `docs/USER_GUIDE.md` — 14 khu vực UI |
| Release checklist | PASS | `docs/RELEASE_CHECKLIST.md` |
| README | PASS | install/run/build/test |
| Build dist/AFET/AFET.exe | PASS | 12.4 MB exe, 125 MB folder; chạy ổn định, migrations OK |
| Code signing / installer | NOT_APPLICABLE | Bước tương lai trong release checklist |

---

# Cập nhật M06 — FAT/SAT & Report (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain checklist | PASS | ChecklistType, ChecklistStatus, ChecklistItemStatus, 2 entities, validation |
| Database + migration | PASS | Alembic `0006_checklists`, 2 bảng mới |
| Templates | PASS | 6 loại: FAT/SAT/Commissioning/Electrical/Network/Safety |
| Evidence rule | PASS | PASS cần evidence nếu item yêu cầu; WAIVED cần comment |
| Sign-off | PASS | Chỉ khi mọi item đã có kết quả; ghi tên + timestamp |
| Report Generator | PASS | 8 loại báo cáo từ dữ liệu thật |
| Export formats | PASS | HTML/CSV/Excel/PDF (reportlab) |
| UI Checklist + Reports | PASS | 2 page đầy đủ + dialogs |
| Tests | PASS | 234/234 (unit + integration + UI smoke) |
| Production Analyzer | NOT_IMPLEMENTED | Chưa có nguồn dữ liệu sản xuất — giữ placeholder |

---

# Cập nhật M05 — Electrical & Motion Utilities (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain calculations | PASS | CalcResult, CalcInput, CalcDef |
| Electrical calcs | PASS | 11 phép tính, formula/note/validation/warning |
| Motion calcs | PASS | 9 phép tính + MotionProfile |
| Motion profile visualization | PASS | Trapezoidal/triangular, QPainter |
| UI Electrical | PASS | CalculatorPanel + NPN/PNP & wiring reference tab |
| UI Motion | PASS | CalculatorPanel + profile chart |
| Fuse reference | PASS | Reference-only, warning bắt buộc |
| Tests | PASS | 192/192 (unit + integration + UI smoke) |
| Servo/PLC commands | NOT_APPLICABLE | Không gửi lệnh tới phần cứng thật |

---

# Cập nhật M04 — Backup & Troubleshooting (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain backup/alarm | PASS | BackupCategory, AlarmSeverity, 4 entities, validation |
| Database + migration | PASS | Alembic `0004_backup_troubleshooting`, 4 bảng mới |
| Backup import | PASS | Copy vào storage, SHA-256 streaming, version number tăng dần |
| Verify | PASS | Re-hash, PASS/FAIL/MISSING rõ ràng |
| Compare | PASS | Hash + size + text diff (giới hạn 2000 dòng) |
| Restore checklist | PASS | Thủ công — không tự động restore |
| Alarm KB | PASS | CRUD đầy đủ trường, search, filter machine/device/severity |
| Troubleshooting records | PASS | Lịch sử theo alarm |
| Export CSV | PASS | Sanitize formula injection |
| UI Backup + Troubleshooting | PASS | 2 page đầy đủ + dialogs |
| Tests | PASS | 134/134 (unit + integration + UI smoke) |
| Auto-restore / device download | NOT_APPLICABLE | Baseline read-only |

---

# Cập nhật M02 — I/O Commissioning Manager (2026-12-18)

## Trạng thái: IMPLEMENTED — chờ review

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Domain I/O | PASS | IoType, IoTestStatus, IoPoint, IoTestResult, validation |
| Database + migration | PASS | Alembic `0002_io_commissioning`, 2 bảng mới |
| Import CSV/Excel | PASS | Lỗi từng dòng không abort; re-import cập nhật, giữ test status |
| Test records | PASS | Status chuẩn, actual value, tested by, comment, evidence |
| Filters | PASS | Station, type, module, status, text search |
| Export CSV/Excel | PASS | Kèm kết quả test gần nhất |
| UI Commissioning | PASS | Station selector, import/export, bảng + màu status, summary |
| Audit log | PASS | IMPORT/TEST/EXPORT/DELETE |
| Tests | PASS | 72/72 (unit + integration + UI smoke) |
| Hardware control | NOT_APPLICABLE | Baseline read-only — không kích hoạt output |
