# AFET — Release Checklist

Quy trình phát hành cho từng phiên bản AFET. Đánh dấu PASS/FAIL/NOT_VERIFIED cho từng bước — không bỏ qua bước nào mà không ghi lý do (WAIVED).

## 1. Chuẩn bị

- [ ] Version bump trong `afet/__init__.py` (`__version__`).
- [ ] Cập nhật `docs/CHANGELOG.md` với mọi thay đổi.
- [ ] Cập nhật `docs/PROJECT_STATUS.md` và `docs/TEST_REPORT.md`.
- [ ] Kiểm tra `requirements.txt` đầy đủ (không thiếu dependency nào đã dùng).

## 2. Kiểm thử

- [ ] `python -m pytest tests/ -q` — toàn bộ PASS.
- [ ] App smoke: `python main.py` mở main window, điều hướng đủ 14 khu vực.
- [ ] Tạo dữ liệu mẫu → restart → dữ liệu persist.
- [ ] Import I/O CSV mẫu → record test → export.
- [ ] Tạo checklist → điền kết quả → sign-off.
- [ ] Xuất báo cáo HTML/CSV/Excel/PDF.
- [ ] Verify backup PASS; xóa file → MISSING.

## 3. Build

- [ ] `python scripts/make_icon.py` — icon sinh thành công.
- [ ] `powershell -ExecutionPolicy Bypass -File scripts/build.ps1` — build thành công.
- [ ] `dist/AFET/AFET.exe` khởi chạy được trên máy sạch (không có Python).
- [ ] Kiểm tra `dist/AFET/` chứa migrations + qtawesome data.

## 4. Security Review

- [ ] Chạy `/security-review` (hoặc `@security-review`) trên scope phát hành.
- [ ] Không có Critical/Important chưa xử lý.
- [ ] Kiểm tra: không log password/token; không hardcode đường dẫn cá nhân; input validation; formula injection sanitize; HTML escape.

## 5. Phát hành

- [ ] Commit + tag (`git tag v1.0.0`).
- [ ] Đóng gói `dist/AFET/` thành ZIP (hoặc installer — xem mục tương lai).
- [ ] Ghi release notes từ CHANGELOG.
- [ ] Lưu trữ bản build + hash SHA-256 của file phát hành.

## 6. Tương lai (chưa làm trong baseline)

- [ ] Code signing (chứng chỉ doanh nghiệp).
- [ ] Installer MSI/Inno Setup.
- [ ] Auto-update channel.
- [ ] CI/CD tự động hóa build + test.

## Trạng thái phát hành hiện tại

| Bước | Trạng thái | Ghi chú |
|---|---|---|
| Tests | PASS | 236/236 (sau fix bảo mật) |
| App smoke | PASS | exit 0, offscreen |
| Build PyInstaller | PASS | dist/AFET/AFET.exe — chạy ổn định, migrations 0001→0006 OK |
| Commit baseline | PASS | `094a0e4` — 123 files, 15.269 dòng |
| Tag v1.0.0 | PASS | Tag local trên master |
| Security audit thủ công | PASS | `docs/SECURITY_AUDIT.md` — 0 Critical/High, 2 Minor đã sửa (`3e35b13`) |
| Security Review (ANBM chính thức) | NOT_VERIFIED | Cần chạy /security-review trong môi trường có Sandbox |
| Code signing | NOT_APPLICABLE | Baseline chưa ký số |
