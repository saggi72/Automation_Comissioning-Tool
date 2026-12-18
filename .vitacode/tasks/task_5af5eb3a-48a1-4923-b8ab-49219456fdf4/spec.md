# M03 — Network Diagnostic

## Goal

Cung cấp công cụ chẩn đoán mạng công nghiệp read-only: xem thông tin interface/IP, ping, kiểm tra TCP port, đo latency, và nền tảng Protocol Adapter Interface để mở rộng giao thức — không scan ngoài phạm vi mạng được phép, không ghi tham số thiết bị.

## Current state

M01 (project/machine manager) và M02 (I/O commissioning) hoàn tất: layered architecture, SQLite + Alembic (migration 0001–0003), 72 tests pass. Network là placeholder NOT_IMPLEMENTED.

## Scope

**In scope:**
- Domain: `PingResult`, `PortCheckResult`, `NetworkInterfaceInfo`; `AdapterCapability` enum (IMPLEMENTED/PARTIALLY_IMPLEMENTED/SIMULATED/NOT_AVAILABLE/NOT_VERIFIED); `ProtocolAdapter` ABC + `AdapterRegistry` khai báo trung thực.
- Infrastructure: ping qua subprocess (Windows/Linux, không shell=True, validate host chống injection); TCP port check qua socket; interface info qua psutil (fallback stdlib).
- Application: `NetworkService` — interfaces, ping đơn, ping series (min/avg/max/loss), port check, adapter listing; log ra `comm.log`.
- Logging: thêm kênh `comm.log` (Communication Log).
- UI: Network page 4 tab — Interfaces, Ping, Port Check, Protocol Adapters; ping chạy trong QThread (UI không đơ).
- Tests: unit (parser ping, validate host, registry), integration (port check với socket thật, ping localhost không exception, interfaces), UI smoke.

**Out of scope:**
- Modbus/OPC UA/MQTT thực thi (chỉ khai báo NOT_AVAILABLE).
- Network scan, packet capture, ghi cấu hình thiết bị.

## Requirements

1. Hiển thị interface: tên, địa chỉ IP/netmask/MAC, trạng thái up/down, tốc độ.
2. Ping host với timeout; trả success + RTT; lỗi rõ ràng khi host không hợp lệ.
3. Ping series N lần: sent/received/loss %, min/avg/max RTT.
4. TCP port check: open/closed + thời gian phản hồi.
5. Adapter registry khai báo capability trung thực — protocol adapter chưa triển khai là NOT_AVAILABLE.
6. Không dùng shell=True; validate host chống command injection.
7. Log chẩn đoán ra `comm.log`.
8. Tests pass.

## Acceptance criteria

- Network page hiển thị interfaces thật của máy.
- Ping localhost trả kết quả (success hoặc lỗi mạng rõ ràng, không crash).
- Port check với socket đang listen trả open=True; port đóng trả open=False.
- Adapter tab hiển thị capability NOT_AVAILABLE cho Modbus/OPC UA/MQTT.
- `python -m pytest tests/ -v` pass toàn bộ.

## Risks

- psutil có thể bị proxy chặn → fallback stdlib (tên interface + IP hostname).
- Ping phụ thuộc môi trường mạng → test chỉ assert không exception, không assert success.
- Windows ping output đa ngôn ngữ → parser dùng regex theo đơn vị "ms".
