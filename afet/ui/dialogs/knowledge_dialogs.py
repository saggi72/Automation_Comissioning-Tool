"""Dialogs for the knowledge base."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from afet.domain.enums import KnowledgeCategory


class KnowledgeDialog(QDialog):
    """Create or edit a knowledge base document."""

    def __init__(
        self,
        document=None,
        machines: list[tuple[int, str]] | None = None,
        devices: list[tuple[int, str]] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Edit Document" if document else "New Document")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)
        layout.addLayout(form)

        self._title = QLineEdit(document.title if document else "")
        form.addRow("Title *", self._title)

        self._category = QComboBox()
        self._category.addItems([c.value for c in KnowledgeCategory])
        if document:
            index = self._category.findText(document.category)
            if index >= 0:
                self._category.setCurrentIndex(index)
        form.addRow("Category", self._category)

        self._tags = QLineEdit(document.tags if document else "")
        self._tags.setPlaceholderText("comma-separated, e.g. siemens, plc, wiring")
        form.addRow("Tags", self._tags)

        self._machine = QComboBox()
        self._machine.addItem("(none)", None)
        for machine_id, label in machines or []:
            self._machine.addItem(label, machine_id)
        if document and document.machine_id is not None:
            index = self._machine.findData(document.machine_id)
            if index >= 0:
                self._machine.setCurrentIndex(index)
        form.addRow("Machine", self._machine)

        self._device = QComboBox()
        self._device.addItem("(none)", None)
        for device_id, label in devices or []:
            self._device.addItem(label, device_id)
        if document and document.device_id is not None:
            index = self._device.findData(document.device_id)
            if index >= 0:
                self._device.setCurrentIndex(index)
        form.addRow("Device", self._device)

        self._description = QPlainTextEdit(document.description if document else "")
        self._description.setFixedHeight(80)
        form.addRow("Description", self._description)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "title": self._title.text().strip(),
            "category": self._category.currentText(),
            "tags": self._tags.text().strip(),
            "description": self._description.toPlainText().strip(),
            "machine_id": self._machine.currentData(),
            "device_id": self._device.currentData(),
        }
