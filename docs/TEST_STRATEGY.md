# AFET — Test Strategy

## 1. Test pyramid

| Tầng | Công cụ | Phạm vi |
|---|---|---|
| Unit | pytest | Domain entities, validation, application services (mock repositories) |
| Integration | pytest + SQLite tạm | Repositories, migrations, transaction |
| UI smoke | pytest-qt | Khởi tạo widget, luồng CRUD cơ bản |
| Hardware | Thủ công | NOT_VERIFIED cho đến khi có thiết bị thật |

## 2. Quy ước

- Test đặt trong `tests/unit/` và `tests/integration/`.
- Không dùng mock để tuyên bố phần cứng thật hoạt động.
- Mỗi bug fix phải có regression test.
- Test phải độc lập, không phụ thuộc thứ tự chạy.

## 3. Lệnh chạy

```bash
python -m pytest tests/ -v
```

## 4. Quality Gate mỗi milestone

- Toàn bộ test pass.
- Không có lỗi import/syntax.
- UI smoke test pass.
- Không làm hỏng chức năng cũ (regression).
- Báo cáo test được cập nhật (`docs/TEST_REPORT.md`).
