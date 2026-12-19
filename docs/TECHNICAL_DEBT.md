# AFET — Technical Debt

Cập nhật sau audit post-v1.0.0 (2026-12-19). Trạng thái được **xác minh lại với source thực tế**, không dựa vào tài liệu cũ.

| ID | Mô tả | Mức độ | Trạng thái xác minh | Kế hoạch |
|---|---|---|---|---|
| TD-001 | `.idea/` stage vào git index | — | **RESOLVED** — `git ls-files` không còn `.idea` | — |
| TD-002 | Repository chưa có commit | — | **RESOLVED** — baseline `094a0e4`, tag `v1.0.0`, HEAD `50da03b` | — |
| TD-003 | Chưa có CI/CD | Thấp | **RESOLVED (M09)** — GitHub Actions CI + Release workflows; runtime verified: 6/6 CI runs success trên GitHub (ruff + pytest + pip-audit trên windows-latest) | — |
| TD-004 | Chưa có packaging | — | **RESOLVED (M07)** — `afet.spec`, `dist/AFET/AFET.exe` | — |
| TD-005 | UI chỉ tiếng Anh, chưa i18n | Thấp | **CONFIRMED** — chuỗi UI hardcode tiếng Anh | Ngoài roadmap hiện tại |
| TD-006 | Chưa có protocol adapter thực tế | Cao | **PARTIALLY RESOLVED (M10 + stage 2)** — Modbus TCP, OPC UA, MQTT đã triển khai read-only với simulator tests; Modbus RTU/PROFINET/EtherNet/IP vẫn `NOT_AVAILABLE`; real hardware NOT_VERIFIED | Khi có thiết bị thật để verify |
| TD-007 | Production Analyzer + Knowledge Base là placeholder | — | **RESOLVED (commit `e7a15ef`)** — cả 2 module đã triển khai đầy đủ với tests; M11 verify lại 7 workflow + bổ sung Alarm Pareto | — |
| TD-008 | Timestamp tz-aware vs naive không nhất quán | Trung bình | **CONFIRMED** — `utcnow()` trả tz-aware nhưng cột `DateTime` naive; reload trả naive | M08 — TypeDecorator UTC |
| TD-009 | Tree refresh N+1 queries | Thấp | **RESOLVED (M12)** — `hierarchy_snapshot()` 6 queries cố định; benchmark trong `tests/integration/test_performance.py` | — |
| TD-010 | Code signing / MSI / auto-update | Thấp | **PARTIALLY RESOLVED (M12)** — Inno Setup installer **build verified** (`dist/installer/AFET-1.1.0-setup.exe`, 47 MB); code signing prep + update architecture docs; chưa có chứng chỉ doanh nghiệp | Khi có chứng chỉ |
| TD-011 | Chưa có security review chính thức | Trung bình | **CONFIRMED** — audit thủ công có (`docs/SECURITY_AUDIT.md`); ANBM `/security-review` NOT_VERIFIED (cần Sandbox) | M08 — `docs/SECURITY_REVIEW.md` |

## Ghi chú audit

- **Baseline thực tế:** repo đã vượt baseline được nêu (`094a0e4`/v1.0.0) — HEAD hiện tại `50da03b` gồm M08 Production & Knowledge, security fixes (`3e35b13`), và theme fixes. Mọi milestone mới phải giữ nguyên các chức năng này.
- **TD-007 đã lỗi thời** trong tài liệu cũ; đã đánh dấu RESOLVED sau khi xác minh source.
- **TD-008** là hạng mục chính của M08 cùng với TD-011.
