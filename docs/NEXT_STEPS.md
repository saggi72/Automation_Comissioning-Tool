# AFET — Next Steps

## Sau M08 (hiện tại)

1. **Security Review** cho M01–M08 — chạy `/security-review` trong môi trường có Sandbox (audit thủ công đã có tại `docs/SECURITY_AUDIT.md`).
2. Commit + tag khi người dùng xác nhận.

## Hướng phát triển tiếp theo (ngoài baseline)

- **Protocol adapters thực thi**: Modbus TCP/RTU, OPC UA, MQTT (read-only trước, ghi sau khi có phê duyệt an toàn).
- **Production Analyzer nâng cao**: kết nối trực tiếp PLC/SCADA, OEE theo ca, export báo cáo production.
- **Knowledge Base nâng cao**: full-text search (FTS5), version history tài liệu, preview PDF trong app.
- **Sync/cloud**: sync queue, conflict detection (hybrid mode).
- **Packaging nâng cao**: code signing, installer MSI/Inno Setup, auto-update.
- **CI/CD**: tự động hóa test + build.
