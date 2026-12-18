"""Record Test dialog for I/O commissioning."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from afet.domain.entities import IoPoint
from afet.domain.enums import IoTestStatus


class RecordTestDialog(QDialog):
    """Capture a test result for one I/O point."""

    def __init__(self, point: IoPoint, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Record Test — {point.tag}")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        form.addRow("Tag:", QLabel(point.tag))
        form.addRow("Type:", QLabel(point.io_type))
        form.addRow("PLC Address:", QLabel(point.plc_address or "—"))
        form.addRow("Expected:", QLabel(point.expected_state or "—"))

        self._status = QComboBox()
        self._status.addItems([status.value for status in IoTestStatus])
        self._status.setCurrentText(point.test_status)
        form.addRow("Status *", self._status)

        self._actual = QLineEdit(point.actual_state)
        self._actual.setPlaceholderText("Measured / observed value")
        form.addRow("Actual Value", self._actual)

        self._tested_by = QLineEdit()
        self._tested_by.setPlaceholderText("Engineer name")
        form.addRow("Tested By", self._tested_by)

        self._comment = QPlainTextEdit(point.comment)
        self._comment.setFixedHeight(56)
        form.addRow("Comment", self._comment)

        evidence_row = QHBoxLayout()
        self._evidence = QLineEdit()
        self._evidence.setPlaceholderText("Optional evidence file path")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse_evidence)
        evidence_row.addWidget(self._evidence, 1)
        evidence_row.addWidget(browse)
        form.addRow("Evidence", evidence_row)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_evidence(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Evidence File")
        if path:
            self._evidence.setText(path)

    def values(self) -> dict[str, str]:
        return {
            "status": self._status.currentText(),
            "actual_value": self._actual.text().strip(),
            "comment": self._comment.toPlainText().strip(),
            "tested_by": self._tested_by.text().strip(),
            "evidence_path": self._evidence.text().strip(),
        }
