# AFET — Next Steps

## Sau M07 (baseline v1.0.0)

1. **Security Review** cho M01–M07 (theo quy trình) — người dùng chạy `/security-review`.
2. Commit baseline + tag `v1.0.0` khi người dùng xác nhận.
3. Gỡ `.idea/` khỏi git index (TD-001).

## Hướng phát triển tiếp theo (ngoài baseline)

- **Protocol adapters thực thi**: Modbus TCP/RTU, OPC UA, MQTT (read-only trước, ghi sau khi có phê duyệt an toàn).
- **Production Analyzer**: OEE, downtime Pareto, cycle time — cần nguồn dữ liệu sản xuất thật.
- **Knowledge Base**: full-text search tài liệu, version history.
- **Sync/cloud**: sync queue, conflict detection (hybrid mode).
- **Packaging nâng cao**: code signing, installer MSI/Inno Setup, auto-update.
- **CI/CD**: tự động hóa test + build.
