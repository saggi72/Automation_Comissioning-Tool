# M07 — Integration & Release

## Goal

Đóng gói AFET thành ứng dụng Windows có thể phân phối (PyInstaller), hoàn thiện tài liệu người dùng và release checklist, kiểm tra tích hợp toàn bộ M01–M06 lần cuối — sẵn sàng cho security review và phát hành baseline.

## Current state

M01–M06 hoàn tất: 7 services, 14 khu vực UI, SQLite + Alembic (migration 0001–0006), 234 tests pass. Chưa có packaging, chưa có user guide, chưa có release checklist.

## Scope

**In scope:**
- PyInstaller spec + build script (one-folder), icon ứng dụng (sinh bằng Pillow), version info.
- `docs/USER_GUIDE.md` — hướng dẫn sử dụng từng module.
- `docs/RELEASE_CHECKLIST.md` — quy trình phát hành.
- README cập nhật: build + chạy.
- Version bump `1.0.0` (baseline release).
- Kiểm tra tích hợp: full test run, app smoke, build thử (nếu PyInstaller cài được).

**Out of scope:**
- Code signing, installer MSI/Inno Setup (ghi vào release checklist như bước tương lai).
- Auto-update.

## Requirements

1. `pyinstaller afet.spec` tạo được thư mục `dist/AFET/` chạy được (nếu PyInstaller khả dụng; nếu proxy chặn → ghi NOT_VERIFIED rõ ràng).
2. Icon `.ico` được sinh tự động bằng script (không phụ thuộc file nhị phân bên ngoài).
3. User guide bao phủ 14 khu vực UI + quy trình làm việc điển hình.
4. Release checklist có các bước: test, build, smoke, security review, ký số (tương lai).
5. README có hướng dẫn cài đặt, chạy, build, test.
6. Full test suite pass; app khởi chạy exit 0.

## Acceptance criteria

- `python -m pytest tests/ -q` pass toàn bộ.
- `python scripts/make_icon.py` sinh `assets/afet.ico`.
- Build PyInstaller thành công hoặc được ghi NOT_VERIFIED với lý do rõ ràng.
- `dist/AFET/AFET.exe` khởi chạy (nếu build thành công).
- Docs đầy đủ và nhất quán.

## Risks

- PyInstaller có thể bị proxy chặn → ghi NOT_VERIFIED, giữ spec + script sẵn sàng.
- Build one-folder nặng (~200 MB do PyQt6) → chấp nhận cho desktop tool.
