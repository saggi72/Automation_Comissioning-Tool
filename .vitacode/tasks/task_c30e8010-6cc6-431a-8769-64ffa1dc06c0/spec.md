# M06 — FAT/SAT & Report

## Goal

Quản lý checklist nghiệm thu (FAT/SAT/Commissioning/Electrical/Network/Safety) với template, evidence, sign-off và quy tắc không cho PASS khi thiếu bằng chứng; đồng thời tạo Report Generator xuất báo cáo kỹ thuật đa định dạng (HTML/CSV/Excel/PDF) từ dữ liệu thật của các module M01–M06.

## Current state

M01–M05 hoàn tất: layered architecture, SQLite + Alembic (migration 0001–0005), 192 tests pass. Checklist và Reports là placeholder NOT_IMPLEMENTED.

## Scope

**In scope:**
- Domain: `ChecklistType` (FAT/SAT/Commissioning/Electrical/Network/Safety), `ChecklistStatus` (DRAFT/IN_PROGRESS/COMPLETED/SIGNED_OFF), `ChecklistItemStatus` (NOT_TESTED/PASS/FAIL/WARNING/NOT_VERIFIED/NOT_APPLICABLE/WAIVED); entities `Checklist`, `ChecklistItem`; validation.
- DB: bảng `checklists`, `checklist_items` + migration `0006`.
- `ChecklistService`: tạo checklist từ built-in template (6 loại), thêm item, ghi kết quả (PASS cần evidence nếu item yêu cầu; WAIVED cần comment), sign-off (chỉ khi mọi item đã có kết quả), summary, soft delete cascade.
- `ReportService`: 8 loại báo cáo (Commissioning, I/O Test, Device Inventory, Backup, Troubleshooting, FAT/SAT, Maintenance, Network) từ dữ liệu thật; render HTML/CSV/Excel/PDF (PDF qua reportlab, fallback báo lỗi rõ nếu thiếu).
- UI: Checklist page (danh sách checklist + items + set result + evidence + sign-off) + Reports page (chọn loại/định dạng, generate).
- Tests: unit + integration + UI smoke.

**Out of scope:**
- Production Analyzer (chưa có nguồn dữ liệu sản xuất — giữ placeholder).
- Ký số điện tử (sign-off chỉ ghi nhận tên + timestamp).

## Requirements

1. Tạo checklist từ template chuẩn theo loại; item có Item ID, Description, Expected Result, Requires Evidence.
2. Ghi kết quả item: status chuẩn, actual result, comment, evidence path, responsible person, timestamp.
3. Không cho PASS nếu item yêu cầu evidence mà chưa đính kèm; không cho WAIVED nếu thiếu comment.
4. Sign-off chỉ khi mọi item đã có kết quả (khác NOT_TESTED); ghi signed_off_by + timestamp.
5. Summary đếm theo status; filter checklist theo loại/machine.
6. Report Generator: mỗi báo cáo có project info, timestamp, version, summary, sections; failed/warning items được liệt kê riêng.
7. Xuất được HTML, CSV, Excel; PDF nếu reportlab khả dụng.
8. Audit log cho mọi thao tác ghi; tests pass.

## Acceptance criteria

- Tạo FAT checklist → items từ template xuất hiện đúng.
- PASS item yêu cầu evidence mà thiếu → ValidationError.
- Sign-off khi còn item NOT_TESTED → ValidationError; sau khi điền đủ → SIGNED_OFF.
- I/O Test Report chứa điểm I/O thật từ DB; FAT/SAT Report chứa kết quả checklist.
- Xuất HTML/CSV/Excel mở được; PDF tạo được nếu reportlab có.
- `python -m pytest tests/ -v` pass toàn bộ.

## Risks

- reportlab có thể bị proxy chặn → fallback HTML + thông báo rõ, PDF tests skip.
- Báo cáo phụ thuộc nhiều module → ReportService chỉ đọc qua repositories, không sửa dữ liệu.
