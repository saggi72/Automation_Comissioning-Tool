"""Dialogs for the backup manager."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from afet.domain.entities import Backup
from afet.domain.enums import BackupCategory


class _BaseDialog(QDialog):
    """Base dialog with a form layout and OK/Cancel buttons."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(460)
        self._layout = QVBoxLayout(self)
        self._form = QFormLayout()
        self._form.setSpacing(10)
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

    def _add_text(self, label: str, value: str = "") -> QPlainTextEdit:
        edit = QPlainTextEdit(value)
        edit.setFixedHeight(64)
        self._form.addRow(label, edit)
        return edit


class BackupDialog(_BaseDialog):
    """Create/edit a logical backup entry."""

    def __init__(
        self,
        backup: Backup | None = None,
        machines: list[tuple[int, str]] | None = None,
        devices: list[tuple[int, str]] | None = None,
        parent=None,
    ):
        super().__init__("Edit Backup" if backup else "New Backup", parent)
        self._name = self._add_line("Name *", backup.name if backup else "")

        self._category = QComboBox()
        self._category.addItems([c.value for c in BackupCategory])
        if backup and backup.category:
            index = self._category.findText(backup.category)
            if index >= 0:
                self._category.setCurrentIndex(index)
        self._form.addRow("Category", self._category)

        self._machine = QComboBox()
        self._machine.addItem("(none)", None)
        for machine_id, label in machines or []:
            self._machine.addItem(label, machine_id)
        if backup and backup.machine_id is not None:
            index = self._machine.findData(backup.machine_id)
            if index >= 0:
                self._machine.setCurrentIndex(index)
        self._form.addRow("Machine", self._machine)

        self._device = QComboBox()
        self._device.addItem("(none)", None)
        for device_id, label in devices or []:
            self._device.addItem(label, device_id)
        if backup and backup.device_id is not None:
            index = self._device.findData(backup.device_id)
            if index >= 0:
                self._device.setCurrentIndex(index)
        self._form.addRow("Device", self._device)

        self._description = self._add_text("Description", backup.description if backup else "")

    def get_entity(self, existing: Backup | None = None) -> Backup:
        entity = existing or Backup()
        entity.name = self._name.text().strip()
        entity.category = self._category.currentText()
        entity.machine_id = self._machine.currentData()
        entity.device_id = self._device.currentData()
        entity.description = self._description.toPlainText().strip()
        return entity


class ImportVersionDialog(_BaseDialog):
    """Pick a file to import as a new backup version."""

    def __init__(self, parent=None):
        super().__init__("Import Backup Version", parent)

        file_row = QWidget()
        file_layout = QHBoxLayout(file_row)
        file_layout.setContentsMargins(0, 0, 0, 0)
        self._file_path = QLineEdit()
        self._file_path.setPlaceholderText("Select the backup file to import")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        file_layout.addWidget(self._file_path, 1)
        file_layout.addWidget(browse)
        self._form.addRow("File *", file_row)

        self._notes = self._add_text("Notes")
        self._created_by = self._add_line("Imported By")

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Backup File", "")
        if path:
            self._file_path.setText(path)

    def get_values(self) -> tuple[str, str, str]:
        return (
            self._file_path.text().strip(),
            self._notes.toPlainText().strip(),
            self._created_by.text().strip(),
        )
