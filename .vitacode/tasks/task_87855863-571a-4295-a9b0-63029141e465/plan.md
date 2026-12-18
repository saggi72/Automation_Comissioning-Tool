# M02 — I/O Commissioning Manager - Plan

## Steps

- [x] 1. Dependency openpyxl (fallback CSV-only nếu bị chặn). Files: `requirements.txt`.
- [x] 2. Domain: IoType, IoTestStatus enums; IoPoint, IoTestResult entities; validate_io_point. Files: `afet/domain/enums.py`, `entities.py`, `validation.py`. Test: unit tests.
- [x] 3. DB: IoPointModel, IoTestResultModel + migration 0002. Files: `afet/infrastructure/db/models.py`, `migrations/versions/0002_io_commissioning.py`. Test: init_database applies.
- [x] 4. Repositories: IoPointRepository (search/filter/get_by_tag), IoTestResultRepository, DeviceRepository.get_by_device_id. Files: `repositories.py`. Test: integration.
- [x] 5. IoService: import CSV/Excel, record_test, export, filters, summary, audit. Files: `afet/application/io_service.py`. Test: integration.
- [x] 6. ProjectService.list_station_paths cho station selector. Files: `project_service.py`.
- [x] 7. Sample CSV. Files: `samples/io_list_sample.csv`.
- [x] 8. UI: CommissioningPage + RecordTestDialog; wire main window + app bootstrap. Files: `afet/ui/pages/commissioning.py`, `afet/ui/dialogs/io_test_dialog.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [x] 9. Tests: integration + UI. Files: `tests/`.
- [x] 10. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 11. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -v` — all pass.
- App boots offscreen, exit code 0.
- Import sample CSV via service; record test; export; verify file contents.
