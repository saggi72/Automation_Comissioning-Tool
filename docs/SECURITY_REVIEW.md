# AFET — Security Review

**Ngày:** 2026-12-19
**Phạm vi:** Toàn bộ codebase AFET (HEAD `50da03b` + M08 changes)
**Trạng thái ANBM chính thức:** NOT_VERIFIED — `/security-review` cần môi trường có Sandbox; tài liệu này là review thủ công + dependency audit tự động.

## 1. Dependency audit (pip-audit)

| Hạng mục | Kết quả |
|---|---|
| `pip-audit -r requirements.txt` | **PASS** — không có lỗ hổng đã biết |
| Thời điểm chạy | 2026-12-19 |
| Ghi chú | Chạy lại trước mỗi release; thêm vào CI ở M09 |

## 2. Kiểm tra theo nhóm rủi ro

| Nhóm | Kết quả | Bằng chứng |
|---|---|---|
| Hardcoded secrets | PASS | Không có password/token/key trong source, scripts, spec |
| Command injection | PASS | Ping dùng `shell=False`; `validate_host` chặn metacharacters, whitespace, leading dash |
| SQL injection | PASS | Toàn bộ SQLAlchemy parameterized; raw SQL chỉ là PRAGMA tĩnh |
| Path traversal | PASS | Copy file dùng `source_path.name` (backup, documents, knowledge) |
| Log injection | PASS | Tất cả audit writers escape CR/LF (`_log_safe` pattern) |
| HTML injection | PASS | Report HTML + alarm/knowledge detail panel đều `html.escape` |
| CSV/Excel formula injection | PASS | `_sanitize_cell` áp dụng cho mọi giá trị xuất (kể cả project info/summary) |
| File import DoS | PASS | Giới hạn 50 MB cho I/O và production import |
| Sensitive data logging | PASS | Không có auth/credential trong hệ thống; log sanitize CR/LF |
| Data exfiltration | PASS | Offline-first; không có code upload/network ra ngoài |
| Device write safety | PASS | Baseline read-only; không có lệnh ghi thiết bị |

## 3. Timestamp consistency (TD-008) — đã khắc phục

**Vấn đề:** `utcnow()` trả tz-aware nhưng cột `DateTime` naive — sau reload từ SQLite, timestamps trở thành naive, gây so sánh sai giữa các giá trị trong bộ nhớ và từ DB.

**Khắc phục:** `UTCDateTime` TypeDecorator trong `afet/infrastructure/db/models.py`:
- **Bind:** tz-aware → chuyển UTC + strip tzinfo; naive → giả định đã là UTC (định dạng lưu trữ lịch sử).
- **Result:** naive → gắn tzinfo UTC; aware → chuyển UTC.

**Migration strategy:** Không cần migration schema — dữ liệu đã lưu là UTC naive. Đã xác minh với DB thực tế tại `%LOCALAPPDATA%\AFET\afet.db`: dữ liệu cũ đọc ra tz-aware UTC đúng.

**Tests:** `tests/integration/test_timestamps.py` — 6 tests:
1. `created_at` tz-aware UTC sau reload.
2. Naive input được coi là UTC.
3. Aware input ở timezone khác (+7) được chuyển đúng về UTC.
4. `deleted_at` (soft delete) tz-aware UTC.
5. `updated_at` refresh khi update, giữ tz-aware.
6. Nullable timestamp columns round-trip tz-aware.

## 4. Phát hiện và khắc phục trước đó (tham chiếu)

| ID | Mô tả | Trạng thái |
|---|---|---|
| F-01 | Log injection trong audit log (io/project service) | Đã sửa — commit `3e35b13` |
| F-02 | Thiếu giới hạn kích thước file import | Đã sửa — commit `3e35b13` |
| F-03 | Excel date cells thành datetime string | Đã sửa — commit `077f234` |

## 5. Rủi ro tồn đọng

1. **ANBM review chính thức** — NOT_VERIFIED; cần chạy `/security-review` trong môi trường có Sandbox.
2. **SQLite không mã hóa** — dữ liệu nhà máy lưu plaintext trên đĩa; chấp nhận cho baseline offline.
3. **Không có auth/phân quyền** — baseline single-user; phân quyền là hạng mục tương lai.
4. **Protocol adapters chưa thực thi** — không có bề mặt tấn công mạng mới; khi triển khai M10 phải review lại.

## 6. Kết luận

- **Dependency audit:** PASS.
- **Audit thủ công:** không có lỗ hổng Critical/High; TD-008 đã khắc phục với tests.
- **ANBM chính thức:** NOT_VERIFIED — không chuyển thành PASS cho đến khi có kết quả từ môi trường có Sandbox.
