"""Device details dialog: documents and maintenance history."""

from __future__ import annotations

import shutil
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from afet.application.project_service import ProjectService
from afet.config import AppPaths
from afet.domain.entities import Device, DeviceDocument, MaintenanceRecord
from afet.domain.validation import ValidationError


class DeviceDetailsDialog(QDialog):
    """Show and manage documents and maintenance records for one device."""

    def __init__(self, service: ProjectService, paths: AppPaths, device: Device, parent=None):
        super().__init__(parent)
        self._service = service
        self._paths = paths
        self._device = device
        self.setWindowTitle(f"Device Details — {device.device_id} {device.name}")
        self.setMinimumSize(560, 420)

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.addTab(self._build_documents_tab(), "Documents")
        tabs.addTab(self._build_maintenance_tab(), "Maintenance History")
        layout.addWidget(tabs)
        self._reload()

    # -- documents -------------------------------------------------------
    def _build_documents_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        self._doc_list = QListWidget()
        layout.addWidget(self._doc_list, 1)

        form = QFormLayout()
        self._doc_title = QLineEdit()
        self._doc_type = QLineEdit()
        self._doc_type.setPlaceholderText("e.g. Datasheet, Manual, Wiring Diagram")
        form.addRow("Title *", self._doc_title)
        form.addRow("Type", self._doc_type)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        attach = QPushButton("Attach File…")
        attach.clicked.connect(self._attach_document)
        buttons.addWidget(attach)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        return tab

    def _attach_document(self) -> None:
        title = self._doc_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Validation", "Document title is required")
            return
        source, _ = QFileDialog.getOpenFileName(self, "Attach Document")
        if not source:
            return
        source_path = Path(source)
        target_dir = self._paths.documents_dir / "devices" / str(self._device.id)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / source_path.name
        try:
            shutil.copy2(source_path, target_path)
            self._service.add_document(
                DeviceDocument(
                    device_id=self._device.id,
                    title=title,
                    file_path=str(target_path),
                    doc_type=self._doc_type.text().strip(),
                )
            )
        except ValidationError as error:
            QMessageBox.warning(self, "Validation", "\n".join(error.errors))
            return
        except OSError as error:
            QMessageBox.critical(self, "File Error", str(error))
            return
        self._doc_title.clear()
        self._doc_type.clear()
        self._reload()

    # -- maintenance -----------------------------------------------------
    def _build_maintenance_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        self._maintenance_list = QListWidget()
        layout.addWidget(self._maintenance_list, 1)

        form = QFormLayout()
        self._maintenance_date = QLineEdit()
        self._maintenance_date.setPlaceholderText("YYYY-MM-DD")
        self._maintenance_by = QLineEdit()
        self._maintenance_description = QPlainTextEdit()
        self._maintenance_description.setFixedHeight(56)
        form.addRow("Performed on", self._maintenance_date)
        form.addRow("Performed by", self._maintenance_by)
        form.addRow("Description *", self._maintenance_description)
        layout.addLayout(form)

        add = QPushButton("Add Record")
        add.clicked.connect(self._add_maintenance)
        layout.addWidget(add)
        return tab

    def _add_maintenance(self) -> None:
        try:
            self._service.add_maintenance_record(
                MaintenanceRecord(
                    device_id=self._device.id,
                    performed_on=self._maintenance_date.text().strip(),
                    performed_by=self._maintenance_by.text().strip(),
                    description=self._maintenance_description.toPlainText().strip(),
                )
            )
        except ValidationError as error:
            QMessageBox.warning(self, "Validation", "\n".join(error.errors))
            return
        self._maintenance_date.clear()
        self._maintenance_by.clear()
        self._maintenance_description.clear()
        self._reload()

    # -- data ------------------------------------------------------------
    def _reload(self) -> None:
        self._doc_list.clear()
        documents = self._service.list_documents(self._device.id)
        if documents:
            for document in documents:
                suffix = f" — {document.doc_type}" if document.doc_type else ""
                self._doc_list.addItem(f"{document.title}{suffix}  [{document.file_path}]")
        else:
            self._doc_list.addItem("No documents attached.")

        self._maintenance_list.clear()
        records = self._service.list_maintenance_records(self._device.id)
        if records:
            for record in records:
                who = f" by {record.performed_by}" if record.performed_by else ""
                when = f"{record.performed_on} " if record.performed_on else ""
                self._maintenance_list.addItem(f"{when}{record.description}{who}")
        else:
            self._maintenance_list.addItem("No maintenance records.")
