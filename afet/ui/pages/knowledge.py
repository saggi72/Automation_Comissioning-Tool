"""Knowledge Base page: technical documents with tags, search and attachments."""

from __future__ import annotations

import html as html_module
import os
import subprocess
import sys
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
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

from afet.application.knowledge_service import KnowledgeService
from afet.application.project_service import ProjectService
from afet.domain.entities import KnowledgeDocument
from afet.domain.enums import KnowledgeCategory
from afet.domain.validation import ValidationError
from afet.ui.dialogs.knowledge_dialogs import KnowledgeDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader


class KnowledgePage(QWidget):
    """Document and knowledge management."""

    data_changed = pyqtSignal()

    def __init__(self, service: KnowledgeService, projects: ProjectService, parent=None):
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
                "Knowledge Base",
                "Technical documents with metadata, tags and links to machines and devices",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search title, tags, description…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search, 1)

        self._category_filter = QComboBox()
        self._category_filter.addItem("All categories", "")
        for category in KnowledgeCategory:
            self._category_filter.addItem(category.value, category.value)
        self._category_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._category_filter)

        self._btn_new = QPushButton(qta.icon("fa5s.plus", color=PALETTE.text), "New Document")
        self._btn_new.clicked.connect(self._create_document)
        toolbar.addWidget(self._btn_new)

        self._btn_edit = QPushButton(qta.icon("fa5s.edit", color=PALETTE.text), "Edit")
        self._btn_edit.clicked.connect(self._edit_document)
        toolbar.addWidget(self._btn_edit)

        self._btn_attach = QPushButton(qta.icon("fa5s.paperclip", color=PALETTE.text), "Attach File")
        self._btn_attach.clicked.connect(self._attach_file)
        toolbar.addWidget(self._btn_attach)

        self._btn_open = QPushButton(qta.icon("fa5s.external-link-alt", color=PALETTE.text), "Open")
        self._btn_open.clicked.connect(self._open_file)
        toolbar.addWidget(self._btn_open)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete")
        self._btn_delete.clicked.connect(self._delete_document)
        toolbar.addWidget(self._btn_delete)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["Title", "Category", "Tags", "Machine", "File"])
        self._table.setAlternatingRowColors(True)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        splitter.addWidget(self._table)

        self._empty = EmptyState(
            "No documents yet",
            "Add datasheets, drawings, manuals and procedures to build the knowledge base.",
            icon=qta.icon("fa5s.book", color=PALETTE.text_dim),
        )
        splitter.addWidget(self._empty)

        self._details = QTextBrowser()
        self._details.setOpenExternalLinks(False)
        self._details.setHtml("<p style='color:#8a93a6'>Select a document to see its details.</p>")
        splitter.addWidget(self._details)

        splitter.setSizes([620, 380])
        layout.addWidget(splitter, 1)

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        documents = self._service.search_documents(
            text=self._search.text(),
            category=self._category_filter.currentData() or "",
        )
        machine_names = {m.id: m.name for m in self._projects.list_machines()}
        self._table.setRowCount(len(documents))
        for row, document in enumerate(documents):
            values = [
                document.title,
                document.category,
                document.tags,
                machine_names.get(document.machine_id, "") if document.machine_id else "",
                Path(document.file_path).name if document.file_path else "",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, document.id)
                self._table.setItem(row, column, item)
        has_documents = self._table.rowCount() > 0
        self._table.setVisible(has_documents)
        self._empty.setVisible(not has_documents)
        self._update_buttons()

    def _selected_document_id(self) -> int | None:
        row = self._table.currentRow()
        if row < 0:
            return None
        item = self._table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _selected_document(self) -> KnowledgeDocument | None:
        document_id = self._selected_document_id()
        if document_id is None:
            return None
        return self._service.get_document(document_id)

    def _update_buttons(self) -> None:
        has_selection = self._selected_document_id() is not None
        for button in (self._btn_edit, self._btn_attach, self._btn_open, self._btn_delete):
            button.setEnabled(has_selection)

    def _on_selection_changed(self) -> None:
        document = self._selected_document()
        if document is None:
            self._details.setHtml("<p style='color:#8a93a6'>Select a document to see its details.</p>")
            self._update_buttons()
            return
        machine_names = {m.id: m.name for m in self._projects.list_machines()}
        device_names = {d.id: f"{d.device_id} — {d.name}" for d in self._projects.list_devices()}
        rows = [
            ("Category", document.category),
            ("Tags", document.tags or "—"),
            ("Machine", machine_names.get(document.machine_id, "—") if document.machine_id else "—"),
            ("Device", device_names.get(document.device_id, "—") if document.device_id else "—"),
            ("File", document.file_path or "—"),
            ("Description", document.description or "—"),
        ]
        parts = [f"<h3>{html_module.escape(document.title)}</h3><table>"]
        for key, value in rows:
            parts.append(
                f"<tr><th align='left'>{html_module.escape(key)}</th>"
                f"<td>{html_module.escape(str(value)).replace(chr(10), '<br>')}</td></tr>"
            )
        parts.append("</table>")
        self._details.setHtml("".join(parts))
        self._update_buttons()

    # -- actions ---------------------------------------------------------
    def _create_document(self) -> None:
        machines = [(m.id, m.name) for m in self._projects.list_machines()]
        devices = [(d.id, f"{d.device_id} — {d.name}") for d in self._projects.list_devices()]
        dialog = KnowledgeDialog(machines=machines, devices=devices, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            self._service.create_document(KnowledgeDocument(**dialog.get_values()))
        except ValidationError as error:
            QMessageBox.warning(self, "New Document", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors
            QMessageBox.critical(self, "New Document", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _edit_document(self) -> None:
        document = self._selected_document()
        if document is None:
            return
        machines = [(m.id, m.name) for m in self._projects.list_machines()]
        devices = [(d.id, f"{d.device_id} — {d.name}") for d in self._projects.list_devices()]
        dialog = KnowledgeDialog(document=document, machines=machines, devices=devices, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        values = dialog.get_values()
        for key, value in values.items():
            setattr(document, key, value)
        try:
            self._service.update_document(document)
        except ValidationError as error:
            QMessageBox.warning(self, "Edit Document", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Edit Document", str(error))
            return
        self.refresh()
        self._on_selection_changed()
        self.data_changed.emit()

    def _attach_file(self) -> None:
        document_id = self._selected_document_id()
        if document_id is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Attach File")
        if not path:
            return
        try:
            self._service.attach_file(document_id, path)
        except ValidationError as error:
            QMessageBox.warning(self, "Attach File", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Attach File", str(error))
            return
        self.refresh()
        self._on_selection_changed()
        self.data_changed.emit()

    def _open_file(self) -> None:
        document = self._selected_document()
        if document is None or not document.file_path:
            QMessageBox.information(self, "Open", "This document has no attached file.")
            return
        path = Path(document.file_path)
        if not path.is_file():
            QMessageBox.warning(self, "Open", f"File missing on disk: {path}")
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(path))  # noqa: S606 - user-selected local file
            else:
                subprocess.Popen(["xdg-open", str(path)])  # noqa: S603,S607 - user-selected local file
        except OSError as error:
            QMessageBox.critical(self, "Open", str(error))

    def _delete_document(self) -> None:
        document_id = self._selected_document_id()
        if document_id is None:
            return
        answer = QMessageBox.question(self, "Delete Document", "Soft-delete this document?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_document(document_id)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Delete Document", str(error))
            return
        self.refresh()
        self.data_changed.emit()
