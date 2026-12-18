# AFET — Architecture

Cập nhật sau baseline v1.0.0 (M00–M07).

## 1. Nguyên tắc

- Modular Monolith: một ứng dụng desktop, tách module theo layer và theo domain.
- Offline-first: SQLite local, file local, không phụ thuộc cloud.
- Read-only baseline: không tự động ghi cấu hình/điều khiển thiết bị thật.
- Tách biệt: UI / Application / Domain / Infrastructure / Database / Integration / Testing.

## 2. Tech stack

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12 |
| Desktop UI | PyQt6 (charts vẽ bằng QPainter — PyQt6-Charts bị proxy chặn khi cài, fallback theo spec) |
| Theme/icons | QSS + qtawesome (Font Awesome) |
| Database | SQLite + SQLAlchemy 2.x |
| Migration | Alembic (0001–0006) |
| Test | pytest, pytest-qt |
| Logging | Python logging (structured, rotating) |
| Import/Export | openpyxl (Excel), reportlab (PDF), csv (stdlib) |
| Network | psutil (interfaces), socket, subprocess ping |
| Packaging | PyInstaller one-folder (`afet.spec`, `scripts/build.ps1`) |

## 3. Cấu trúc package

```
MasterTool/
├── main.py                     # entry point
├── afet.spec                   # PyInstaller spec
├── requirements.txt
├── afet/
│   ├── app.py                  # bootstrap ứng dụng (7 services)
│   ├── config.py               # đường dẫn dữ liệu, settings
│   ├── domain/                 # entities, enums, validation, calculations, adapters (pure Python)
│   ├── application/            # services / use cases
│   │   ├── project_service.py
│   │   ├── io_service.py
│   │   ├── network_service.py
│   │   ├── backup_service.py
│   │   ├── troubleshooting_service.py
│   │   ├── checklist_service.py
│   │   ├── report_service.py
│   │   ├── electrical_calcs.py
│   │   └── motion_calcs.py
│   ├── infrastructure/
│   │   ├── db/                 # ORM models, session, repositories, migrations
│   │   ├── logging/            # cấu hình logging (app/error/comm/audit)
│   │   └── network/            # ping, port check, interfaces
│   └── ui/
│       ├── main_window.py
│       ├── theme/              # QSS, màu, font
│       ├── widgets/            # widget dùng chung + CalculatorPanel + charts
│       ├── dialogs/            # entity/backup/alarm/checklist/io dialogs
│       └── pages/              # 14 khu vực chức năng
├── scripts/                    # make_icon.py, build.ps1, version_info.txt
├── samples/                    # io_list_sample.csv
├── assets/                     # afet.ico, afet.png
├── tests/
│   ├── unit/
│   ├── integration/
│   └── ui/
└── docs/
```

## 4. Luồng phụ thuộc

```
UI → Application → Domain
         ↓
   Infrastructure (DB, storage, logging, network)
```

- Domain không import Qt, SQLAlchemy hay bất kỳ thư viện hạ tầng nào.
- Application chỉ làm việc với domain entities và repository interfaces.
- Infrastructure triển khai repository interfaces bằng SQLAlchemy.
- UI chỉ gọi application services, không truy cập DB trực tiếp.

## 5. Database

- SQLite, file trong thư mục dữ liệu ứng dụng (`%LOCALAPPDATA%/AFET` hoặc `AFET_DATA_DIR`).
- SQLAlchemy 2.x ORM + Alembic migration (0001–0006).
- Quy ước chung: `id` (PK), `created_at`, `updated_at`, `deleted_at` (soft delete).
- Transaction cho mọi thao tác ghi; audit log ghi cùng transaction với thay đổi dữ liệu.
- Bảng: projects, plants, production_lines, machines, stations, devices, device_documents,
  maintenance_records, audit_logs, io_points, io_test_results, backups, backup_versions,
  alarms, troubleshooting_records, checklists, checklist_items.

## 6. Adapter & Plugin

Interface chuẩn (định nghĩa từ sớm, triển khai dần):

- `VendorAdapter` — giao tiếp thiết bị theo hãng.
- `ProtocolAdapter` — Modbus TCP/RTU, OPC UA, MQTT, ... (hiện tất cả NOT_AVAILABLE).
- `FileImportAdapter` — Excel/CSV/XML/YAML.
- `DataExportAdapter` — Excel/CSV/PDF/HTML.
- `ReportAdapter` — mẫu báo cáo.

Mỗi adapter khai báo: Adapter ID, Version, Vendor, Supported Devices/Protocols/Operations, Dependencies, Availability, Capability Level.

Capability levels: `IMPLEMENTED`, `PARTIALLY_IMPLEMENTED`, `SIMULATED`, `NOT_AVAILABLE`, `NOT_VERIFIED`.

## 7. Logging

- Structured logging, rotation theo dung lượng.
- Kênh: `app.log`, `error.log`, `comm.log` (giao tiếp), `audit.log` (thao tác dữ liệu).
- Không ghi password/token/thông tin xác thực vào log.
- Sanitize CR/LF trong audit/comm log chống log injection.

## 8. Security

- Baseline read-only với thiết bị thật.
- Xác nhận trước thao tác xóa/ảnh hưởng dữ liệu.
- Input validation ở application layer (ValidationError thay vì IntegrityError).
- Không upload dữ liệu nhà máy lên Internet.
- Chống command injection (ping không dùng shell), CSV/Excel formula injection (sanitize),
  HTML injection (escape), path traversal (chỉ dùng tên file khi copy backup).

## 9. UI

- Phong cách Industrial Engineering Software, dark theme.
- Top navigation 14 khu vực: Home, Project, Commissioning, Network, Devices, Backup, Troubleshooting, Electrical, Motion, Production, Checklist, Reports, Knowledge Base, Settings.
- Project Explorer sidebar, dashboard, dockable panels, status bar, log viewer.
- Trạng thái UI: Empty / Loading / Success / Warning / Error.
- Bảng dữ liệu: search, filter, sort.
- Production + Knowledge Base là placeholder NOT_IMPLEMENTED (trung thực, không giả lập).
