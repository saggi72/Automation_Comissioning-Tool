# M05 — Electrical & Motion Utilities - Plan

## Steps

- [x] 1. Domain: CalcResult, CalcInput, CalcDef. Files: `afet/domain/calculations.py`. Test: unit.
- [x] 2. Electrical calcs: 11 phép tính + ELECTRICAL_CALCULATORS. Files: `afet/application/electrical_calcs.py`. Test: unit với giá trị tính tay.
- [x] 3. Motion calcs: 9 phép tính + MotionProfile + MOTION_CALCULATORS. Files: `afet/application/motion_calcs.py`. Test: unit.
- [x] 4. UI widget: CalculatorPanel (form động) + MotionProfileChart (QPainter). Files: `afet/ui/widgets/calculator.py`. Test: UI smoke.
- [x] 5. Pages: ElectricalPage (calculators + signal reference tab) + MotionPage (calculators + profile chart). Files: `afet/ui/pages/electrical.py`, `afet/ui/pages/motion.py`. Test: UI smoke.
- [x] 6. Wire main window (bỏ placeholder Electrical/Motion). Files: `afet/ui/main_window.py`.
- [x] 7. Tests: unit electrical + motion + UI smoke. Files: `tests/unit/test_electrical_calcs.py`, `tests/unit/test_motion_calcs.py`, `tests/ui/test_main_window.py`.
- [x] 8. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 9. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -v` — all pass.
- App boots offscreen, exit code 0.
- Ohm's Law V=24/R=100 → 0.24 A; cable drop → 7.0 V; 4–20 mA 12 mA → 50%; motion profile trapezoidal/triangular đúng.
