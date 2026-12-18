"""Devices page: searchable, filterable device inventory table."""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet.application.project_service import ProjectService
from afet.config import AppPaths
from afet.domain.enums import DeviceType
from afet.domain.validation import ValidationError
from afet.ui.dialogs.device_details import DeviceDetailsDialog
from afet.ui.dialogs.entity_dialogs import DeviceDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import SectionHeader

COLUMNS = [
    "Device ID",
    "Name",
    "Type",
    "Manufacturer",
    "Model",
    "Serial",
    "Firmware",
    "IP Address",
    "Protocol",
    "Location",
]


class DevicesPage(QWidget):
    """Device inventory with text search and type filter."""

    data_changed = pyqtSignal()

    def __init__(self, service: ProjectService, paths: AppPaths, parent=None):
        super().__init__(parent)
        self._service = service
        self._paths = paths
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(SectionHeader("Device Inventory", "All registered devices across the plant hierarchy"))

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search by name, device ID, manufacturer or model…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search, 1)

        self._type_filter = QComboBox()
        self._type_filter.addItem("All types", "")
        for device_type in DeviceType:
            self._type_filter.addItem(device_type.value, device_type.value)
        self._type_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._type_filter)

        self._btn_edit = QPushButton(qta.icon("fa5s.pen", color=PALETTE.text), "Edit")
        self._btn_edit.clicked.connect(self._edit_selected)
        toolbar.addWidget(self._btn_edit)

        self._btn_details = QPushButton(qta.icon("fa5s.info-circle", color=PALETTE.text), "Details")
        self._btn_details.setToolTip("Documents and maintenance history")
        self._btn_details.clicked.connect(self._show_details)
        toolbar.addWidget(self._btn_details)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete")
        self._btn_delete.setObjectName("DangerButton")
        self._btn_delete.clicked.connect(self._delete_selected)
        toolbar.addWidget(self._btn_delete)
        layout.addLayout(toolbar)

        self._table = QTableWidget(0, len(COLUMNS))
        self._table.setHorizontalHeaderLabels(COLUMNS)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.doubleClicked.connect(self._edit_selected)
        layout.addWidget(self._table, 1)

        self._count_label = QLabel("0 devices")
        self._count_label.setObjectName("CardCaption")
        layout.addWidget(self._count_label)

    def refresh(self) -> None:
        text = self._search.text()
        device_type = self._type_filter.currentData() or ""
        devices = self._service.search_devices(text=text, device_type=device_type)
        self._table.setRowCount(len(devices))
        for row, device in enumerate(devices):
            values = [
                device.device_id,
                device.name,
                device.device_type,
                device.manufacturer,
                device.model,
                device.serial_number,
                device.firmware_version,
                device.ip_address,
                device.protocol,
                device.location,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, device.id)
                self._table.setItem(row, column, item)
        self._count_label.setText(f"{len(devices)} device(s)")

    def _selected_device_id(self) -> int | None:
        row = self._table.currentRow()
        if row < 0:
            return None
        item = self._table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _show_details(self) -> None:
        device_id = self._selected_device_id()
        if device_id is None:
            return
        device = next((d for d in self._service.list_devices() if d.id == device_id), None)
        if device is None:
            return
        DeviceDetailsDialog(self._service, self._paths, device, parent=self).exec()

    def _edit_selected(self) -> None:
        device_id = self._selected_device_id()
        if device_id is None:
            return
        device = next((d for d in self._service.list_devices() if d.id == device_id), None)
        if device is None:
            return
        dialog = DeviceDialog(device, parent=self)
        if dialog.exec():
            updated = dialog.get_entity(device)
            try:
                self._service.update_device(updated)
            except ValidationError as error:
                QMessageBox.warning(self, "Validation", "\n".join(error.errors))
                return
            except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
                QMessageBox.critical(self, "Error", str(error))
                return
            self.refresh()
            self.data_changed.emit()

    def _delete_selected(self) -> None:
        device_id = self._selected_device_id()
        if device_id is None:
            return
        row = self._table.currentRow()
        name = self._table.item(row, 1).text() if self._table.item(row, 1) else str(device_id)
        answer = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete device '{name}'?\n\nThis is a soft delete: data is kept in the database and hidden from lists.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_device(device_id)
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Error", str(error))
            return
        self.refresh()
        self.data_changed.emit()
