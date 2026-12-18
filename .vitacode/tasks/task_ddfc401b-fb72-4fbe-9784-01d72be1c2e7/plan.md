# M07 — Integration & Release - Plan

## Steps

- [x] 1. Version bump 1.0.0. Files: `afet/__init__.py`. Test: unit import.
- [x] 2. Icon generator script (Pillow). Files: `scripts/make_icon.py`, output `assets/afet.ico`. Test: run script, file exists.
- [x] 3. PyInstaller spec + build script. Files: `afet.spec`, `scripts/build.ps1`. Test: build (nếu khả dụng).
- [x] 4. User guide. Files: `docs/USER_GUIDE.md`.
- [x] 5. Release checklist. Files: `docs/RELEASE_CHECKLIST.md`.
- [x] 6. README update (install/run/build/test). Files: `README.md`.
- [x] 7. Full test run + app smoke + build attempt. Test: `python -m pytest tests/ -q`, offscreen smoke, `pyinstaller afet.spec`.
- [x] 8. Docs update (PROJECT_STATUS, CHANGELOG, TEST_REPORT, NEXT_STEPS). Files: `docs/`.

## Test plan

- `python -m pytest tests/ -q` — all pass.
- `python scripts/make_icon.py` — icon created.
- App boots offscreen, exit code 0.
- PyInstaller build → `dist/AFET/AFET.exe` exists and starts (or NOT_VERIFIED with reason).
