# M05 — Electrical & Motion Utilities

## Goal

Xây dựng thư viện tính toán điện và motion có unit test đầy đủ, kèm UI calculator: mỗi phép tính có input, unit, formula, result, engineering note, validation và warning khi vượt giới hạn — công cụ tra cứu nhanh tại hiện trường, không thay thế kết luận thiết kế an toàn.

## Current state

M01–M04 hoàn tất: layered architecture, SQLite + Alembic (migration 0001–0005), 134 tests pass. Electrical và Motion là placeholder NOT_IMPLEMENTED.

## Scope

**In scope:**
- Domain: `CalcResult` (value/unit/formula/note/warnings/errors), `CalcInput`, `CalcDef`.
- Electrical calcs: Ohm's Law, Voltage Divider, Power, Cable Voltage Drop (1-phase/3-phase, Cu/Al), Power Supply Sizing, Fuse Selection Reference, Relay Coil, RC Time Constant, Analog Signal Scaling, 4–20 mA Converter, 0–10 V Converter.
- Motion calcs: RPM ↔ Linear Speed, Gear Ratio, Motor Torque, Acceleration/Deceleration Time, Pulse-to-Distance, Encoder Resolution, Electronic Gear Ratio, Motion Profile (trapezoidal/triangular).
- UI: Electrical page (calculator panel + NPN/PNP & sensor wiring reference tab) + Motion page (calculator panel + motion profile chart vẽ bằng QPainter).
- Tests: unit tests cho mọi công thức với giá trị tính tay + UI smoke.

**Out of scope:**
- Kết luận thiết kế điện an toàn (fuse reference chỉ là tra cứu, có warning bắt buộc).
- Giao tiếp servo/PLC thật.

## Requirements

1. Mỗi phép tính trả về `CalcResult` với value, unit, formula, note, warnings, errors.
2. Validation: chia 0, giá trị âm không hợp lệ, thiếu input → error rõ ràng.
3. Warning khi vượt giới hạn: voltage drop > 5%, 4–20 mA ngoài range, margin < 20%, v.v.
4. Fuse selection là reference only — warning bắt buộc về datasheet/tiêu chuẩn.
5. UI: chọn calculator, nhập input, xem kết quả + formula + note + warning.
6. Motion profile visualization: trapezoidal và triangular, vẽ bằng QPainter.
7. Unit tests cho mọi công thức với giá trị tính tay.
8. Tests pass.

## Acceptance criteria

- Ohm's Law: V=24, R=100 → I=0.24 A.
- Cable drop: L=50 m, I=10 A, A=2.5 mm², Cu, 1-phase → Vd=7.0 V.
- 4–20 mA: 12 mA → 50%.
- Motion profile: distance=100, v=100, a=500 → total 1.2 s; distance=5 → triangular.
- UI pages hiển thị và tính được.
- `python -m pytest tests/ -v` pass toàn bộ.

## Risks

- Công thức sai đơn vị → unit test với giá trị tính tay cho từng hàm.
- UI form động phức tạp → widget generic CalculatorPanel dùng chung cho 2 page.
