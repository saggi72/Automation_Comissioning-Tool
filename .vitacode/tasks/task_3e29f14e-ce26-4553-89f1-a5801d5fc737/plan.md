# M01 — Foundation & Project/Machine Manager - Plan

## Steps

- [x] 1. Install dependencies; create `requirements.txt`, `pytest.ini`. Test: `pip install -r requirements.txt` succeeds.
- [x] 2. Config + logging foundation. Files: `afet/config.py`, `afet/infrastructure/logging/setup.py`. Test: unit test for paths + log file creation.
- [x] 3. Database layer: ORM models, engine/session, Alembic migration. Files: `afet/infrastructure/db/models.py`, `session.py`, `migrations/`, `alembic.ini`. Test: `init_database` creates schema on temp DB.
- [x] 4. Domain layer: entities, enums, validation. Files: `afet/domain/*.py`. Test: unit tests.
- [x] 5. Repositories. Files: `afet/infrastructure/db/repositories.py`. Test: integration tests (CRUD, soft delete, search).
- [x] 6. Application services + audit. Files: `afet/application/*.py`. Test: unit/integration tests.
- [x] 7. Run backend tests. Test: `python -m pytest tests/ -v`.
- [x] 8. UI theme + shared widgets + dialogs. Files: `afet/ui/theme/theme.py`, `afet/ui/widgets/*.py`, `afet/ui/dialogs/*.py`. Test: import check.
- [x] 9. UI pages: dashboard, project manager, devices, settings, placeholders. Files: `afet/ui/pages/*.py`. Test: import check.
- [x] 10. Main window + app bootstrap + `main.py`. Files: `afet/ui/main_window.py`, `afet/app.py`, `main.py`. Test: UI smoke test (pytest-qt, offscreen).
- [x] 11. Full test run + docs update (`PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`). Test: `python -m pytest tests/ -v`.

## Test plan

- `python -m pytest tests/ -v` — unit + integration + UI smoke pass.
- `python -c "from afet.infrastructure.db.session import init_database; init_database('scratch/test.db')"` — Alembic migration applies.
- Offscreen UI smoke: MainWindow builds with 14 pages and navigation works.
