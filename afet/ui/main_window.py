"""AFET main window: top navigation, project explorer, workspace, log viewer."""

from __future__ import annotations

import logging

import qtawesome as qta
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDockWidget,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet import __version__
from afet.application.backup_service import BackupService
from afet.application.checklist_service import ChecklistService
from afet.application.io_service import IoService
from afet.application.knowledge_service import KnowledgeService
from afet.application.network_service import NetworkService
from afet.application.production_service import ProductionService
from afet.application.project_service import ProjectService
from afet.application.report_service import ReportService
from afet.application.troubleshooting_service import TroubleshootingService
from afet.config import AppPaths
from afet.ui.pages.backup import BackupPage
from afet.ui.pages.checklist import ChecklistPage
from afet.ui.pages.commissioning import CommissioningPage
from afet.ui.pages.dashboard import DashboardPage
from afet.ui.pages.devices import DevicesPage
from afet.ui.pages.electrical import ElectricalPage
from afet.ui.pages.knowledge import KnowledgePage
from afet.ui.pages.motion import MotionPage
from afet.ui.pages.network import NetworkPage
from afet.ui.pages.production import ProductionPage
from afet.ui.pages.project_manager import ProjectManagerPage
from afet.ui.pages.reports import ReportsPage
from afet.ui.pages.settings import SettingsPage
from afet.ui.pages.troubleshooting import TroubleshootingPage
from afet.ui.theme.theme import PALETTE

logger = logging.getLogger(__name__)

NAV_ITEMS = [
    ("Home", "fa5s.home"),
    ("Project", "fa5s.sitemap"),
    ("Commissioning", "fa5s.tasks"),
    ("Network", "fa5s.network-wired"),
    ("Devices", "fa5s.microchip"),
    ("Backup", "fa5s.database"),
    ("Troubleshooting", "fa5s.tools"),
    ("Electrical", "fa5s.bolt"),
    ("Motion", "fa5s.cog"),
    ("Production", "fa5s.chart-line"),
    ("Checklist", "fa5s.clipboard-check"),
    ("Reports", "fa5s.file-alt"),
    ("Knowledge Base", "fa5s.book"),
    ("Settings", "fa5s.cog"),
]


class LogViewerDock(QDockWidget):
    """Dockable log viewer fed by a logging handler."""

    def __init__(self, parent=None):
        super().__init__("Log Viewer", parent)
        self.setObjectName("LogViewerDock")
        self._view = QPlainTextEdit()
        self._view.setReadOnly(True)
        self._view.setMaximumBlockCount(2000)
        self.setWidget(self._view)
        self.setMinimumHeight(120)

    def append(self, text: str) -> None:
        self._view.appendPlainText(text)


class _QtLogHandler(logging.Handler):
    """Forward log records to the log viewer dock."""

    def __init__(self, dock: LogViewerDock):
        super().__init__()
        self._dock = dock
        self.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._dock.append(self.format(record))
        except Exception:
            pass


class MainWindow(QMainWindow):
    """AFET main application window."""

    def __init__(
        self,
        service: ProjectService,
        io_service: IoService,
        network_service: NetworkService,
        backup_service: BackupService,
        troubleshooting_service: TroubleshootingService,
        checklist_service: ChecklistService,
        report_service: ReportService,
        production_service: ProductionService,
        knowledge_service: KnowledgeService,
        paths: AppPaths,
        parent=None,
    ):
        super().__init__(parent)
        self._service = service
        self._io_service = io_service
        self._network_service = network_service
        self._backup_service = backup_service
        self._troubleshooting_service = troubleshooting_service
        self._checklist_service = checklist_service
        self._report_service = report_service
        self._production_service = production_service
        self._knowledge_service = knowledge_service
        self._paths = paths
        self.setWindowTitle(f"Automation Field Engineer Toolkit (AFET) v{__version__}")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)

        self._build_ui()
        self._build_status_bar()
        self._build_log_dock()
        self._connect_signals()
        self.refresh_all()

    # -- UI --------------------------------------------------------------
    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralRoot")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_top_nav())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_sidebar())

        self._stack = QStackedWidget()
        self._pages: dict[str, QWidget] = {}

        self._dashboard = DashboardPage(self._service)
        self._project_page = ProjectManagerPage(self._service)
        self._commissioning_page = CommissioningPage(self._io_service, self._service)
        self._network_page = NetworkPage(self._network_service)
        self._backup_page = BackupPage(self._backup_service, self._service)
        self._troubleshooting_page = TroubleshootingPage(self._troubleshooting_service, self._service)
        self._electrical_page = ElectricalPage()
        self._motion_page = MotionPage()
        self._checklist_page = ChecklistPage(self._checklist_service, self._service)
        self._reports_page = ReportsPage(self._report_service)
        self._production_page = ProductionPage(self._production_service, self._service)
        self._knowledge_page = KnowledgePage(self._knowledge_service, self._service)
        self._devices_page = DevicesPage(self._service, self._paths)
        self._settings_page = SettingsPage(self._paths)

        self._pages["Home"] = self._dashboard
        self._pages["Project"] = self._project_page
        self._pages["Commissioning"] = self._commissioning_page
        self._pages["Network"] = self._network_page
        self._pages["Backup"] = self._backup_page
        self._pages["Troubleshooting"] = self._troubleshooting_page
        self._pages["Electrical"] = self._electrical_page
        self._pages["Motion"] = self._motion_page
        self._pages["Production"] = self._production_page
        self._pages["Checklist"] = self._checklist_page
        self._pages["Reports"] = self._reports_page
        self._pages["Knowledge Base"] = self._knowledge_page
        self._pages["Devices"] = self._devices_page
        self._pages["Settings"] = self._settings_page

        for name, _ in NAV_ITEMS:
            self._stack.addWidget(self._pages[name])
        body.addWidget(self._stack, 1)
        root.addLayout(body, 1)

        self.setCentralWidget(central)

    def _build_top_nav(self) -> QFrame:
        nav = QFrame()
        nav.setObjectName("TopNav")
        nav.setFixedHeight(64)
        layout = QHBoxLayout(nav)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(4)

        logo = QLabel()
        logo.setPixmap(qta.icon("fa5s.industry", color=PALETTE.accent).pixmap(26, 26))
        layout.addWidget(logo)

        title = QLabel("Automation Field Engineer Toolkit (AFET)")
        title.setObjectName("AppTitle")
        layout.addWidget(title)
        layout.addSpacing(16)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons: dict[str, QPushButton] = {}
        for index, (name, icon_name) in enumerate(NAV_ITEMS):
            button = QPushButton(qta.icon(icon_name, color=PALETTE.text_dim), name)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setToolTip(f"Open {name}")
            button.clicked.connect(lambda checked=False, n=name: self.navigate(n))
            self._nav_group.addButton(button, index)
            self._nav_buttons[name] = button
            layout.addWidget(button)

        layout.addStretch(1)
        self._nav_buttons["Home"].setChecked(True)
        return nav

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(260)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(8)

        title = QLabel("PROJECT EXPLORER")
        title.setObjectName("SidebarTitle")
        layout.addWidget(title)

        self._explorer = QTreeWidget()
        self._explorer.setHeaderHidden(True)
        self._explorer.itemDoubleClicked.connect(self._on_explorer_double_click)
        layout.addWidget(self._explorer, 1)

        hint = QLabel("Double-click a device to open the inventory.")
        hint.setObjectName("CardCaption")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        return sidebar

    def _build_status_bar(self) -> None:
        status = self.statusBar()
        self._status_label = QLabel("Ready")
        status.addWidget(self._status_label)
        self._clock = QLabel("")
        status.addPermanentWidget(self._clock)
        self._mode_label = QLabel("Offline")
        status.addPermanentWidget(self._mode_label)

        timer = QTimer(self)
        timer.timeout.connect(self._tick_clock)
        timer.start(1000)
        self._tick_clock()

    def _tick_clock(self) -> None:
        from datetime import datetime

        self._clock.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def _build_log_dock(self) -> None:
        self._log_dock = LogViewerDock(self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._log_dock)
        self._log_handler = _QtLogHandler(self._log_dock)
        self._log_handler.setLevel(logging.INFO)
        logging.getLogger().addHandler(self._log_handler)

        view_menu = self.menuBar().addMenu("View")
        view_menu.addAction(self._log_dock.toggleViewAction())

    def closeEvent(self, event) -> None:
        """Stop background workers and detach the log handler."""
        self._network_page.shutdown()
        logging.getLogger().removeHandler(self._log_handler)
        super().closeEvent(event)

    def _connect_signals(self) -> None:
        self._project_page.data_changed.connect(self.refresh_all)
        self._devices_page.data_changed.connect(self.refresh_all)
        self._commissioning_page.data_changed.connect(self._refresh_commissioning)
        self._backup_page.data_changed.connect(self._dashboard.refresh)
        self._troubleshooting_page.data_changed.connect(self._dashboard.refresh)
        self._checklist_page.data_changed.connect(self._dashboard.refresh)
        self._production_page.data_changed.connect(self._dashboard.refresh)
        self._knowledge_page.data_changed.connect(self._dashboard.refresh)

    # -- navigation ------------------------------------------------------
    def navigate(self, name: str) -> None:
        page = self._pages.get(name)
        if page is None:
            return
        self._stack.setCurrentWidget(page)
        button = self._nav_buttons.get(name)
        if button is not None and not button.isChecked():
            button.setChecked(True)
        if hasattr(page, "refresh"):
            page.refresh()
        self._status_label.setText(f"Module: {name}")

    def _on_explorer_double_click(self, item: QTreeWidgetItem, column: int) -> None:
        kind = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "device":
            self.navigate("Devices")

    # -- data ------------------------------------------------------------
    def refresh_all(self) -> None:
        """Refresh explorer, dashboard, device list and commissioning stations from the database."""
        self._refresh_explorer()
        self._dashboard.refresh()
        self._devices_page.refresh()
        self._commissioning_page.refresh_stations()
        logger.info("UI refreshed from database")

    def _refresh_commissioning(self) -> None:
        self._commissioning_page.refresh_table()
        self._dashboard.refresh()

    def _refresh_explorer(self) -> None:
        self._explorer.clear()
        snapshot = self._service.hierarchy_snapshot()
        if not snapshot.projects:
            empty = QTreeWidgetItem(["No projects yet — open Project Manager"])
            empty.setData(0, Qt.ItemDataRole.UserRole, "empty")
            self._explorer.addTopLevelItem(empty)
            return
        plants_by_project: dict[int, list] = {}
        for plant in snapshot.plants:
            plants_by_project.setdefault(plant.project_id, []).append(plant)
        lines_by_plant: dict[int, list] = {}
        for line in snapshot.lines:
            lines_by_plant.setdefault(line.plant_id, []).append(line)
        machines_by_line: dict[int, list] = {}
        for machine in snapshot.machines:
            machines_by_line.setdefault(machine.line_id, []).append(machine)
        stations_by_machine: dict[int, list] = {}
        for station in snapshot.stations:
            stations_by_machine.setdefault(station.machine_id, []).append(station)
        devices_by_station: dict[int, list] = {}
        for device in snapshot.devices:
            devices_by_station.setdefault(device.station_id, []).append(device)

        for project in snapshot.projects:
            project_item = QTreeWidgetItem([project.name])
            project_item.setIcon(0, qta.icon("fa5s.sitemap", color=PALETTE.accent))
            self._explorer.addTopLevelItem(project_item)
            for plant in plants_by_project.get(project.id, []):
                plant_item = QTreeWidgetItem([plant.name])
                plant_item.setIcon(0, qta.icon("fa5s.industry", color=PALETTE.text_dim))
                project_item.addChild(plant_item)
                for line in lines_by_plant.get(plant.id, []):
                    line_item = QTreeWidgetItem([line.name])
                    line_item.setIcon(0, qta.icon("fa5s.stream", color=PALETTE.text_dim))
                    plant_item.addChild(line_item)
                    for machine in machines_by_line.get(line.id, []):
                        machine_item = QTreeWidgetItem([machine.name])
                        machine_item.setIcon(0, qta.icon("fa5s.cogs", color=PALETTE.text_dim))
                        line_item.addChild(machine_item)
                        for station in stations_by_machine.get(machine.id, []):
                            station_item = QTreeWidgetItem([station.name])
                            station_item.setIcon(0, qta.icon("fa5s.th", color=PALETTE.text_dim))
                            machine_item.addChild(station_item)
                            for device in devices_by_station.get(station.id, []):
                                device_item = QTreeWidgetItem([f"{device.device_id} — {device.name}"])
                                device_item.setIcon(0, qta.icon("fa5s.microchip", color=PALETTE.green))
                                device_item.setData(0, Qt.ItemDataRole.UserRole, "device")
                                station_item.addChild(device_item)
            project_item.setExpanded(True)
