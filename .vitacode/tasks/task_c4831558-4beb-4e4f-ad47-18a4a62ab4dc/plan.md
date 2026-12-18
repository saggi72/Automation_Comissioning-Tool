# M08 — Production Analyzer & Knowledge Base - Plan

## Steps

- [ ] 1. Domain: KnowledgeCategory enum; ProductionRecord, DowntimeEvent, KnowledgeDocument entities; validate_production_record, validate_knowledge_document. Files: `afet/domain/enums.py`, `entities.py`, `validation.py`. Test: unit.
- [ ] 2. DB: 3 models + migration 0007. Files: `afet/infrastructure/db/models.py`, `migrations/versions/0007_production_knowledge.py`. Test: init_database applies.
- [ ] 3. Repositories: ProductionRecordRepository, DowntimeEventRepository, KnowledgeDocumentRepository (search). Files: `repositories.py`. Test: integration.
- [ ] 4. ProductionService: import CSV/Excel, oee_summary, uph, mtbf_mttr, downtime_pareto, cycle_time_distribution, trend. Files: `afet/application/production_service.py`. Test: unit + integration.
- [ ] 5. KnowledgeService: CRUD, attach, search. Files: `afet/application/knowledge_service.py`. Test: integration.
- [ ] 6. Sample CSV. Files: `samples/production_sample.csv`.
- [ ] 7. UI: ProductionPage (stat cards + 3 charts) + KnowledgePage (search/table/detail) + dialogs; wire main window + app bootstrap. Files: `afet/ui/pages/production.py`, `afet/ui/pages/knowledge.py`, `afet/ui/dialogs/knowledge_dialogs.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [ ] 8. Tests: unit + integration + UI. Files: `tests/`.
- [ ] 9. Full test run + app smoke. Test: `python -m pytest tests/ -q`.
- [ ] 10. Docs update + commit. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -q` — all pass.
- App boots offscreen, exit code 0.
- OEE hand-computed: planned=480, run=400, units=1000, good=950, ideal=20s → A=0.833, P=0.833, Q=0.95, OEE=0.659.
- Knowledge search by tag works.
