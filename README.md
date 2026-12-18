# AFET — Automation Field Engineer Toolkit

Bộ công cụ desktop hỗ trợ kỹ sư tự động hóa trong commissioning, kiểm tra I/O, chẩn đoán mạng công nghiệp, quản lý thiết bị, troubleshooting, tính toán kỹ thuật, checklist FAT/SAT và báo cáo.

AFET là công cụ hỗ trợ — không thay thế phần mềm chính hãng của nhà sản xuất (TIA Portal, Sysmac Studio, GX Works, TwinCAT, Studio 5000, ...). Baseline hoạt động **read-only, offline-first**: không điều khiển thiết bị thật, không upload dữ liệu nhà máy lên Internet.

## Trạng thái

**v1.0.0 — baseline hoàn chỉnh M00–M07.** 14 khu vực UI, 7 services, 234 tests pass. Xem `docs/PROJECT_STATUS.md`.

## Yêu cầu

- Windows 10/11
- Python 3.12+ (khi chạy từ source)

## Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy ứng dụng

```bash
python main.py
```

Dữ liệu lưu tại `%LOCALAPPDATA%\AFET\` (override bằng `AFET_DATA_DIR`).

## Chạy test

```bash
python -m pytest tests/ -v
```

## Build bản phát hành

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build.ps1
```

Output: `dist\AFET\AFET.exe` (one-folder). Icon sinh tự động bởi `scripts/make_icon.py`.

## Tài liệu

- `docs/USER_GUIDE.md` — hướng dẫn sử dụng từng module
- `docs/ARCHITECTURE.md` — kiến trúc hệ thống
- `docs/ROADMAP.md` — lộ trình phát triển
- `docs/PROJECT_STATUS.md` — trạng thái hiện tại
- `docs/TEST_STRATEGY.md` — chiến lược kiểm thử
- `docs/TEST_REPORT.md` — kết quả kiểm thử
- `docs/RELEASE_CHECKLIST.md` — quy trình phát hành
- `docs/TECHNICAL_DEBT.md` — nợ kỹ thuật
- `docs/CHANGELOG.md` — lịch sử thay đổi
