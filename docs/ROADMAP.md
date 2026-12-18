# AFET — Roadmap

Mỗi milestone chỉ chuyển tiếp khi đạt Quality Gate (xem `docs/TEST_STRATEGY.md`).

## M00 — Repository Audit & Foundation ✅ (2026-12-17)

- Audit repository, môi trường, dependencies.
- Tạo baseline docs: PROJECT_STATUS, ARCHITECTURE, ROADMAP, TECHNICAL_DEBT, TEST_STRATEGY.
- README, .gitignore.

## M01 — Foundation & Project/Machine Manager

- Project skeleton theo kiến trúc layered.
- DB foundation: SQLite + SQLAlchemy + Alembic.
- Logging foundation.
- UI shell: main window, navigation, dashboard, Project Explorer.
- CRUD: Project → Plant → Production Line → Machine → Station → Device.
- Device fields đầy đủ theo spec, tài liệu đính kèm, lịch sử bảo trì.
- Unit + integration tests.

## M02 — I/O Commissioning

- Import I/O list (Excel/CSV).
- Quản lý DI/DO/AI/AO, mapping PLC/terminal/device.
- Test record, trạng thái PASS/FAIL/WARNING/NOT_VERIFIED/NOT_APPLICABLE.
- Export kết quả, báo cáo I/O.

## M03 — Network Diagnostic

- Network interface info, ping, TCP port check.
- Protocol adapter foundation (Modbus TCP/RTU, OPC UA, MQTT...).
- Latency monitoring, log analysis, device inventory.

## M04 — Backup & Troubleshooting

- Backup manager, version history, file hash, comparison.
- Alarm & troubleshooting database, knowledge base.

## M05 — Electrical & Motion Utilities

- Thư viện tính toán điện (M07) và motion (M08) với unit test đầy đủ.

## M06 — FAT/SAT & Report

- Checklist manager, evidence, sign-off.
- Report generator (PDF/Excel/CSV/HTML).

## M07 — Integration & Release

- Hoàn thiện adapter, security, performance.
- PyInstaller packaging, tài liệu người dùng.
