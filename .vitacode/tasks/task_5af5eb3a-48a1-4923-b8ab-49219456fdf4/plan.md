# M03 — Network Diagnostic - Plan

## Steps

- [x] 1. Dependency psutil (fallback stdlib nếu bị chặn). Files: `requirements.txt`.
- [x] 2. Domain: PingResult, PortCheckResult, NetworkInterfaceInfo; AdapterCapability, ProtocolAdapter ABC, AdapterRegistry. Files: `afet/domain/network.py`, `afet/domain/adapters.py`. Test: unit.
- [x] 3. Logging: comm.log channel. Files: `afet/infrastructure/logging/setup.py`. Test: unit.
- [x] 4. Infrastructure network: ping (subprocess, validate host), ports (socket), interfaces (psutil/fallback). Files: `afet/infrastructure/network/*.py`. Test: unit parser + integration.
- [x] 5. NetworkService: interfaces, ping, ping_series, check_port, adapters; comm logging. Files: `afet/application/network_service.py`. Test: integration.
- [x] 6. UI: NetworkPage 4 tab + PingWorker QThread; wire main window + app bootstrap. Files: `afet/ui/pages/network.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [x] 7. Tests: unit + integration + UI. Files: `tests/`.
- [x] 8. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 9. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Test plan

- `python -m pytest tests/ -v` — all pass.
- App boots offscreen, exit code 0.
- Port check against a locally opened socket returns open=True; closed port returns open=False.
- Ping localhost returns a result object without exception.
