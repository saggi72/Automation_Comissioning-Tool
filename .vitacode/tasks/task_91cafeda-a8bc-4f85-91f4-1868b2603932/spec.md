# M04 — Backup & Troubleshooting

## Goal

Cho phép kỹ sư quản lý backup thiết bị (import, version history, hash, so sánh, verify, restore checklist thủ công) và xây dựng cơ sở dữ liệu alarm/troubleshooting tái sử dụng (search, filter, knowledge base, export) — baseline read-only, không tự động restore hoặc download xuống máy thật.

## Current state

M01–M03 hoàn tất: layered architecture, SQLite + Alembic (migration 0001–0003), 99 tests pass. Backup và Troubleshooting là placeholder NOT_IMPLEMENTED.

## Scope

**In scope:**
- Domain: `BackupCategory` (PLC/HMI/Servo/Robot/Device Parameters/Network/Documentation), `AlarmSeverity` (INFO/WARNING/CRITICAL); entities `Backup`, `BackupVersion`, `Alarm`, `TroubleshootingRecord`; validation.
- DB: bảng `backups`, `backup_versions`, `alarms`, `troubleshooting_records` + migration `0004`.
- `BackupService`: tạo backup, import version (copy file vào storage, SHA-256, version number), verify (re-hash), compare (hash + metadata + text diff cho file text), restore checklist thủ công, soft delete cascade.
- `TroubleshootingService`: CRUD alarm, search/filter theo machine/device/severity, thêm record lịch sử, export CSV.
- UI: Backup page (danh sách backup, version history, import/verify/compare/delete) + Troubleshooting page (search/filter, alarm table, detail panel, dialogs).
- Tests: unit + integration + UI smoke.

**Out of scope:**
- Auto-restore, download chương trình xuống thiết bị, kết nối vendor tool.
- Binary diff nâng cao (chỉ hash + text diff cho file text).

## Requirements

1. Import backup file: copy vào `backups/` storage, tính SHA-256, gán version number tăng dần.
2. Version history hiển thị đầy đủ: version, file, hash, size, notes, created_by, timestamp.
3. Verify: re-hash file trên đĩa, so sánh với hash đã lưu, báo PASS/FAIL/MISSING.
4. Compare 2 version: hash equal, size diff, text diff summary (nếu cả hai là text).
5. Restore checklist: sinh danh sách bước thủ công — không tự động restore.
6. Alarm CRUD đầy đủ trường theo spec (code, description, machine, station, device, root cause, evidence, corrective, preventive, resolution time, related document).
7. Search alarm theo text; filter theo machine/device/severity.
8. Troubleshooting records: lịch sử theo alarm với occurred/resolved/notes/resolved_by.
9. Export alarm list CSV (sanitize formula injection).
10. Audit log cho mọi thao tác ghi; tests pass.

## Acceptance criteria

- Import 2 version của cùng backup → version history hiển thị 2 dòng, hash khác nhau.
- Verify version còn file → PASS; xóa file → MISSING/FAIL rõ ràng.
- Compare 2 version text → hiển thị số dòng khác nhau.
- Tạo alarm, search theo code, filter theo device → đúng kết quả.
- Export CSV mở được, chứa đầy đủ alarm.
- `python -m pytest tests/ -v` pass toàn bộ.

## Risks

- File backup lớn → hash streaming theo chunk, không load toàn bộ vào RAM.
- Text diff file lớn → giới hạn số dòng đọc (ví dụ 2000 dòng đầu) và ghi rõ giới hạn.
- Đường dẫn file người dùng → chỉ copy vào storage nội bộ, không tham chiếu path gốc sau import.
