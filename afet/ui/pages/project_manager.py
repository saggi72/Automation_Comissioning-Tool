"""Project Manager page: tree-based CRUD for the plant hierarchy.

Project → Plant → Production Line → Machine → Station → Device.
"""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet.application.project_service import ProjectService
from afet.domain.validation import ValidationError
from afet.ui.dialogs.entity_dialogs import (
    DeviceDialog,
    LineDialog,
    MachineDialog,
    PlantDialog,
    ProjectDialog,
    StationDialog,
)
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import SectionHeader

NODE_PROJECT = "project"
NODE_PLANT = "plant"
NODE_LINE = "line"
NODE_MACHINE = "machine"
NODE_STATION = "station"
NODE_DEVICE = "device"


class ProjectManagerPage(QWidget):
    """Manage the full plant hierarchy with a tree and detail panel."""

    data_changed = pyqtSignal()

    def __init__(self, service: ProjectService, parent=None):
        super().__init__(parent)
        self._service = service
        self._build_ui()
        self.refresh()

    # -- UI --------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader("Project Manager", "Plant → Production Line → Machine → Station → Device")
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._btn_new_project = self._tool_button("New Project", "fa5s.plus", self._new_project)
        self._btn_new_plant = self._tool_button("New Plant", "fa5s.plus", self._new_plant)
        self._btn_new_line = self._tool_button("New Line", "fa5s.plus", self._new_line)
        self._btn_new_machine = self._tool_button("New Machine", "fa5s.plus", self._new_machine)
        self._btn_new_station = self._tool_button("New Station", "fa5s.plus", self._new_station)
        self._btn_new_device = self._tool_button("New Device", "fa5s.plus", self._new_device)
        self._btn_edit = self._tool_button("Edit", "fa5s.pen", self._edit_selected)
        self._btn_delete = self._tool_button("Delete", "fa5s.trash-alt", self._delete_selected, danger=True)
        for button in (
            self._btn_new_project,
            self._btn_new_plant,
            self._btn_new_line,
            self._btn_new_machine,
            self._btn_new_station,
            self._btn_new_device,
            self._btn_edit,
            self._btn_delete,
        ):
            toolbar.addWidget(button)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["Name", "Type", "Details"])
        self._tree.setColumnWidth(0, 240)
        self._tree.setColumnWidth(1, 110)
        self._tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._tree.itemSelectionChanged.connect(self._update_buttons)
        splitter.addWidget(self._tree)

        detail_frame = QFrame()
        detail_frame.setObjectName("Card")
        detail_layout = QVBoxLayout(detail_frame)
        detail_layout.setContentsMargins(16, 12, 16, 12)
        detail_title = QLabel("Details")
        detail_title.setObjectName("CardTitle")
        detail_layout.addWidget(detail_title)
        self._detail_form = QFormLayout()
        self._detail_form.setSpacing(8)
        detail_layout.addLayout(self._detail_form)
        detail_layout.addStretch(1)
        splitter.addWidget(detail_frame)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)

    @staticmethod
    def _tool_button(text: str, icon_name: str, slot, danger: bool = False) -> QPushButton:
        button = QPushButton(qta.icon(icon_name, color=PALETTE.red if danger else PALETTE.text), text)
        if danger:
            button.setObjectName("DangerButton")
        button.clicked.connect(slot)
        return button

    # -- tree ------------------------------------------------------------
    def refresh(self) -> None:
        """Rebuild the tree from the database, preserving expansion state."""
        expanded = self._expanded_keys()
        selected = self._selected_key()
        self._tree.clear()

        for project in self._service.list_projects():
            project_item = self._make_item(project.name, "Project", project.description, NODE_PROJECT, project.id)
            self._tree.addTopLevelItem(project_item)
            for plant in self._service.list_plants(project.id):
                plant_item = self._make_item(
                    plant.name, "Plant", plant.location or plant.description, NODE_PLANT, plant.id
                )
                project_item.addChild(plant_item)
                for line in self._service.list_lines(plant.id):
                    line_item = self._make_item(line.name, "Line", line.description, NODE_LINE, line.id)
                    plant_item.addChild(line_item)
                    for machine in self._service.list_machines(line.id):
                        machine_item = self._make_item(
                            machine.name,
                            "Machine",
                            " ".join(filter(None, [machine.manufacturer, machine.model])),
                            NODE_MACHINE,
                            machine.id,
                        )
                        line_item.addChild(machine_item)
                        for station in self._service.list_stations(machine.id):
                            station_item = self._make_item(
                                station.name, "Station", station.description, NODE_STATION, station.id
                            )
                            machine_item.addChild(station_item)
                            for device in self._service.list_devices(station.id):
                                device_item = self._make_item(
                                    f"{device.device_id} — {device.name}",
                                    device.device_type,
                                    device.ip_address or device.protocol,
                                    NODE_DEVICE,
                                    device.id,
                                )
                                station_item.addChild(device_item)

        self._restore_state(expanded, selected)
        self._update_buttons()

    def _make_item(self, name: str, type_label: str, details: str, kind: str, entity_id: int) -> QTreeWidgetItem:
        item = QTreeWidgetItem([name, type_label, details or ""])
        item.setData(0, Qt.ItemDataRole.UserRole, (kind, entity_id))
        return item

    def _expanded_keys(self) -> set[tuple[str, int]]:
        keys: set[tuple[str, int]] = set()

        def walk(item: QTreeWidgetItem) -> None:
            if item.isExpanded():
                keys.add(item.data(0, Qt.ItemDataRole.UserRole))
            for i in range(item.childCount()):
                walk(item.child(i))

        for i in range(self._tree.topLevelItemCount()):
            walk(self._tree.topLevelItem(i))
        return keys

    def _restore_state(self, expanded: set[tuple[str, int]], selected: tuple[str, int] | None) -> None:
        def walk(item: QTreeWidgetItem) -> None:
            key = item.data(0, Qt.ItemDataRole.UserRole)
            if key in expanded:
                item.setExpanded(True)
            if key == selected:
                self._tree.setCurrentItem(item)
            for i in range(item.childCount()):
                walk(item.child(i))

        for i in range(self._tree.topLevelItemCount()):
            walk(self._tree.topLevelItem(i))

    def _selected_key(self) -> tuple[str, int] | None:
        item = self._tree.currentItem()
        if item is None:
            return None
        return item.data(0, Qt.ItemDataRole.UserRole)

    def _update_buttons(self) -> None:
        key = self._selected_key()
        kind = key[0] if key else None
        self._btn_new_plant.setEnabled(kind == NODE_PROJECT)
        self._btn_new_line.setEnabled(kind == NODE_PLANT)
        self._btn_new_machine.setEnabled(kind == NODE_LINE)
        self._btn_new_station.setEnabled(kind == NODE_MACHINE)
        self._btn_new_device.setEnabled(kind == NODE_STATION)
        self._btn_edit.setEnabled(key is not None)
        self._btn_delete.setEnabled(key is not None)
        self._show_details(key)

    def _show_details(self, key: tuple[str, int] | None) -> None:
        while self._detail_form.rowCount():
            self._detail_form.removeRow(0)
        if key is None:
            self._detail_form.addRow(QLabel("Select an item in the tree."))
            return
        kind, entity_id = key
        entity = self._load_entity(kind, entity_id)
        if entity is None:
            return
        for field_name in ("name", "device_id", "manufacturer", "model", "serial_number", "device_type",
                           "firmware_version", "ip_address", "protocol", "location", "description"):
            value = getattr(entity, field_name, None)
            if value:
                label = QLabel(str(value))
                label.setWordWrap(True)
                self._detail_form.addRow(field_name.replace("_", " ").title() + ":", label)

    def _load_entity(self, kind: str, entity_id: int):
        loaders = {
            NODE_PROJECT: lambda: next((p for p in self._service.list_projects() if p.id == entity_id), None),
            NODE_PLANT: lambda: next((p for p in self._service.list_plants() if p.id == entity_id), None),
            NODE_LINE: lambda: next((p for p in self._service.list_lines() if p.id == entity_id), None),
            NODE_MACHINE: lambda: next((p for p in self._service.list_machines() if p.id == entity_id), None),
            NODE_STATION: lambda: next((p for p in self._service.list_stations() if p.id == entity_id), None),
            NODE_DEVICE: lambda: next((p for p in self._service.list_devices() if p.id == entity_id), None),
        }
        loader = loaders.get(kind)
        return loader() if loader else None

    # -- actions ---------------------------------------------------------
    def _run(self, action, success_message: str) -> None:
        try:
            action()
        except ValidationError as error:
            QMessageBox.warning(self, "Validation", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors to the user
            QMessageBox.critical(self, "Error", str(error))
            return
        self.refresh()
        self.data_changed.emit()
        if success_message:
            self.window().statusBar().showMessage(success_message, 4000)

    def _new_project(self) -> None:
        dialog = ProjectDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            self._run(lambda: self._service.create_project(entity.name, entity.description), "Project created")

    def _new_plant(self) -> None:
        key = self._selected_key()
        if not key or key[0] != NODE_PROJECT:
            return
        dialog = PlantDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            self._run(
                lambda: self._service.create_plant(key[1], entity.name, entity.location, entity.description),
                "Plant created",
            )

    def _new_line(self) -> None:
        key = self._selected_key()
        if not key or key[0] != NODE_PLANT:
            return
        dialog = LineDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            self._run(lambda: self._service.create_line(key[1], entity.name, entity.description), "Line created")

    def _new_machine(self) -> None:
        key = self._selected_key()
        if not key or key[0] != NODE_LINE:
            return
        dialog = MachineDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            self._run(
                lambda: self._service.create_machine(
                    key[1], entity.name, entity.manufacturer, entity.model, entity.description
                ),
                "Machine created",
            )

    def _new_station(self) -> None:
        key = self._selected_key()
        if not key or key[0] != NODE_MACHINE:
            return
        dialog = StationDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            self._run(lambda: self._service.create_station(key[1], entity.name, entity.description), "Station created")

    def _new_device(self) -> None:
        key = self._selected_key()
        if not key or key[0] != NODE_STATION:
            return
        dialog = DeviceDialog(parent=self)
        if dialog.exec():
            entity = dialog.get_entity()
            entity.station_id = key[1]
            self._run(lambda: self._service.create_device(entity), "Device created")

    def _edit_selected(self) -> None:
        key = self._selected_key()
        if not key:
            return
        kind, entity_id = key
        entity = self._load_entity(kind, entity_id)
        if entity is None:
            return
        dialogs = {
            NODE_PROJECT: ProjectDialog,
            NODE_PLANT: PlantDialog,
            NODE_LINE: LineDialog,
            NODE_MACHINE: MachineDialog,
            NODE_STATION: StationDialog,
            NODE_DEVICE: DeviceDialog,
        }
        updaters = {
            NODE_PROJECT: self._service.update_project,
            NODE_PLANT: self._service.update_plant,
            NODE_LINE: self._service.update_line,
            NODE_MACHINE: self._service.update_machine,
            NODE_STATION: self._service.update_station,
            NODE_DEVICE: self._service.update_device,
        }
        dialog = dialogs[kind](entity, parent=self)
        if dialog.exec():
            updated = dialog.get_entity(entity)
            self._run(lambda: updaters[kind](updated), "Changes saved")

    def _delete_selected(self) -> None:
        key = self._selected_key()
        if not key:
            return
        kind, entity_id = key
        item = self._tree.currentItem()
        name = item.text(0) if item else str(entity_id)
        answer = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete '{name}'?\n\nThis is a soft delete: data is kept in the database and hidden from lists.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        deleters = {
            NODE_PROJECT: self._service.delete_project,
            NODE_PLANT: self._service.delete_plant,
            NODE_LINE: self._service.delete_line,
            NODE_MACHINE: self._service.delete_machine,
            NODE_STATION: self._service.delete_station,
            NODE_DEVICE: self._service.delete_device,
        }
        self._run(lambda: deleters[kind](entity_id), "Deleted")
