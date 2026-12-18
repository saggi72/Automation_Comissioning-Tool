# AFET — Technical Debt

Cập nhật sau baseline v1.0.0 (M00–M07).

| ID | Mô tả | Mức độ | Kế hoạch |
|---|---|---|---|
| TD-001 | ~~`.idea/` đang được stage vào git index~~ | — | **Đã giải quyết** — gỡ khỏi index, `.gitignore` chặn |
| TD-002 | ~~Repository chưa có commit nào~~ | — | **Đã giải quyết** — baseline commit `094a0e4` + tag `v1.0.0` |
| TD-003 | Chưa có CI/CD | Thấp | Tự động hóa test + build (GitHub Actions hoặc tương đương) |
| TD-004 | ~~Chưa có packaging~~ | — | **Đã giải quyết (M07)** — PyInstaller one-folder, `dist/AFET/AFET.exe` |
| TD-005 | UI chỉ tiếng Anh, chưa có i18n | Thấp | Cân nhắc khi có yêu cầu đa ngôn ngữ |
| TD-006 | Chưa có protocol adapter thực tế (Modbus/OPC UA/MQTT) | Cao | Khai báo NOT_AVAILABLE trung thực; mọi kết quả phần cứng là NOT_VERIFIED cho đến khi có thiết bị thật |
| TD-007 | Production Analyzer + Knowledge Base là placeholder | Trung bình | Cần nguồn dữ liệu sản xuất / use case rõ ràng trước khi triển khai |
| TD-008 | Timestamp tz-aware vs naive không nhất quán (SQLite) | Thấp | Chỉ ảnh hưởng so sánh thời gian; cân nhắc TypeDecorator UTC |
| TD-009 | Tree refresh N+1 queries | Thấp | Chấp nhận ở quy mô hiện tại; tối ưu khi dữ liệu lớn |
| TD-010 | Code signing / installer MSI / auto-update chưa có | Thấp | Bước tương lai trong `docs/RELEASE_CHECKLIST.md` |
| TD-011 | Chưa có security review chính thức | Trung bình | Người dùng chạy `/security-review` trước khi phát hành |
