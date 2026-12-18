"""Application bootstrap: paths, logging, database and main window."""

from __future__ import annotations

import logging
import sys

from PyQt6.QtWidgets import QApplication

from afet.application.backup_service import BackupService
from afet.application.checklist_service import ChecklistService
from afet.application.io_service import IoService
from afet.application.knowledge_service import KnowledgeService
from afet.application.network_service import NetworkService
from afet.application.production_service import ProductionService
from afet.application.project_service import ProjectService
from afet.application.report_service import ReportService
from afet.application.troubleshooting_service import TroubleshootingService
from afet.config import AppPaths, get_app_paths
from afet.infrastructure.db.session import init_database, make_session_factory
from afet.infrastructure.logging.setup import get_audit_logger, get_comm_logger, setup_logging
from afet.ui.main_window import MainWindow
from afet.ui.theme.theme import STYLESHEET

logger = logging.getLogger(__name__)


def build_services(
    paths: AppPaths,
) -> tuple[
    ProjectService,
    IoService,
    NetworkService,
    BackupService,
    TroubleshootingService,
    ChecklistService,
    ReportService,
    ProductionService,
    KnowledgeService,
]:
    """Initialize database and return the application services."""
    engine = init_database(paths.db_path)
    session_factory = make_session_factory(engine)
    audit_logger = get_audit_logger(paths.logs_dir)
    comm_logger = get_comm_logger(paths.logs_dir)
    return (
        ProjectService(session_factory, audit_logger),
        IoService(session_factory, audit_logger),
        NetworkService(comm_logger),
        BackupService(session_factory, audit_logger, paths.backups_dir),
        TroubleshootingService(session_factory, audit_logger),
        ChecklistService(session_factory, audit_logger),
        ReportService(session_factory, audit_logger),
        ProductionService(session_factory, audit_logger),
        KnowledgeService(session_factory, audit_logger, paths.documents_dir),
    )


def run() -> int:
    """Start the AFET desktop application."""
    paths = get_app_paths()
    paths.ensure()
    setup_logging(paths.logs_dir)
    logger.info("Starting AFET (data dir: %s)", paths.data_dir)

    app = QApplication(sys.argv)
    app.setApplicationName("AFET")
    app.setStyleSheet(STYLESHEET)

    (
        project_service,
        io_service,
        network_service,
        backup_service,
        troubleshooting_service,
        checklist_service,
        report_service,
        production_service,
        knowledge_service,
    ) = build_services(paths)
    window = MainWindow(
        project_service,
        io_service,
        network_service,
        backup_service,
        troubleshooting_service,
        checklist_service,
        report_service,
        production_service,
        knowledge_service,
        paths,
    )
    window.show()

    logger.info("Main window shown")
    return app.exec()
