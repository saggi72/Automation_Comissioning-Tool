# M04 — Backup & Troubleshooting - Plan

## Steps

- [x] 1. Config: `backups_dir` trong AppPaths. Files: `afet/config.py`. Test: unit.
- [x] 2. Domain: BackupCategory, AlarmSeverity enums; Backup, BackupVersion, Alarm, TroubleshootingRecord entities; validate_backup, validate_alarm. Files: `afet/domain/enums.py`, `entities.py`, `validation.py`. Test: unit.
- [x] 3. DB: 4 models + migration 0004. Files: `afet/infrastructure/db/models.py`, `migrations/versions/0004_backup_troubleshooting.py`. Test: init_database applies.
- [x] 4. Repositories: BackupRepository, BackupVersionRepository, AlarmRepository, TroubleshootingRecordRepository. Files: `repositories.py`. Test: integration.
- [x] 5. BackupService: create, import_version (copy + SHA-256 streaming), verify, compare, restore_checklist, delete cascade. Files: `afet/application/backup_service.py`. Test: integration.
- [x] 6. TroubleshootingService: CRUD, search/filter, records, export CSV. Files: `afet/application/troubleshooting_service.py`. Test: integration.
- [x] 7. UI: BackupPage + dialogs; TroubleshootingPage + dialogs; wire main window + app bootstrap. Files: `afet/ui/pages/backup.py`, `afet/ui/pages/troubleshooting.py`, `afet/ui/dialogs/backup_dialogs.py`, `afet/ui/dialogs/alarm_dialogs.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [x] 8. Tests: unit + integration + UI. Files: `tests/`.
- [x] 9. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 10. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -v` — all pass.
- App boots offscreen, exit code 0.
- Import 2 versions, verify, compare, restore checklist via service; alarm CRUD + export via service.
