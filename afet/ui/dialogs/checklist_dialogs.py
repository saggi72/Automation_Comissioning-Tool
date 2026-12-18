"""Dialogs for the FAT/SAT checklist manager."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from afet.domain.enums import ChecklistItemStatus, ChecklistType


class _BaseDialog(QDialog):
    """Base dialog with a form layout and OK/Cancel buttons."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(480)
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


class ChecklistDialog(_BaseDialog):
    """Create a checklist from a built-in template."""

    def __init__(self, machines: list[tuple[int, str]] | None = None, parent=None):
        super().__init__("New Checklist", parent)
        self._name = self._add_line("Name *")

        self._type = QComboBox()
        self._type.addItems([t.value for t in ChecklistType])
        self._form.addRow("Type", self._type)

        self._machine = QComboBox()
        self._machine.addItem("(none)", None)
        for machine_id, label in machines or []:
            self._machine.addItem(label, machine_id)
        self._form.addRow("Machine", self._machine)

        self._description = self._add_text("Description")

    def get_values(self) -> tuple[str, str, int | None, str]:
        return (
            self._name.text().strip(),
            self._type.currentText(),
            self._machine.currentData(),
            self._description.toPlainText().strip(),
        )


class ItemResultDialog(_BaseDialog):
    """Record a checklist item result."""

    def __init__(self, item, parent=None):
        super().__init__(f"Result — {item.item_id}", parent)
        self.setMinimumWidth(520)

        self._status = QComboBox()
        self._status.addItems([s.value for s in ChecklistItemStatus])
        index = self._status.findText(item.status)
        if index >= 0:
            self._status.setCurrentIndex(index)
        self._form.addRow("Status", self._status)

        self._actual = self._add_text("Actual Result", item.actual_result)
        self._comment = self._add_text("Comment", item.comment)
        self._evidence = self._add_line("Evidence Path", item.evidence_path)
        self._responsible = self._add_line("Responsible Person", item.responsible_person)

        if item.requires_evidence:
            note = QLineEdit("This item requires evidence before it can be marked PASS.")
            note.setReadOnly(True)
            self._form.addRow("Rule", note)

    def get_values(self) -> dict[str, str]:
        return {
            "status": self._status.currentText(),
            "actual_result": self._actual.toPlainText().strip(),
            "comment": self._comment.toPlainText().strip(),
            "evidence_path": self._evidence.text().strip(),
            "responsible_person": self._responsible.text().strip(),
        }


class SignOffDialog(_BaseDialog):
    """Sign off a checklist."""

    def __init__(self, checklist_name: str, parent=None):
        super().__init__(f"Sign Off — {checklist_name}", parent)
        self._signed_by = self._add_line("Signed Off By *")

    def get_values(self) -> str:
        return self._signed_by.text().strip()
