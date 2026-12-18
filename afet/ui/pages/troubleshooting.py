"""Alarm & Troubleshooting page: knowledge base with search, filters and history."""

from __future__ import annotations

import html

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from afet.application.project_service import ProjectService
from afet.application.troubleshooting_service import TroubleshootingService
from afet.domain.enums import AlarmSeverity
from afet.domain.validation import ValidationError
from afet.ui.dialogs.alarm_dialogs import AlarmDialog, RecordDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader

SEVERITY_COLORS = {
    AlarmSeverity.INFO.value: PALETTE.cyan,
    AlarmSeverity.WARNING.value: PALETTE.orange,
    AlarmSeverity.CRITICAL.value: PALETTE.red,
}


class TroubleshootingPage(QWidget):
    """Alarm and troubleshooting knowledge base."""

    data_changed = pyqtSignal()

    def __init__(self, service: TroubleshootingService, projects: ProjectService, parent=None):
        super().__init__(parent)
        self._service = service
        self._projects = projects
        self._build_ui()
        self.refresh()

    # -- UI --------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "Alarm & Troubleshooting",
                "Reusable alarm knowledge base: root cause, corrective and preventive actions, history",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search alarm code, description or root cause…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search, 1)

        self._severity_filter = QComboBox()
        self._severity_filter.addItem("All severities", "")
        for severity in AlarmSeverity:
            self._severity_filter.addItem(severity.value, severity.value)
        self._severity_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._severity_filter)

        self._device_filter = QComboBox()
        self._device_filter.addItem("All devices", None)
        self._device_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._device_filter)

        self._btn_new = QPushButton(qta.icon("fa5s.plus", color=PALETTE.text), "New Alarm")
        self._btn_new.clicked.connect(self._create_alarm)
        toolbar.addWidget(self._btn_new)

        self._btn_edit = QPushButton(qta.icon("fa5s.edit", color=PALETTE.text), "Edit")
        self._btn_edit.clicked.connect(self._edit_alarm)
        toolbar.addWidget(self._btn_edit)

        self._btn_record = QPushButton(qta.icon("fa5s.history", color=PALETTE.text), "Add Record")
        self._btn_record.clicked.connect(self._add_record)
        toolbar.addWidget(self._btn_record)

        self._btn_export = QPushButton(qta.icon("fa5s.file-export", color=PALETTE.text), "Export CSV…")
        self._btn_export.clicked.connect(self._export)
        toolbar.addWidget(self._btn_export)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete")
        self._btn_delete.clicked.connect(self._delete_alarm)
        toolbar.addWidget(self._btn_delete)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self._alarms_table = QTableWidget(0, 5)
        self._alarms_table.setHorizontalHeaderLabels(["Code", "Description", "Severity", "Device", "Records"])
        self._alarms_table.setAlternatingRowColors(True)
        self._alarms_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._alarms_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._alarms_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._alarms_table.verticalHeader().setVisible(False)
        self._alarms_table.horizontalHeader().setStretchLastSection(True)
        self._alarms_table.itemSelectionChanged.connect(self._on_alarm_selected)
        left_layout.addWidget(self._alarms_table, 1)
        self._alarms_empty = EmptyState(
            "No alarms yet",
            "Add alarm knowledge entries to build a reusable troubleshooting database.",
            icon=qta.icon("fa5s.tools", color=PALETTE.text_dim),
        )
        left_layout.addWidget(self._alarms_empty, 1)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("Alarm Details"))
        self._details = QTextBrowser()
        self._details.setOpenExternalLinks(False)
        right_layout.addWidget(self._details, 2)
        right_layout.addWidget(QLabel("Troubleshooting History"))
        self._records_table = QTableWidget(0, 4)
        self._records_table.setHorizontalHeaderLabels(["Occurred", "Resolved", "By", "Notes"])
        self._records_table.setAlternatingRowColors(True)
        self._records_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._records_table.verticalHeader().setVisible(False)
        self._records_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._records_table.horizontalHeader().setStretchLastSection(True)
        right_layout.addWidget(self._records_table, 1)
        splitter.addWidget(right)

        splitter.setSizes([560, 580])
        layout.addWidget(splitter, 1)

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        self._refresh_device_filter()
        alarms = self._service.list_alarms(
            text=self._search.text(),
            device_id=self._device_filter.currentData(),
            severity=self._severity_filter.currentData() or "",
        )
        device_names = {d.id: d.device_id for d in self._projects.list_devices()}
        self._alarms_table.setRowCount(len(alarms))
        for row, alarm in enumerate(alarms):
            records = self._service.list_records(alarm.id)
            values = [
                alarm.alarm_code,
                alarm.description,
                alarm.severity,
                device_names.get(alarm.device_id, "") if alarm.device_id else "",
                str(len(records)),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, alarm.id)
                if column == 2:
                    item.setForeground(QColor(SEVERITY_COLORS.get(alarm.severity, PALETTE.text)))
                self._alarms_table.setItem(row, column, item)

        has_alarms = self._alarms_table.rowCount() > 0
        self._alarms_table.setVisible(has_alarms)
        self._alarms_empty.setVisible(not has_alarms)
        self._update_buttons()
        self._refresh_details()

    def _refresh_device_filter(self) -> None:
        current = self._device_filter.currentData()
        self._device_filter.blockSignals(True)
        self._device_filter.clear()
        self._device_filter.addItem("All devices", None)
        for device in self._projects.list_devices():
            self._device_filter.addItem(f"{device.device_id} — {device.name}", device.id)
        index = self._device_filter.findData(current)
        if index >= 0:
            self._device_filter.setCurrentIndex(index)
        self._device_filter.blockSignals(False)

    def _selected_alarm_id(self) -> int | None:
        row = self._alarms_table.currentRow()
        if row < 0:
            return None
        item = self._alarms_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_buttons(self) -> None:
        has_selection = self._selected_alarm_id() is not None
        self._btn_edit.setEnabled(has_selection)
        self._btn_record.setEnabled(has_selection)
        self._btn_delete.setEnabled(has_selection)

    def _on_alarm_selected(self) -> None:
        self._update_buttons()
        self._refresh_details()

    def _refresh_details(self) -> None:
        alarm_id = self._selected_alarm_id()
        if alarm_id is None:
            self._details.setHtml("<p style='color:#8a93a6'>Select an alarm to see its details.</p>")
            self._records_table.setRowCount(0)
            return
        alarm = self._service.get_alarm(alarm_id)
        if alarm is None:
            return

        def esc(value: str) -> str:
            return html.escape(value or "—").replace("\n", "<br>")

        self._details.setHtml(
            f"<h3>{esc(alarm.alarm_code)} — {esc(alarm.description)}</h3>"
            f"<p><b>Severity:</b> {esc(alarm.severity)} &nbsp; "
            f"<b>Resolution time:</b> {alarm.resolution_time_minutes if alarm.resolution_time_minutes is not None else '—'} min</p>"
            f"<p><b>Root cause:</b><br>{esc(alarm.root_cause)}</p>"
            f"<p><b>Diagnostic evidence:</b><br>{esc(alarm.diagnostic_evidence)}</p>"
            f"<p><b>Corrective action:</b><br>{esc(alarm.corrective_action)}</p>"
            f"<p><b>Preventive action:</b><br>{esc(alarm.preventive_action)}</p>"
            f"<p><b>Related document:</b> {esc(alarm.related_document)}</p>"
        )
        records = self._service.list_records(alarm_id)
        self._records_table.setRowCount(len(records))
        for row, record in enumerate(records):
            values = [
                record.occurred_at.strftime("%Y-%m-%d %H:%M") if record.occurred_at else "",
                record.resolved_at.strftime("%Y-%m-%d %H:%M") if record.resolved_at else "",
                record.resolved_by,
                record.notes,
            ]
            for column, value in enumerate(values):
                self._records_table.setItem(row, column, QTableWidgetItem(value or ""))

    # -- actions ---------------------------------------------------------
    def _combo_items(self) -> tuple[list, list, list]:
        machines = [(m.id, m.name) for m in self._projects.list_machines()]
        stations = [(s.id, s.name) for s in self._projects.list_stations()]
        devices = [(d.id, f"{d.device_id} — {d.name}") for d in self._projects.list_devices()]
        return machines, stations, devices

    def _create_alarm(self) -> None:
        machines, stations, devices = self._combo_items()
        dialog = AlarmDialog(machines=machines, stations=stations, devices=devices, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            self._service.create_alarm(dialog.get_entity())
        except ValidationError as error:
            QMessageBox.warning(self, "New Alarm", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "New Alarm", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _edit_alarm(self) -> None:
        alarm_id = self._selected_alarm_id()
        if alarm_id is None:
            return
        alarm = self._service.get_alarm(alarm_id)
        if alarm is None:
            return
        machines, stations, devices = self._combo_items()
        dialog = AlarmDialog(alarm, machines=machines, stations=stations, devices=devices, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            self._service.update_alarm(dialog.get_entity(alarm))
        except ValidationError as error:
            QMessageBox.warning(self, "Edit Alarm", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Edit Alarm", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _add_record(self) -> None:
        alarm_id = self._selected_alarm_id()
        if alarm_id is None:
            return
        dialog = RecordDialog(self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        notes, resolved_by = dialog.get_values()
        try:
            self._service.add_record(alarm_id, notes=notes, resolved_by=resolved_by)
        except ValidationError as error:
            QMessageBox.warning(self, "Add Record", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Add Record", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Alarms", "alarms.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            count = self._service.export_alarms(path)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Export", str(error))
            return
        self.data_changed.emit()
        QMessageBox.information(self, "Export", f"Exported {count} alarms to {path}")

    def _delete_alarm(self) -> None:
        alarm_id = self._selected_alarm_id()
        if alarm_id is None:
            return
        answer = QMessageBox.question(
            self, "Delete Alarm", "Soft-delete this alarm and its troubleshooting records?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_alarm(alarm_id)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Delete Alarm", str(error))
            return
        self.refresh()
        self.data_changed.emit()
