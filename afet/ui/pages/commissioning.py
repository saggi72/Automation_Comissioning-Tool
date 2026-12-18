"""Commissioning page: I/O list import, test recording, filtering and export.

Baseline is read-only with respect to real hardware: this page only stores and
checks data. It never activates outputs on a real machine.
"""

from __future__ import annotations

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
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet.application.io_service import IoService
from afet.application.project_service import ProjectService
from afet.domain.enums import IoTestStatus, IoType
from afet.domain.validation import ValidationError
from afet.ui.dialogs.io_test_dialog import RecordTestDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader

COLUMNS = [
    "Tag",
    "Description",
    "Type",
    "PLC Address",
    "Terminal",
    "Module",
    "Channel",
    "Device",
    "Expected",
    "Actual",
    "Unit",
    "Status",
    "Comment",
]

STATUS_COLORS = {
    IoTestStatus.PASS.value: PALETTE.green,
    IoTestStatus.FAIL.value: PALETTE.red,
    IoTestStatus.WARNING.value: PALETTE.orange,
    IoTestStatus.NOT_TESTED.value: PALETTE.text_dim,
    IoTestStatus.NOT_VERIFIED.value: PALETTE.purple,
    IoTestStatus.NOT_APPLICABLE.value: PALETTE.text_dim,
}


class CommissioningPage(QWidget):
    """I/O commissioning manager."""

    data_changed = pyqtSignal()

    def __init__(self, io_service: IoService, project_service: ProjectService, parent=None):
        super().__init__(parent)
        self._io = io_service
        self._projects = project_service
        self._build_ui()
        self.refresh_stations()

    # -- UI --------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "I/O Commissioning",
                "Import I/O lists, record test results and export commissioning data (read-only baseline)",
            )
        )

        # station row
        station_row = QHBoxLayout()
        station_row.setSpacing(8)
        station_row.addWidget(QLabel("Station:"))
        self._station_combo = QComboBox()
        self._station_combo.setMinimumWidth(420)
        self._station_combo.currentIndexChanged.connect(self._on_station_changed)
        station_row.addWidget(self._station_combo, 1)

        self._btn_import = QPushButton(qta.icon("fa5s.file-import", color=PALETTE.text), "Import I/O List…")
        self._btn_import.setToolTip("Import CSV or Excel I/O list into the selected station")
        self._btn_import.clicked.connect(self._import_list)
        station_row.addWidget(self._btn_import)

        self._btn_export = QPushButton(qta.icon("fa5s.file-export", color=PALETTE.text), "Export All…")
        self._btn_export.setToolTip("Export all I/O points of the selected station with test results to CSV or Excel")
        self._btn_export.clicked.connect(self._export_results)
        station_row.addWidget(self._btn_export)
        layout.addLayout(station_row)

        # filter row
        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search tag, description or PLC address…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh_table)
        filter_row.addWidget(self._search, 1)

        self._type_filter = QComboBox()
        self._type_filter.addItem("All types", "")
        for io_type in IoType:
            self._type_filter.addItem(io_type.value, io_type.value)
        self._type_filter.currentIndexChanged.connect(self.refresh_table)
        filter_row.addWidget(self._type_filter)

        self._module_filter = QComboBox()
        self._module_filter.addItem("All modules", "")
        self._module_filter.currentIndexChanged.connect(self.refresh_table)
        filter_row.addWidget(self._module_filter)

        self._status_filter = QComboBox()
        self._status_filter.addItem("All statuses", "")
        for status in IoTestStatus:
            self._status_filter.addItem(status.value, status.value)
        self._status_filter.currentIndexChanged.connect(self.refresh_table)
        filter_row.addWidget(self._status_filter)
        layout.addLayout(filter_row)

        # action row
        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self._btn_test = QPushButton(qta.icon("fa5s.vial", color=PALETTE.text), "Record Test…")
        self._btn_test.setToolTip("Record a test result for the selected I/O point")
        self._btn_test.clicked.connect(self._record_test)
        action_row.addWidget(self._btn_test)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete Point")
        self._btn_delete.setObjectName("DangerButton")
        self._btn_delete.clicked.connect(self._delete_point)
        action_row.addWidget(self._btn_delete)
        action_row.addStretch(1)
        self._summary_label = QLabel("")
        self._summary_label.setObjectName("CardCaption")
        action_row.addWidget(self._summary_label)
        layout.addLayout(action_row)

        # table
        self._table = QTableWidget(0, len(COLUMNS))
        self._table.setHorizontalHeaderLabels(COLUMNS)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.doubleClicked.connect(self._record_test)
        layout.addWidget(self._table, 1)

        self._empty = EmptyState(
            "No I/O points",
            "Import an I/O list (CSV or Excel) to begin commissioning.",
            qta.icon("fa5s.tasks", color=PALETTE.text_dim),
        )
        layout.addWidget(self._empty, 1)

    # -- data ------------------------------------------------------------
    def refresh_stations(self) -> None:
        current = self._station_combo.currentData()
        self._station_combo.blockSignals(True)
        self._station_combo.clear()
        paths = self._projects.list_station_paths()
        if not paths:
            self._station_combo.addItem("No stations — create one in Project Manager", None)
        else:
            for station_id, path in paths:
                self._station_combo.addItem(path, station_id)
        self._station_combo.blockSignals(False)
        if current is not None:
            index = self._station_combo.findData(current)
            if index >= 0:
                self._station_combo.setCurrentIndex(index)
        self._on_station_changed()

    def _current_station_id(self) -> int | None:
        return self._station_combo.currentData()

    def _on_station_changed(self) -> None:
        station_id = self._current_station_id()
        self._module_filter.blockSignals(True)
        self._module_filter.clear()
        self._module_filter.addItem("All modules", "")
        if station_id is not None:
            for module in self._io.list_modules(station_id):
                self._module_filter.addItem(module, module)
        self._module_filter.blockSignals(False)
        self.refresh_table()

    def refresh_table(self) -> None:
        station_id = self._current_station_id()
        points = []
        if station_id is not None:
            points = self._io.list_points(
                station_id=station_id,
                text=self._search.text(),
                io_type=self._type_filter.currentData() or "",
                module=self._module_filter.currentData() or "",
                status=self._status_filter.currentData() or "",
            )

        device_names = {d.id: d.device_id for d in self._projects.list_devices()}
        self._table.setRowCount(len(points))
        for row, point in enumerate(points):
            values = [
                point.tag,
                point.description,
                point.io_type,
                point.plc_address,
                point.terminal,
                point.module,
                point.channel,
                device_names.get(point.device_id, "") if point.device_id else "",
                point.expected_state,
                point.actual_state,
                point.unit,
                point.test_status,
                point.comment,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, point.id)
                if column == 11:
                    color = STATUS_COLORS.get(point.test_status, PALETTE.text)
                    item.setForeground(QColor(color))
                self._table.setItem(row, column, item)

        has_points = self._table.rowCount() > 0
        self._table.setVisible(has_points)
        self._empty.setVisible(not has_points)
        self._btn_test.setEnabled(has_points)
        self._btn_delete.setEnabled(has_points)
        self._btn_export.setEnabled(station_id is not None)

        if station_id is not None:
            counts = self._io.summary(station_id)
            parts = [f"{status}: {count}" for status, count in counts.items() if count]
            self._summary_label.setText("  |  ".join(parts) if parts else "No points")
        else:
            self._summary_label.setText("")

    def _selected_point_id(self) -> int | None:
        row = self._table.currentRow()
        if row < 0:
            return None
        item = self._table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # -- actions ---------------------------------------------------------
    def _import_list(self) -> None:
        station_id = self._current_station_id()
        if station_id is None:
            QMessageBox.information(self, "Import", "Select a station first.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Import I/O List", "", "I/O Lists (*.csv *.xlsx *.xlsm);;CSV (*.csv);;Excel (*.xlsx *.xlsm)"
        )
        if not path:
            return
        try:
            result = self._io.import_io_list(station_id, path)
        except ValidationError as error:
            QMessageBox.warning(self, "Import", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Import Error", str(error))
            return

        message = f"Imported: {result.created} created, {result.updated} updated."
        if result.errors:
            preview = "\n".join(result.errors[:10])
            more = f"\n… and {len(result.errors) - 10} more" if len(result.errors) > 10 else ""
            QMessageBox.warning(self, "Import finished with errors", f"{message}\n\n{preview}{more}")
        else:
            self.window().statusBar().showMessage(message, 5000)
        self._on_station_changed()
        self.data_changed.emit()

    def _export_results(self) -> None:
        station_id = self._current_station_id()
        if station_id is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export I/O Results", "io_results.csv", "CSV (*.csv);;Excel (*.xlsx)"
        )
        if not path:
            return
        try:
            count = self._io.export_results(path, station_id=station_id)
        except ValidationError as error:
            QMessageBox.warning(self, "Export", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Export Error", str(error))
            return
        self.window().statusBar().showMessage(f"Exported {count} I/O points", 5000)

    def _record_test(self) -> None:
        point_id = self._selected_point_id()
        if point_id is None:
            return
        point = self._io.get_point(point_id)
        if point is None:
            return
        dialog = RecordTestDialog(point, parent=self)
        if not dialog.exec():
            return
        values = dialog.values()
        try:
            self._io.record_test(
                point_id,
                status=values["status"],
                actual_value=values["actual_value"],
                comment=values["comment"],
                tested_by=values["tested_by"],
                evidence_path=values["evidence_path"],
            )
        except ValidationError as error:
            QMessageBox.warning(self, "Validation", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Error", str(error))
            return
        self.refresh_table()
        self.data_changed.emit()

    def _delete_point(self) -> None:
        point_id = self._selected_point_id()
        if point_id is None:
            return
        row = self._table.currentRow()
        tag = self._table.item(row, 0).text() if self._table.item(row, 0) else str(point_id)
        answer = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete I/O point '{tag}'?\n\nThis is a soft delete: data is kept in the database and hidden from lists.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._io.delete_point(point_id)
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Error", str(error))
            return
        self.refresh_table()
        self.data_changed.emit()
