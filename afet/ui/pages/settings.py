"""Settings page: read-only environment information for M01."""

from __future__ import annotations

from PyQt6.QtWidgets import QFormLayout, QFrame, QLabel, QVBoxLayout, QWidget

from afet import __version__
from afet.config import AppPaths
from afet.ui.widgets.common import SectionHeader


class SettingsPage(QWidget):
    """Application settings and environment information."""

    def __init__(self, paths: AppPaths, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(SectionHeader("Settings", "Application environment and data locations"))

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(16, 12, 16, 12)
        form.setSpacing(10)
        form.addRow("Application version:", QLabel(__version__))
        form.addRow("Data directory:", QLabel(str(paths.data_dir)))
        form.addRow("Database:", QLabel(str(paths.db_path)))
        form.addRow("Logs:", QLabel(str(paths.logs_dir)))
        form.addRow("Documents:", QLabel(str(paths.documents_dir)))
        form.addRow("Mode:", QLabel("Offline-first (no cloud dependency)"))
        form.addRow("Hardware adapters:", QLabel("NOT_AVAILABLE — no vendor adapter implemented yet"))
        layout.addWidget(card)
        layout.addStretch(1)
