"""FAT/SAT Checklist page: checklists, items, results, evidence and sign-off."""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet.application.checklist_service import ChecklistService
from afet.application.project_service import ProjectService
from afet.domain.enums import ChecklistItemStatus, ChecklistType
from afet.domain.validation import ValidationError
from afet.ui.dialogs.checklist_dialogs import ChecklistDialog, ItemResultDialog, SignOffDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader

ITEM_STATUS_COLORS = {
    ChecklistItemStatus.PASS.value: PALETTE.green,
    ChecklistItemStatus.FAIL.value: PALETTE.red,
    ChecklistItemStatus.WARNING.value: PALETTE.orange,
    ChecklistItemStatus.NOT_TESTED.value: PALETTE.text_dim,
    ChecklistItemStatus.NOT_VERIFIED.value: PALETTE.purple,
    ChecklistItemStatus.NOT_APPLICABLE.value: PALETTE.text_dim,
    ChecklistItemStatus.WAIVED.value: PALETTE.cyan,
}


class ChecklistPage(QWidget):
    """Acceptance checklist manager."""

    data_changed = pyqtSignal()

    def __init__(self, service: ChecklistService, projects: ProjectService, parent=None):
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
                "FAT/SAT Checklist",
                "Acceptance checklists with evidence rules and sign-off — PASS requires evidence where the item demands it",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search checklists…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search, 1)

        self._type_filter = QComboBox()
        self._type_filter.addItem("All types", "")
        for checklist_type in ChecklistType:
            self._type_filter.addItem(checklist_type.value, checklist_type.value)
        self._type_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._type_filter)

        self._btn_new = QPushButton(qta.icon("fa5s.plus", color=PALETTE.text), "New Checklist")
        self._btn_new.clicked.connect(self._create_checklist)
        toolbar.addWidget(self._btn_new)

        self._btn_result = QPushButton(qta.icon("fa5s.edit", color=PALETTE.text), "Set Result")
        self._btn_result.clicked.connect(self._set_result)
        toolbar.addWidget(self._btn_result)

        self._btn_signoff = QPushButton(qta.icon("fa5s.signature", color=PALETTE.text), "Sign Off")
        self._btn_signoff.clicked.connect(self._sign_off)
        toolbar.addWidget(self._btn_signoff)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete")
        self._btn_delete.clicked.connect(self._delete_checklist)
        toolbar.addWidget(self._btn_delete)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("Checklists"))
        self._checklists_table = QTableWidget(0, 4)
        self._checklists_table.setHorizontalHeaderLabels(["Name", "Type", "Status", "Signed Off By"])
        self._checklists_table.setAlternatingRowColors(True)
        self._checklists_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._checklists_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._checklists_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._checklists_table.verticalHeader().setVisible(False)
        self._checklists_table.horizontalHeader().setStretchLastSection(True)
        self._checklists_table.itemSelectionChanged.connect(self._on_checklist_selected)
        left_layout.addWidget(self._checklists_table, 1)
        self._checklists_empty = EmptyState(
            "No checklists yet",
            "Create a FAT/SAT checklist from a built-in template to start acceptance testing.",
            icon=qta.icon("fa5s.clipboard-check", color=PALETTE.text_dim),
        )
        left_layout.addWidget(self._checklists_empty, 1)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("Checklist Items"))
        self._items_table = QTableWidget(0, 6)
        self._items_table.setHorizontalHeaderLabels(
            ["Item", "Description", "Expected", "Status", "Evidence", "By"]
        )
        self._items_table.setAlternatingRowColors(True)
        self._items_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._items_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._items_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._items_table.verticalHeader().setVisible(False)
        self._items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._items_table.horizontalHeader().setStretchLastSection(True)
        self._items_table.itemSelectionChanged.connect(self._update_buttons)
        right_layout.addWidget(self._items_table, 1)

        self._summary_label = QLabel("")
        self._summary_label.setObjectName("CardCaption")
        right_layout.addWidget(self._summary_label)
        splitter.addWidget(right)

        splitter.setSizes([520, 620])
        layout.addWidget(splitter, 1)

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        checklists = self._service.list_checklists(
            text=self._search.text(),
            checklist_type=self._type_filter.currentData() or "",
        )
        self._checklists_table.setRowCount(len(checklists))
        for row, checklist in enumerate(checklists):
            values = [checklist.name, checklist.checklist_type, checklist.status, checklist.signed_off_by]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, checklist.id)
                if column == 2:
                    color = PALETTE.green if checklist.status == "SIGNED_OFF" else PALETTE.text
                    item.setForeground(QColor(color))
                self._checklists_table.setItem(row, column, item)

        has_checklists = self._checklists_table.rowCount() > 0
        self._checklists_table.setVisible(has_checklists)
        self._checklists_empty.setVisible(not has_checklists)
        self._update_buttons()
        self._refresh_items()

    def _selected_checklist_id(self) -> int | None:
        row = self._checklists_table.currentRow()
        if row < 0:
            return None
        item = self._checklists_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _refresh_items(self) -> None:
        checklist_id = self._selected_checklist_id()
        items = self._service.list_items(checklist_id) if checklist_id is not None else []
        self._items_table.setRowCount(len(items))
        for row, item in enumerate(items):
            values = [
                item.item_id,
                item.description,
                item.expected_result,
                item.status,
                item.evidence_path,
                item.responsible_person,
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value or "")
                if column == 0:
                    cell.setData(Qt.ItemDataRole.UserRole, item.id)
                if column == 3:
                    cell.setForeground(QColor(ITEM_STATUS_COLORS.get(item.status, PALETTE.text)))
                self._items_table.setItem(row, column, cell)

        if checklist_id is not None:
            counts = self._service.summary(checklist_id)
            parts = [f"{status}: {count}" for status, count in counts.items() if count]
            self._summary_label.setText("  |  ".join(parts) if parts else "No items")
        else:
            self._summary_label.setText("")
        self._update_buttons()

    def _update_buttons(self) -> None:
        checklist_id = self._selected_checklist_id()
        has_checklist = checklist_id is not None
        has_item = self._items_table.currentRow() >= 0
        signed_off = False
        if has_checklist:
            checklist = self._service.get_checklist(checklist_id)
            signed_off = checklist is not None and checklist.status == "SIGNED_OFF"
        self._btn_result.setEnabled(has_item and not signed_off)
        self._btn_signoff.setEnabled(has_checklist and not signed_off)
        self._btn_delete.setEnabled(has_checklist)

    def _on_checklist_selected(self) -> None:
        self._refresh_items()

    def _selected_item(self):
        row = self._items_table.currentRow()
        if row < 0:
            return None
        checklist_id = self._selected_checklist_id()
        if checklist_id is None:
            return None
        item_id = self._items_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return next((item for item in self._service.list_items(checklist_id) if item.id == item_id), None)

    # -- actions ---------------------------------------------------------
    def _create_checklist(self) -> None:
        machines = [(m.id, m.name) for m in self._projects.list_machines()]
        dialog = ChecklistDialog(machines=machines, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        name, checklist_type, machine_id, description = dialog.get_values()
        try:
            self._service.create_checklist(name, checklist_type, machine_id, description)
        except ValidationError as error:
            QMessageBox.warning(self, "New Checklist", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors
            QMessageBox.critical(self, "New Checklist", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _set_result(self) -> None:
        item = self._selected_item()
        if item is None:
            return
        dialog = ItemResultDialog(item, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            self._service.set_item_result(item.id, **dialog.get_values())
        except ValidationError as error:
            QMessageBox.warning(self, "Set Result", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Set Result", str(error))
            return
        self._refresh_items()
        self.data_changed.emit()

    def _sign_off(self) -> None:
        checklist_id = self._selected_checklist_id()
        if checklist_id is None:
            return
        checklist = self._service.get_checklist(checklist_id)
        if checklist is None:
            return
        dialog = SignOffDialog(checklist.name, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            self._service.sign_off(checklist_id, dialog.get_values())
        except ValidationError as error:
            QMessageBox.warning(self, "Sign Off", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Sign Off", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _delete_checklist(self) -> None:
        checklist_id = self._selected_checklist_id()
        if checklist_id is None:
            return
        answer = QMessageBox.question(
            self, "Delete Checklist", "Soft-delete this checklist and all its items?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_checklist(checklist_id)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Delete Checklist", str(error))
            return
        self.refresh()
        self.data_changed.emit()
