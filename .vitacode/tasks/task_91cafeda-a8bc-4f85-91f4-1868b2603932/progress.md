# Progress: M04 — Backup & Troubleshooting

Stage: security

## Documents
- Spec: r1, approved yes, sha 112cc4ff
- Plan: r1, approved yes, sha b4dedf2e

## Checklist
10/10 done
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

## Last test
Verdict: pass
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -15` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -5` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && AFET_DATA_DIR="C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/afet_m04_smoke" QT_QPA_PLA…` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/unit -q 2>&1 | tail -1 && .venv/Scripts/python.exe -m pytest tests/integration -q 2>&1 | tail -1 && .venv/Scr…` → exit 0
- `git status --short && git log --oneline -5 2>/dev/null | head -5` → exit 0
- `grep -c "def test_" tests/unit/*.py tests/integration/*.py tests/ui/*.py 2>/dev/null` → exit 0
- `grep -rn "html.escape\|escape(" afet/ui/pages/troubleshooting.py afet/ui/dialogs/alarm_dialogs.py 2>/dev/null; grep -n "setHtml" afet/ui/pages/troubleshooting.py` → exit 0
- `grep -n "M04\|Backup\|Troubleshooting" docs/PROJECT_STATUS.md docs/CHANGELOG.md docs/TEST_REPORT.md docs/NEXT_STEPS.md 2>/dev/null | head -40` → exit 0
- `grep -n "def test_" tests/unit/test_network.py | head -20` → exit 0
- `grep -n "DateTime" afet/infrastructure/db/migrations/versions/0002_io_commissioning.py afet/infrastructure/db/migrations/versions/0003_io_tag_unique.py` → exit 0
- `grep -rn "backups_dir" afet/ tests/ | head -10` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -8` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && AFET_DATA_DIR="C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/afet_m04_smoke2" QT_QPA_PL…` → exit 0

## Last review
Verdict: pass
Child session: ses_d78aca73cffecUq8BGNfOWwWfi

Code returns: 0/3

## Out-of-process changes
- afet\config.py
- afet\domain\enums.py
- afet\domain\entities.py
- afet\domain\validation.py
- afet\infrastructure\db\migrations\versions\0004_backup_troubleshooting.py
- afet\infrastructure\db\models.py
- afet\infrastructure\db\repositories.py
- afet\application\backup_service.py
- afet\application\troubleshooting_service.py
- afet\ui\dialogs\alarm_dialogs.py
- afet\ui\dialogs\backup_dialogs.py
- afet\ui\pages\backup.py
- afet\ui\pages\troubleshooting.py
- afet\ui\main_window.py
- afet\app.py
- tests\integration\test_backup_service.py
- tests\ui\test_main_window.py
- tests\integration\test_troubleshooting_service.py
- docs\CHANGELOG.md
- docs\TEST_REPORT.md
- docs\PROJECT_STATUS.md
- docs\NEXT_STEPS.md
- afet\infrastructure\db\migrations\versions\0005_backup_version_unique.py

## Security
None

## Next
Ask the user to run /security-review
