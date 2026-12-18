# M01 — Foundation & Project/Machine Manager

## Goal

Xây dựng nền tảng kỹ thuật của AFET (skeleton, database, logging, UI shell) và module đầu tiên — quản lý cấu trúc nhà máy Project → Plant → Production Line → Machine → Station → Device — để kỹ sư có thể tạo cấu trúc nhà máy, quản lý thiết bị và theo dõi qua dashboard.

## Current state

- Repository trống: chỉ có `main.py` mẫu PyCharm, chưa có commit, chưa có dependencies, chưa có test.
- Baseline docs đã tạo trong M00: `docs/PROJECT_STATUS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/TECHNICAL_DEBT.md`, `docs/TEST_STRATEGY.md`.
- Screenshot đính kèm là design reference cho UI shell (dark industrial theme, top navigation, Project Explorer, dashboard).

## Scope

**In scope:**

- Project skeleton theo kiến trúc layered trong `docs/ARCHITECTURE.md`.
- Dependencies: PyQt6, PyQt6-Charts, SQLAlchemy 2.x, Alembic, pytest, pytest-qt, qtawesome.
- Database: SQLite + SQLAlchemy models cho `projects`, `plants`, `production_lines`, `machines`, `stations`, `devices`, `device_documents`, `maintenance_records`, `audit_logs`; Alembic migration đầu tiên.
- Logging: structured logging với rotation (`app.log`, `error.log`, `audit.log`).
- UI shell: main window, top navigation 14 khu vực, Project Explorer sidebar, dashboard (stat cards + charts, empty state khi chưa có dữ liệu), status bar, log viewer panel.
- M01 CRUD: tạo/sửa/xóa mềm (soft delete) cho 6 entity; đầy đủ trường thiết bị theo spec; search/filter; đính kèm tài liệu; lịch sử bảo trì cơ bản.
- Tests: unit tests (domain/services) + integration tests (repositories với SQLite tạm).
- Docs: cập nhật `PROJECT_STATUS.md`, tạo `TEST_REPORT.md`, `NEXT_STEPS.md`, cập nhật `CHANGELOG.md`.

**Out of scope:**

- M02–M12: chỉ có placeholder page với trạng thái "NOT_IMPLEMENTED" rõ ràng.
- Kết nối thiết bị thật, protocol adapter thực thi, sync/cloud.
- Packaging PyInstaller.

## Requirements

1. Ứng dụng khởi chạy bằng `python main.py`, mở main window ổn định.
2. Database tự tạo trong thư mục dữ liệu ứng dụng (không hardcode đường dẫn cá nhân), có Alembic migration.
3. CRUD đầy đủ cho Project, Plant, Production Line, Machine, Station, Device với validation và logging.
4. Soft delete: không xóa cứng dữ liệu người dùng; thao tác xóa có xác nhận.
5. Project Explorer hiển thị cây phân cấp từ DB và cập nhật khi dữ liệu thay đổi.
6. Dashboard hiển thị số liệu thật từ DB; empty state khi chưa có dữ liệu.
7. Search/filter hoạt động trên danh sách thiết bị.
8. Mọi thao tác ghi dữ liệu có audit log.
9. Unit + integration tests pass.
10. UI tiếng Anh (theo design reference), code/identifiers tiếng Anh.

## Acceptance criteria

- `python -m pytest tests/ -v` pass toàn bộ.
- Tạo được chuỗi Plant → Line → Machine → Station → Device qua UI; dữ liệu persist sau khi restart.
- Dashboard cập nhật số liệu sau khi tạo dữ liệu.
- Log files được tạo và rotate đúng cấu hình.
- Không có lỗi khi chạy ứng dụng.

## Risks

- PyQt6-Charts có thể gặp vấn đề cài đặt → fallback pyqtgraph hoặc custom-painted chart.
- Khối lượng milestone lớn → chia nhỏ theo plan, test sau từng nhóm thay đổi.
- Hiển thị DPI/font trên Windows → kiểm tra trên môi trường thực tế.
