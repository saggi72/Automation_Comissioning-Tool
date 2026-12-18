# AFET — Security Audit (Manual)

**Ngày:** 2026-12-18
**Phạm vi:** Toàn bộ baseline v1.0.0 (commit `2c17b25`, sau fix `3e35b13`)
**Phương pháp:** Audit thủ công (ANBM `/security-review` chính thức: **NOT_VERIFIED** — Sandbox không khả dụng trong phiên này; cần chạy lại trong môi trường có Sandbox để có verdict chính thức)

## Kết quả tổng hợp

| Nhóm kiểm tra | Kết quả | Ghi chú |
|---|---|---|
| Hardcoded secrets (password/token/key) | PASS | Không tìm thấy pattern nào trong `afet/`, `scripts/`, `afet.spec` |
| Private keys / cloud tokens | PASS | Không có |
| Command injection | PASS | Ping dùng `shell=False`, host validate chặn metacharacters/whitespace/leading dash |
| SQL injection | PASS | Toàn bộ dùng SQLAlchemy parameterized; raw SQL chỉ là PRAGMA tĩnh |
| Path traversal | PASS | Copy file dùng `source_path.name` (strip thư mục) ở backup + documents |
| Log injection | **FIXED** | `io_service` + `project_service` thiếu sanitize CR/LF → đã sửa (commit `3e35b13`) |
| HTML injection | PASS | Report HTML + alarm detail panel đều `html.escape` |
| CSV/Excel formula injection | PASS | `_sanitize_cell` áp dụng cho mọi giá trị xuất (kể cả project info/summary) |
| File import DoS | **FIXED** | Thêm giới hạn 50 MB cho I/O import (commit `3e35b13`) |
| Sensitive data logging | PASS | Không có auth/credential trong hệ thống; audit/comm log sanitize CR/LF |
| Dependencies (SCA) | NOT_VERIFIED | Không chạy được pip-audit/trivy; các phiên bản đang dùng đều mới (PyQt6 6.12.1, SQLAlchemy 2.1.10, pillow 13.0.0, reportlab 5.1.3, openpyxl 3.1.5, psutil 7.2.2) |
| Data exfiltration | PASS | Offline-first; không có code upload/network ra ngoài (chỉ ping/port check do người dùng chủ động) |
| Device write safety | PASS | Baseline read-only; không có lệnh ghi thiết bị |

## Phát hiện và khắc phục

### F-01 — Log injection trong audit log (Minor, đã sửa)

- **Vị trí:** `afet/application/io_service.py:89`, `afet/application/project_service.py:39`
- **Mô tả:** Tên project/device hoặc tag I/O từ file import chứa `\n` có thể tạo dòng log giả trong `audit.log` (ví dụ tên `"Evil\n2026-12-18 | INFO | FORGED ENTRY"`).
- **Tác động:** Thấp — log cục bộ, kẻ tấn công cần quyền nhập liệu trên máy; nhưng làm sai lệch dấu vết audit.
- **Khắc phục:** Escape CR/LF như các service khác (`_log_safe` pattern). Regression test: `test_audit_log_sanitizes_newlines_in_names`.

### F-02 — Thiếu giới hạn kích thước file import (Minor, đã sửa)

- **Vị trí:** `afet/application/io_service.py` — `import_io_list`
- **Mô tả:** File CSV/Excel rất lớn được đọc toàn bộ vào bộ nhớ.
- **Tác động:** Thấp — DoS cục bộ khi người dùng chọn nhầm file khổng lồ.
- **Khắc phục:** Từ chối file > 50 MB với thông báo rõ. Regression test: `test_import_rejects_oversized_file`.

## Rủi ro tồn đọng

1. **SCA chưa chạy** — cần `pip-audit`/`trivy` trong môi trường có Sandbox.
2. **ANBM review chính thức chưa chạy** — verdict chính thức cần `/security-review` trong môi trường có Sandbox.
3. **SQLite không mã hóa** — dữ liệu nhà máy lưu plaintext trên đĩa; chấp nhận cho baseline offline, cân nhắc mã hóa khi có yêu cầu.
4. **Không có auth/phân quyền** — baseline single-user; phân quyền là hạng mục tương lai theo spec.

## Kết luận

Baseline v1.0.0 **không có lỗ hổng Critical/High** theo audit thủ công. 2 phát hiện Minor đã được sửa và có regression test (236/236 tests pass). Trạng thái ANBM chính thức: **NOT_VERIFIED** cho đến khi chạy `/security-review` trong môi trường có Sandbox.
