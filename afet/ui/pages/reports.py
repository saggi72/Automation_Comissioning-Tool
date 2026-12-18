"""Report Generator page: pick a report type and format, then generate."""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from afet.application.report_service import ReportService
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import SectionHeader

REPORT_TYPES = [
    ("Commissioning Report", "commissioning"),
    ("I/O Test Report", "io_test"),
    ("Device Inventory Report", "device_inventory"),
    ("Backup Report", "backup"),
    ("Troubleshooting Report", "troubleshooting"),
    ("FAT/SAT Report", "fat_sat"),
    ("Maintenance Report", "maintenance"),
    ("Network Diagnostic Report", "network"),
]

FORMATS = [("HTML", ".html"), ("CSV", ".csv"), ("Excel", ".xlsx"), ("PDF", ".pdf")]


class ReportsPage(QWidget):
    """Technical report generator."""

    def __init__(self, service: ReportService, parent=None):
        super().__init__(parent)
        self._service = service
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "Report Generator",
                "Generate technical reports from real project data — HTML, CSV, Excel or PDF",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        toolbar.addWidget(QLabel("Report:"))
        self._report_combo = QComboBox()
        for label, key in REPORT_TYPES:
            self._report_combo.addItem(label, key)
        toolbar.addWidget(self._report_combo, 1)

        toolbar.addWidget(QLabel("Format:"))
        self._format_combo = QComboBox()
        for label, suffix in FORMATS:
            self._format_combo.addItem(label, suffix)
        toolbar.addWidget(self._format_combo)

        self._btn_preview = QPushButton(qta.icon("fa5s.eye", color=PALETTE.text), "Preview")
        self._btn_preview.clicked.connect(self._preview)
        toolbar.addWidget(self._btn_preview)

        self._btn_export = QPushButton(qta.icon("fa5s.file-export", color=PALETTE.text), "Export…")
        self._btn_export.clicked.connect(self._export)
        toolbar.addWidget(self._btn_export)
        layout.addLayout(toolbar)

        self._preview_box = QPlainTextEdit()
        self._preview_box.setReadOnly(True)
        self._preview_box.setPlaceholderText("Press Preview to build the selected report.")
        layout.addWidget(self._preview_box, 1)

    # -- helpers ---------------------------------------------------------
    def _build_report(self):
        key = self._report_combo.currentData()
        builders = {
            "commissioning": self._service.build_commissioning_report,
            "io_test": self._service.build_io_test_report,
            "device_inventory": self._service.build_device_inventory_report,
            "backup": self._service.build_backup_report,
            "troubleshooting": self._service.build_troubleshooting_report,
            "fat_sat": self._service.build_fat_sat_report,
            "maintenance": self._service.build_maintenance_report,
            "network": self._service.build_network_report,
        }
        return builders[key]()

    def _preview(self) -> None:
        try:
            report = self._build_report()
        except Exception as error:  # noqa: BLE001 - surface unexpected errors
            QMessageBox.critical(self, "Preview", str(error))
            return
        lines = [report.title, "=" * len(report.title)]
        if report.generated_at:
            lines.append(f"Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        lines.append(f"Report version: {report.version}")
        lines.append("")
        lines.append("Project Information:")
        for key, value in report.project_info.items():
            lines.append(f"  {key}: {value}")
        lines.append("")
        lines.append("Result Summary:")
        for key, value in report.summary.items():
            lines.append(f"  {key}: {value}")
        for section in report.sections:
            lines.append("")
            lines.append(f"[{section.title}] — {len(section.rows)} rows")
            for row in section.rows[:10]:
                lines.append("  " + " | ".join(row))
            if len(section.rows) > 10:
                lines.append(f"  … {len(section.rows) - 10} more rows")
        self._preview_box.setPlainText("\n".join(lines))

    def _export(self) -> None:
        suffix = self._format_combo.currentData()
        label = self._format_combo.currentText()
        default_name = f"report{suffix}"
        path, _ = QFileDialog.getSaveFileName(self, "Export Report", default_name, f"{label} (*{suffix})")
        if not path:
            return
        try:
            report = self._build_report()
            self._service.export(report, path)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Export", str(error))
            return
        QMessageBox.information(self, "Export", f"Report exported to {path}")
