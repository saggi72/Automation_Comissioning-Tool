"""Create/edit dialogs for the project/machine hierarchy entities."""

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

from afet.domain.entities import (
    Device,
    Machine,
    Plant,
    ProductionLine,
    Project,
    Station,
)
from afet.domain.enums import DeviceType, Protocol


class _BaseDialog(QDialog):
    """Base dialog with a form layout and OK/Cancel buttons."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(420)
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


class ProjectDialog(_BaseDialog):
    def __init__(self, project: Project | None = None, parent=None):
        super().__init__("Edit Project" if project else "New Project", parent)
        self._name = self._add_line("Name *", project.name if project else "")
        self._description = self._add_text("Description", project.description if project else "")

    def get_entity(self, existing: Project | None = None) -> Project:
        project = existing or Project()
        project.name = self._name.text().strip()
        project.description = self._description.toPlainText().strip()
        return project


class PlantDialog(_BaseDialog):
    def __init__(self, plant: Plant | None = None, parent=None):
        super().__init__("Edit Plant" if plant else "New Plant", parent)
        self._name = self._add_line("Name *", plant.name if plant else "")
        self._location = self._add_line("Location", plant.location if plant else "")
        self._description = self._add_text("Description", plant.description if plant else "")

    def get_entity(self, existing: Plant | None = None) -> Plant:
        entity = existing or Plant()
        entity.name = self._name.text().strip()
        entity.location = self._location.text().strip()
        entity.description = self._description.toPlainText().strip()
        return entity


class LineDialog(_BaseDialog):
    def __init__(self, line: ProductionLine | None = None, parent=None):
        super().__init__("Edit Production Line" if line else "New Production Line", parent)
        self._name = self._add_line("Name *", line.name if line else "")
        self._description = self._add_text("Description", line.description if line else "")

    def get_entity(self, existing: ProductionLine | None = None) -> ProductionLine:
        entity = existing or ProductionLine()
        entity.name = self._name.text().strip()
        entity.description = self._description.toPlainText().strip()
        return entity


class MachineDialog(_BaseDialog):
    def __init__(self, machine: Machine | None = None, parent=None):
        super().__init__("Edit Machine" if machine else "New Machine", parent)
        self._name = self._add_line("Name *", machine.name if machine else "")
        self._manufacturer = self._add_line("Manufacturer", machine.manufacturer if machine else "")
        self._model = self._add_line("Model", machine.model if machine else "")
        self._description = self._add_text("Description", machine.description if machine else "")

    def get_entity(self, existing: Machine | None = None) -> Machine:
        entity = existing or Machine()
        entity.name = self._name.text().strip()
        entity.manufacturer = self._manufacturer.text().strip()
        entity.model = self._model.text().strip()
        entity.description = self._description.toPlainText().strip()
        return entity


class StationDialog(_BaseDialog):
    def __init__(self, station: Station | None = None, parent=None):
        super().__init__("Edit Station" if station else "New Station", parent)
        self._name = self._add_line("Name *", station.name if station else "")
        self._description = self._add_text("Description", station.description if station else "")

    def get_entity(self, existing: Station | None = None) -> Station:
        entity = existing or Station()
        entity.name = self._name.text().strip()
        entity.description = self._description.toPlainText().strip()
        return entity


class DeviceDialog(_BaseDialog):
    def __init__(self, device: Device | None = None, parent=None):
        super().__init__("Edit Device" if device else "New Device", parent)
        self.setMinimumWidth(520)
        self._device_id = self._add_line("Device ID *", device.device_id if device else "")
        self._name = self._add_line("Name *", device.name if device else "")
        self._manufacturer = self._add_line("Manufacturer", device.manufacturer if device else "")
        self._model = self._add_line("Model", device.model if device else "")
        self._serial = self._add_line("Serial Number", device.serial_number if device else "")
        self._firmware = self._add_line("Firmware Version", device.firmware_version if device else "")

        self._type = QComboBox()
        self._type.addItems([t.value for t in DeviceType])
        if device and device.device_type:
            index = self._type.findText(device.device_type)
            if index >= 0:
                self._type.setCurrentIndex(index)
            else:
                self._type.addItem(device.device_type)
                self._type.setCurrentText(device.device_type)
        self._form.addRow("Device Type", self._type)

        self._protocol = QComboBox()
        self._protocol.addItem("", "")
        self._protocol.addItems([p.value for p in Protocol])
        if device and device.protocol:
            index = self._protocol.findText(device.protocol)
            if index >= 0:
                self._protocol.setCurrentIndex(index)
            else:
                self._protocol.addItem(device.protocol)
                self._protocol.setCurrentText(device.protocol)
        self._form.addRow("Protocol", self._protocol)

        self._ip = self._add_line("IP Address", device.ip_address if device else "")
        self._location = self._add_line("Location", device.location if device else "")
        self._description = self._add_text("Description", device.description if device else "")

    def get_entity(self, existing: Device | None = None) -> Device:
        entity = existing or Device()
        entity.device_id = self._device_id.text().strip()
        entity.name = self._name.text().strip()
        entity.manufacturer = self._manufacturer.text().strip()
        entity.model = self._model.text().strip()
        entity.serial_number = self._serial.text().strip()
        entity.firmware_version = self._firmware.text().strip()
        entity.device_type = self._type.currentText()
        entity.protocol = self._protocol.currentText()
        entity.ip_address = self._ip.text().strip()
        entity.location = self._location.text().strip()
        entity.description = self._description.toPlainText().strip()
        return entity
