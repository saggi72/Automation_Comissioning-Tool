# Progress: M03 — Network Diagnostic

Stage: security

## Documents
- Spec: r1, approved yes, sha ae20a6f6
- Plan: r1, approved yes, sha 945b345f

## Checklist
9/9 done
- [x] 1. Dependency psutil (fallback stdlib nếu bị chặn). Files: `requirements.txt`.
- [x] 2. Domain: PingResult, PortCheckResult, NetworkInterfaceInfo; AdapterCapability, ProtocolAdapter ABC, AdapterRegistry. Files: `afet/domain/network.py`, `afet/domain/adapters.py`. Test: unit.
- [x] 3. Logging: comm.log channel. Files: `afet/infrastructure/logging/setup.py`. Test: unit.
- [x] 4. Infrastructure network: ping (subprocess, validate host), ports (socket), interfaces (psutil/fallback). Files: `afet/infrastructure/network/*.py`. Test: unit parser + integration.
- [x] 5. NetworkService: interfaces, ping, ping_series, check_port, adapters; comm logging. Files: `afet/application/network_service.py`. Test: integration.
- [x] 6. UI: NetworkPage 4 tab + PingWorker QThread; wire main window + app bootstrap. Files: `afet/ui/pages/network.py`, `main_window.py`, `app.py`. Test: UI smoke.
- [x] 7. Tests: unit + integration + UI. Files: `tests/`.
- [x] 8. Full test run + app smoke. Test: `python -m pytest tests/ -v`.
- [x] 9. Docs update. Files: `docs/PROJECT_STATUS.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `NEXT_STEPS.md`.

## Last test
Verdict: pass
- `.venv/Scripts/pip.exe install psutil` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -10` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && AFET_DATA_DIR="C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/afet_m03_smoke" QT_QPA_PLA…` → exit 0
- `git status --short | head -50` → exit 0
- `cat requirements.txt 2>/dev/null; ls tests tests/unit tests/integration tests/ui 2>/dev/null` → exit 0
- `python -c "import psutil; print(psutil.__version__)" 2>&1; python --version` → exit 0
- `ls pyproject.toml setup.py setup.cfg 2>/dev/null; grep -rn "psutil" --include="*.txt" --include="*.toml" --include="*.cfg" --include="*.md" . 2>/dev/null | grep -v ".vitacode" | head -20` → exit 0
- `.venv/Scripts/python.exe -c "import psutil; print('psutil', psutil.__version__)" 2>&1; .venv/Scripts/python.exe --version` → exit 0
- `.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -15` → exit 0
- `.venv/Scripts/python.exe -c "
import logging, io
from afet.application.network_service import NetworkService

stream = io.StringIO()
h = logging.StreamHandler(stream)
logger = logging.getLogger('afet.…` → exit 0
- `ping -n 1 -w 1000 127.0.0.1 2>&1 | head -10; echo "---"; chcp 2>/dev/null` → exit 127
- `.venv/Scripts/python.exe "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/qthread_close_test.py" 2>&1; echo "EXIT CODE: $?"` → exit 0
- `PYTHONPATH="C:/Users/sangnm5/PycharmProjects/MasterTool" .venv/Scripts/python.exe "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/qthread_…` → exit 0
- `PYTHONPATH="C:/Users/sangnm5/PycharmProjects/MasterTool" .venv/Scripts/python.exe "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/qthread_…` → exit 0
- `cat afet/domain/__init__.py afet/application/__init__.py afet/infrastructure/network/__init__.py; echo "=== CHANGELOG head ==="; head -30 docs/CHANGELOG.md; echo "=== TEST_REPORT head ==="; head -40 d…` → exit 0
- `.venv/Scripts/python.exe -c "
from afet.infrastructure.network.adapters import validate_host, parse_ping_rtt
cases = ['::1', 'fe80::1%eth0', 'host.', 'host..name', '-n', 'a', 'UPPER.case', 'host_under…` → exit 0
- `cat afet/ui/pages/__init__.py; echo "=== config ==="; cat afet/config.py; echo "=== PROJECT_STATUS M03 ==="; grep -n "M03" -A 30 docs/PROJECT_STATUS.md | head -45` → exit 0
- `.venv/Scripts/python.exe -m pytest tests/ --collect-only -q 2>&1 | tail -5; echo "---"; .venv/Scripts/python.exe -m pytest tests/unit -q 2>&1 | tail -2; .venv/Scripts/python.exe -m pytest tests/integr…` → exit 0
- `sed -n '93,140p' docs/PROJECT_STATUS.md` → exit 0
- `.venv/Scripts/python.exe -c "
import logging, io
from afet.application.network_service import NetworkService
from afet.infrastructure.network import adapters as net

# Verify ping_series aggregation m…` → exit 0
- `.venv/Scripts/python.exe -c "
# Check subprocess text=True decode failure mode with non-UTF8 bytes
import subprocess, sys
try:
    r = subprocess.run([sys.executable, '-c', 'import sys; sys.stdout.buf…` → exit 0
- `grep -n "QFrame" afet/ui/pages/network.py; echo "---"; grep -n "logger" afet/infrastructure/network/adapters.py; echo "---"; grep -rn "psutil" requirements.txt; echo "---"; .venv/Scripts/python.exe -c…` → exit 0
- `.venv/Scripts/python.exe -c "
import subprocess, sys
code = 'import sys; sys.stdout.buffer.write(b\"th\\x81i gian=1ms\"); sys.stdout.buffer.flush()'
try:
    r = subprocess.run([sys.executable, '-c', …` → exit 0
- `.venv/Scripts/python.exe -c "
import subprocess, sys
child = r'C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/badbytes_child.py'
try:
    …` → exit 0
- `.venv/Scripts/python.exe -c "
# Check ping_once with a hostname that resolves slowly / invalid port types
from afet.infrastructure.network.adapters import ping_once
r = ping_once('127.0.0.1', timeout_…` → exit 0
- `grep -n "def refresh" afet/ui/pages/*.py; echo "---"; .venv/Scripts/python.exe -c "
from afet.infrastructure.network.adapters import check_tcp_port
try:
    r = check_tcp_port('127.0.0.1', 80, timeout…` → exit 0
- `grep -n "purple\|orange\|green\|red\|text_dim\|text\b" afet/ui/theme/theme.py | head -20; echo "---"; grep -n "class PALETTE" -A 25 afet/ui/theme/theme.py` → exit 1
- `git diff --stat HEAD 2>/dev/null | tail -5; git status --short | grep -E "network|adapters|logging|app.py|main_window|conftest|test_" | head -20` → exit 0
- `grep -n "field" afet/domain/adapters.py; echo "---"; grep -n "QFrame" afet/ui/pages/network.py; echo "---"; grep -n "logger" afet/infrastructure/network/adapters.py; echo "---"; grep -c "def test_" te…` → exit 0
- `.venv/Scripts/python.exe -c "
# Verify the real-app close path: window destroyed while worker runs
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import logging, sys
from PyQt6.QtWidg…` → exit 0
- `PYTHONPATH="C:/Users/sangnm5/PycharmProjects/MasterTool" .venv/Scripts/python.exe "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/app_smok…` → exit 0
- `PYTHONPATH="C:/Users/sangnm5/PycharmProjects/MasterTool" .venv/Scripts/python.exe "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/app_smok…` → exit 0
- `cat "C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/afet_data/logs/comm.log" 2>/dev/null | head -5` → exit 0
- `git status --short | wc -l; git diff --stat 2>/dev/null | tail -2` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -8` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && AFET_DATA_DIR="C:/Users/sangnm5/AppData/Local/Temp/vitacode/user-default/sessions/ses_d7b3e1513ffeAzPYDtr433NnVy/scratchpad/afet_m03_close" QT_QPA_PLA…` → exit 0
- `cd /c/Users/sangnm5/PycharmProjects/MasterTool && .venv/Scripts/python.exe -m pytest tests/unit -q 2>&1 | tail -1 && .venv/Scripts/python.exe -m pytest tests/integration -q 2>&1 | tail -1 && .venv/Scr…` → exit 0

## Last review
Verdict: pass
Child session: ses_d78ec381cffedzSNhQxf2nWh7m

Code returns: 0/3

## Out-of-process changes
- afet\domain\network.py
- afet\infrastructure\network\adapters.py
- afet\domain\adapters.py
- afet\infrastructure\network\__init__.py
- afet\application\network_service.py
- afet\infrastructure\logging\setup.py
- afet\ui\pages\network.py
- afet\ui\main_window.py
- afet\app.py
- tests\ui\test_main_window.py
- tests\unit\test_network.py
- tests\integration\test_network_service.py
- tests\conftest.py
- tests\unit\test_config_logging.py
- docs\TEST_REPORT.md
- docs\CHANGELOG.md
- docs\PROJECT_STATUS.md
- docs\NEXT_STEPS.md
- requirements.txt

## Security
None

## Next
Ask the user to run /security-review
