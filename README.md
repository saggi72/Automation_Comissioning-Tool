# AFET — Automation Field Engineer Toolkit

**Bộ công cụ desktop cho kỹ sư tự động hóa** — hỗ trợ commissioning, kiểm tra I/O, chẩn đoán mạng công nghiệp, quản lý thiết bị & backup, troubleshooting, tính toán điện/motion, checklist FAT/SAT, phân tích sản xuất và báo cáo kỹ thuật.

![Dashboard](docs/screenshots/dashboard.png)

AFET là **công cụ hỗ trợ** — không thay thế phần mềm chính hãng của nhà sản xuất (TIA Portal, Sysmac Studio, GX Works, TwinCAT, Studio 5000, ...). Baseline hoạt động **read-only, offline-first**: không điều khiển thiết bị thật, không upload dữ liệu nhà máy lên Internet.

## Tính năng

| Khu vực | Chức năng |
|---|---|
| **Home** | Dashboard: thống kê thật từ DB, biểu đồ phân cấp/thiết bị, hoạt động gần đây, trạng thái hệ thống |
| **Project** | Quản lý cây Plant → Line → Machine → Station → Device, CRUD đầy đủ, soft delete |
| **Commissioning** | Import I/O list (CSV/Excel), quản lý DI/DO/AI/AO, ghi kết quả test với evidence, export |
| **Network** | Interface info, ping (series + latency), TCP port check, protocol adapter registry trung thực |
| **Devices** | Device inventory, search/filter, tài liệu đính kèm, lịch sử bảo trì |
| **Backup** | Import backup, version history, SHA-256 verify, so sánh version, restore checklist thủ công |
| **Troubleshooting** | Cơ sở dữ liệu alarm: root cause, corrective/preventive action, lịch sử xử lý, export |
| **Electrical** | 11 calculator: Ohm, power, cable drop, fuse reference, 4–20 mA, 0–10 V, RC, ... + NPN/PNP reference |
| **Motion** | 9 calculator: RPM↔speed, gear ratio, torque, accel time, pulse-to-distance, ... + motion profile chart |
| **Production** | Import dữ liệu sản xuất, OEE (A×P×Q), UPH, MTBF/MTTR, downtime Pareto, cycle time, trend |
| **Checklist** | FAT/SAT/Commissioning/Electrical/Network/Safety templates, evidence rules, sign-off |
| **Reports** | 8 loại báo cáo kỹ thuật, xuất HTML / CSV / Excel / PDF (hỗ trợ tiếng Việt) |
| **Knowledge Base** | Tài liệu kỹ thuật với category, tag, search, liên kết machine/device, đính kèm file |
| **Settings** | Đường dẫn dữ liệu, log, thông tin phiên bản |

![Motion](docs/screenshots/motion.png)

![Production](docs/screenshots/production.png)

## Kiến trúc

```
afet/
├── domain/          # Entities, enums, validation (pure Python)
├── application/     # Services: project, io, network, backup, troubleshooting,
│                    #   checklist, report, production, knowledge
├── infrastructure/  # SQLAlchemy models + Alembic migrations, repositories,
│                    #   logging (app/error/audit/comm), network adapters
└── ui/              # PyQt6: theme, widgets, dialogs, pages, main window
```

- **Layered:** UI → Application → Domain; Infrastructure cung cấp persistence/adapters.
- **Database:** SQLite + SQLAlchemy 2.x + Alembic (7 migrations).
- **Logging:** rotating `app.log`, `error.log`, `audit.log`, `comm.log` — sanitize CR/LF.
- **Security:** chống command injection (ping), SQL injection (parameterized), path traversal, HTML/CSV formula injection, log injection.

Chi tiết: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## Yêu cầu

- Windows 10/11
- Python 3.12+ (khi chạy từ source)

## Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy ứng dụng

```bash
python main.py
```

Dữ liệu lưu tại `%LOCALAPPDATA%\AFET\` (override bằng biến môi trường `AFET_DATA_DIR`).

## Chạy test

```bash
python -m pytest tests/ -q        # toàn bộ (~2 phút)
python -m pytest tests/unit -q    # unit tests
python -m pytest tests/ui -q      # UI smoke tests (offscreen)
```

**261 tests** — unit + integration + UI smoke, tất cả PASS.

## Build bản phát hành

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build.ps1
```

Output: `dist\AFET\AFET.exe` (one-folder, ~125 MB). Icon sinh tự động bởi `scripts/make_icon.py`.

## Dữ liệu mẫu

- `samples/io_list_sample.csv` — I/O list mẫu cho Commissioning
- `samples/production_sample.csv` — dữ liệu sản xuất mẫu cho Production Analyzer
- `samples/downtime_sample.csv` — downtime events mẫu
- `scripts/demo_seed.py` — tạo bộ dữ liệu demo đầy đủ qua service (idempotent)

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) | Hướng dẫn sử dụng từng module |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Kiến trúc hệ thống |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Lộ trình phát triển |
| [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) | Trạng thái hiện tại |
| [`docs/TEST_STRATEGY.md`](docs/TEST_STRATEGY.md) | Chiến lược kiểm thử |
| [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) | Kết quả kiểm thử |
| [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md) | Audit bảo mật thủ công |
| [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) | Quy trình phát hành |
| [`docs/TECHNICAL_DEBT.md`](docs/TECHNICAL_DEBT.md) | Nợ kỹ thuật |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Lịch sử thay đổi |

## Trạng thái

**v1.0.0 + M08** — 14/14 khu vực UI có chức năng thật, 9 services, 7 migrations, 261 tests pass.

- Security review chính thức (ANBM): **NOT_VERIFIED** — cần chạy trong môi trường có Sandbox. Audit thủ công: [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md).

## Giới hạn baseline

- **Read-only:** không ghi tham số, không điều khiển thiết bị thật, không auto-restore.
- **Protocol adapters:** Modbus/OPC UA/MQTT/PROFINET/EtherNet/IP khai báo `NOT_AVAILABLE` — chỉ có ping/TCP check.
- **Offline-first:** không sync cloud, không upload dữ liệu.
- **Single-user:** chưa có phân quyền.
