# AFET — Release Checklist

Quy trình phát hành cho từng phiên bản AFET. Đánh dấu PASS/FAIL/NOT_VERIFIED cho từng bước — không bỏ qua bước nào mà không ghi lý do (WAIVED).

## 1. Chuẩn bị

- [ ] Version bump trong `afet/__init__.py` (`__version__`) và `scripts/installer.iss` (`AppVersion`).
- [ ] Cập nhật `docs/CHANGELOG.md` với mọi thay đổi.
- [ ] Cập nhật `docs/PROJECT_STATUS.md` và `docs/TEST_REPORT.md`.
- [ ] Kiểm tra `requirements.txt` đầy đủ (không thiếu dependency nào đã dùng).

## 2. Kiểm thử

- [ ] `ruff check afet tests scripts` — All checks passed.
- [ ] `python -m pytest tests/ -q` — toàn bộ PASS.
- [ ] `pip-audit -r requirements.txt` — không có lỗ hổng đã biết.
- [ ] App smoke: `python main.py` mở main window, điều hướng đủ 14 khu vực.
- [ ] Tạo dữ liệu mẫu → restart → dữ liệu persist.
- [ ] Import I/O CSV mẫu → record test → export.
- [ ] Tạo checklist → điền kết quả → sign-off.
- [ ] Xuất báo cáo HTML/CSV/Excel/PDF.
- [ ] Verify backup PASS; xóa file → MISSING.
- [ ] Modbus TCP adapter đọc được từ simulator; MQTT nhận message từ broker.

## 3. Build

- [ ] `python scripts/make_icon.py` — icon sinh thành công.
- [ ] `powershell -ExecutionPolicy Bypass -File scripts/build.ps1` — build thành công.
- [ ] `dist/AFET/AFET.exe` khởi chạy được trên máy sạch (không có Python).
- [ ] Kiểm tra `dist/AFET/` chứa migrations + qtawesome data.

## 4. Installer (TD-010)

- [ ] Cài Inno Setup 6+.
- [ ] `iscc scripts/installer.iss` — tạo `dist/installer/AFET-<version>-setup.exe`.
- [ ] Cài thử installer trên máy sạch → chạy app từ Start Menu.
- [ ] Uninstall → kiểm tra dữ liệu người dùng trong `%LOCALAPPDATA%\AFET` **không bị xóa**.

## 5. Code signing (chuẩn bị — TD-010)

- [ ] Có chứng chỉ code signing (PFX) do doanh nghiệp cấp.
- [ ] Ký executable: `signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /f <cert.pfx> /p <password> dist/AFET/AFET.exe`
- [ ] Ký installer: cùng lệnh trên `dist/installer/AFET-<version>-setup.exe`.
- [ ] Verify chữ ký: `signtool verify /pa /v <file>`.
- [ ] Bật `SignTool=signtool` trong `scripts/installer.iss` sau khi cấu hình.

## 6. Security Review

- [ ] Chạy `/security-review` (hoặc `@security-review`) trên scope phát hành.
- [ ] Không có Critical/Important chưa xử lý.
- [ ] Kiểm tra: không log password/token; không hardcode đường dẫn cá nhân; input validation; formula injection sanitize; HTML escape.

## 7. Phát hành

- [ ] Commit + tag (`git tag v1.1.0`).
- [ ] Push tag → GitHub Actions release workflow tự động build + publish artifact.
- [ ] Hoặc đóng gói thủ công `dist/AFET/` thành ZIP / installer.
- [ ] Ghi release notes từ CHANGELOG.
- [ ] Lưu trữ bản build + hash SHA-256 của file phát hành.

## 8. Update architecture (TD-010)

AFET **không có auto-update âm thầm**. Quy trình cập nhật:

1. Người dùng tải bản mới từ GitHub Releases (thủ công, có chủ đích).
2. Cài đè bằng installer (giữ nguyên dữ liệu trong `%LOCALAPPDATA%\AFET`).
3. Database migration tự động chạy khi khởi động (Alembic).
4. Rollback: cài lại bản cũ; dữ liệu tương thích ngược (migrations chỉ thêm, không xóa cột).

Không triển khai cơ chế tự thay file ứng dụng mà không có xác nhận của người dùng.

## Trạng thái phát hành hiện tại

| Bước | Trạng thái | Ghi chú |
|---|---|---|
| Tests | PASS | 286/286 |
| Static checks | PASS | ruff All checks passed |
| Dependency audit | PASS | pip-audit: no known vulnerabilities |
| App smoke | PASS | exit 0, offscreen |
| Build PyInstaller | PASS | dist/AFET/AFET.exe — chạy ổn định, migrations 0001→0007 OK |
| CI/CD | PASS (config) | GitHub Actions CI + Release workflows; runtime NOT_VERIFIED |
| Installer script | PASS | `scripts/installer.iss` — build verified: `dist/installer/AFET-1.1.0-setup.exe` (47 MB) |
| Code signing | NOT_APPLICABLE | Chưa có chứng chỉ doanh nghiệp |
| Security audit thủ công | PASS | `docs/SECURITY_REVIEW.md` — 0 Critical/High |
| Security Review (ANBM chính thức) | NOT_VERIFIED | Cần chạy /security-review trong môi trường có Sandbox |
| Real hardware validation (protocols) | NOT_VERIFIED | Modbus/MQTT chỉ test với simulator |
