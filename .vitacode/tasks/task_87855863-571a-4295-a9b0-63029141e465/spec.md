# M02 — I/O Commissioning Manager

## Goal

Cho phép kỹ sư import I/O list, quản lý điểm I/O (DI/DO/AI/AO), ghi nhận kết quả test với trạng thái chuẩn, lọc/tìm kiếm và export kết quả — baseline read-only, không kích hoạt output trên máy thật.

## Current state

M01 hoàn tất: layered architecture (domain/application/infrastructure/ui), SQLite + Alembic migration 0001, ProjectService với audit log, UI shell 14 khu vực với Commissioning là placeholder NOT_IMPLEMENTED. 41 tests pass.

## Scope

**In scope:**
- Domain: `IoType` (DI/DO/AI/AO), `IoTestStatus` (NOT_TESTED/PASS/FAIL/WARNING/NOT_VERIFIED/NOT_APPLICABLE), `IoPoint`, `IoTestResult`, validation.
- DB: bảng `io_points`, `io_test_results` + migration `0002`.
- Repositories: `IoPointRepository` (search/filter), `IoTestResultRepository`.
- `IoService`: import CSV/Excel, record test, export CSV/Excel, filter, summary, audit log.
- UI: Commissioning page (station selector, import/export, filters, bảng I/O, summary) + Record Test dialog (status, actual value, comment, tested by, evidence).
- Sample CSV, tests, docs.

**Out of scope:**
- Giao tiếp PLC thật, force/kích hoạt output, auto-test, protocol adapter.

## Requirements

1. Import I/O list từ CSV và Excel vào station; lỗi từng dòng được báo cáo, không abort toàn bộ.
2. Quản lý DI/DO/AI/AO với PLC address, terminal, module, channel, device mapping, expected state, unit, range.
3. Ghi nhận test result với status chuẩn + actual value, comment, tested by, evidence.
4. Lọc theo station/module/type/status + text search.
5. Export kết quả CSV/Excel.
6. Summary đếm theo status.
7. Không kích hoạt output — baseline read-only.
8. Audit log cho import/test/export/delete.
9. Tests pass.

## Acceptance criteria

- Import sample CSV → points hiển thị trong bảng.
- Record PASS/FAIL → status cập nhật, test result row tạo, audit ghi.
- Export → file chứa đầy đủ points + kết quả.
- `python -m pytest tests/ -v` pass toàn bộ.

## Risks

- openpyxl có thể bị proxy chặn → fallback CSV-only với thông báo rõ (Excel tests skip).
- Excel format đa dạng → chuẩn hóa header theo tên cột, báo lỗi rõ ràng.
