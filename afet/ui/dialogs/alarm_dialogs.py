"""Dialogs for the alarm & troubleshooting knowledge base."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
)

from afet.domain.entities import Alarm
from afet.domain.enums import AlarmSeverity


class _BaseDialog(QDialog):
    """Base dialog with a form layout and OK/Cancel buttons."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(560)
        self._layout = QVBoxLayout(self)
        self._form = QFormLayout()
        self._form.setSpacing(8)
        self._layout.addLayout(self._form)
        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        self._layout.addWidget(self._buttons)

    def _add_line(self, label: str, value: str = "") -> QLineEdit:
        edit = QLineEdit(value)
        self._form.addRow(label, edit)
        return edit

    def _add_text(self, label: str, value: str = "", height: int = 56) -> QPlainTextEdit:
        edit = QPlainTextEdit(value)
        edit.setFixedHeight(height)
        self._form.addRow(label, edit)
        return edit


class AlarmDialog(_BaseDialog):
    """Create/edit an alarm knowledge-base entry."""

    def __init__(
        self,
        alarm: Alarm | None = None,
        machines: list[tuple[int, str]] | None = None,
        stations: list[tuple[int, str]] | None = None,
        devices: list[tuple[int, str]] | None = None,
        parent=None,
    ):
        super().__init__("Edit Alarm" if alarm else "New Alarm", parent)
        self._code = self._add_line("Alarm Code *", alarm.alarm_code if alarm else "")
        self._description = self._add_text("Description *", alarm.description if alarm else "")

        self._severity = QComboBox()
        self._severity.addItems([s.value for s in AlarmSeverity])
        if alarm and alarm.severity:
            index = self._severity.findText(alarm.severity)
            if index >= 0:
                self._severity.setCurrentIndex(index)
        self._form.addRow("Severity", self._severity)

        self._machine = self._combo("Machine", machines, alarm.machine_id if alarm else None)
        self._station = self._combo("Station", stations, alarm.station_id if alarm else None)
        self._device = self._combo("Device", devices, alarm.device_id if alarm else None)

        self._root_cause = self._add_text("Root Cause", alarm.root_cause if alarm else "")
        self._evidence = self._add_text("Diagnostic Evidence", alarm.diagnostic_evidence if alarm else "")
        self._corrective = self._add_text("Corrective Action", alarm.corrective_action if alarm else "")
        self._preventive = self._add_text("Preventive Action", alarm.preventive_action if alarm else "")

        self._resolution = QSpinBox()
        self._resolution.setRange(0, 100000)
        self._resolution.setSpecialValueText("(unknown)")
        if alarm and alarm.resolution_time_minutes is not None:
            self._resolution.setValue(alarm.resolution_time_minutes)
        self._form.addRow("Resolution Time (min)", self._resolution)

        self._document = self._add_line("Related Document", alarm.related_document if alarm else "")

    def _combo(self, label: str, items: list[tuple[int, str]] | None, current: int | None) -> QComboBox:
        combo = QComboBox()
        combo.addItem("(none)", None)
        for item_id, text in items or []:
            combo.addItem(text, item_id)
        if current is not None:
            index = combo.findData(current)
            if index >= 0:
                combo.setCurrentIndex(index)
        self._form.addRow(label, combo)
        return combo

    def get_entity(self, existing: Alarm | None = None) -> Alarm:
        entity = existing or Alarm()
        entity.alarm_code = self._code.text().strip()
        entity.description = self._description.toPlainText().strip()
        entity.severity = self._severity.currentText()
        entity.machine_id = self._machine.currentData()
        entity.station_id = self._station.currentData()
        entity.device_id = self._device.currentData()
        entity.root_cause = self._root_cause.toPlainText().strip()
        entity.diagnostic_evidence = self._evidence.toPlainText().strip()
        entity.corrective_action = self._corrective.toPlainText().strip()
        entity.preventive_action = self._preventive.toPlainText().strip()
        entity.resolution_time_minutes = self._resolution.value() or None
        entity.related_document = self._document.text().strip()
        return entity


class RecordDialog(_BaseDialog):
    """Add a troubleshooting history record to an alarm."""

    def __init__(self, parent=None):
        super().__init__("Add Troubleshooting Record", parent)
        self._notes = self._add_text("Notes", "", height=80)
        self._resolved_by = self._add_line("Resolved By")

    def get_values(self) -> tuple[str, str]:
        return self._notes.toPlainText().strip(), self._resolved_by.text().strip()
