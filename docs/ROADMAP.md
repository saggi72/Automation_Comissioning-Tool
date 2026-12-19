# AFET — Roadmap

Mỗi milestone chỉ chuyển tiếp khi đạt Quality Gate (xem `docs/TEST_STRATEGY.md`).

## Baseline v1.0.0 — M00–M07 ✅ (2026-12-17 → 2026-12-18)

| Milestone | Nội dung | Trạng thái |
|---|---|---|
| M00 | Repository Audit & Foundation | ✅ |
| M01 | Foundation & Project/Machine Manager | ✅ |
| M02 | I/O Commissioning | ✅ |
| M03 | Network Diagnostic | ✅ |
| M04 | Backup & Troubleshooting | ✅ |
| M05 | Electrical & Motion Utilities | ✅ |
| M06 | FAT/SAT & Report | ✅ |
| M07 | Integration & Release (PyInstaller, docs) | ✅ |

## Post-v1.0.0 — M08–M12

### M08 — Security & Quality

- TD-011: security review chính thức (tài liệu `docs/SECURITY_REVIEW.md`; ANBM `/security-review` khi có Sandbox).
- TD-008: timestamp nhất quán UTC (TypeDecorator + migration an toàn).
- Dependency & configuration audit (pip-audit).
- Input validation, exception handling, audit logging review.
- Regression testing.

### M09 — CI/CD & Release Engineering

- TD-003: GitHub Actions workflow.
- Static checks + pytest trên runner.
- Build Windows artifact (one-folder, giữ nguyên `afet.spec`).
- Verify executable + resources.
- Publish artifact chỉ qua release workflow tường minh.

### M10 — Industrial Protocol Integration

- TD-006: adapter contract chung (metadata, lifecycle, capability, read-only ops, diagnostics, logging, status, test interface).
- Thứ tự: Modbus TCP → OPC UA → MQTT.
- Simulator-based integration tests; phân biệt rõ SIMULATED vs real hardware.
- Không ghi uncontrolled vào thiết bị production; không đổi cấu hình/interlock.

### M11 — Production & Knowledge

- TD-007: **đã triển khai ở commit `e7a15ef`** — milestone này verify lại workflow thực tế và bổ sung phần còn thiếu (nếu có) thay vì tạo lại.
- Production import, cycle time, OEE, downtime, alarm Pareto, knowledge search, troubleshooting records.
- Không dùng dữ liệu demo như dữ liệu production đã xác minh.

### M12 — Performance & Distribution

- TD-009: query optimization, tree lazy loading, performance benchmarks.
- TD-010: MSI installer, code signing preparation, update architecture, release checklist.
- Không auto-update âm thầm thay file ứng dụng.
