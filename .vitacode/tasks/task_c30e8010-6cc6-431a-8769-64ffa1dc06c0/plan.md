# M06 — FAT/SAT & Report - Plan

## Steps

- [x] 1. Domain: ChecklistType/ChecklistStatus/ChecklistItemStatus enums; Checklist, ChecklistItem entities; validate_checklist, validate_checklist_item. Files: `afet/domain/enums.py`, `entities.py`, `validation.py`. Test: unit.
- [x] 2. DB: ChecklistModel, ChecklistItemModel + migration 0006. Files: `afet/infrastructure/db/models.py`, `migrations/versions/0006_checklists.py`. Test: init_database applies.
- [x] 3. Repositories: ChecklistRepository (search type/machine), ChecklistItemRepository (list_for_checklist). Files: `repositories.py`. Test: integration.
- [x] 4. ChecklistService: templates, create, add_item, set_item_result (evidence/waive rules), sign_off, summary, delete cascade. Files: `afet/application/checklist_service.py`. Test: integration.
- [x] 5. ReportService: ReportData/ReportSection; 8 report builders; renderers HTML/CSV/Excel/PDF. Files: `afet/application/report_service.py`. Test: integration.
- [x] 6. UI: ChecklistPage + dialogs; ReportsPage; wire main window + app bootstrap. Files: `afet/ui/pages/checklist.py`, `afet/ui/pages/reports.py`, `afet/ui/dialogs/checklist_dialogs.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [x] 7. Tests: unit + integration + UI. Files: `tests/`.
- [x] 8. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 9. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -v` — all pass.
- App boots offscreen, exit code 0.
- Checklist flow: create → set results → sign-off; evidence rule enforced.
- Reports: generate HTML/CSV/Excel (+PDF if reportlab) from real DB data.
