"""Backup & Version Manager page: backups, version history, verify, compare."""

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
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from afet.application.backup_service import BackupService
from afet.application.project_service import ProjectService
from afet.domain.enums import BackupCategory
from afet.domain.validation import ValidationError
from afet.ui.dialogs.backup_dialogs import BackupDialog, ImportVersionDialog
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader


def _format_size(size: int) -> str:
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    if size >= 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size} B"


class BackupPage(QWidget):
    """Backup manager: import, version history, verification and comparison."""

    data_changed = pyqtSignal()

    def __init__(self, service: BackupService, projects: ProjectService, parent=None):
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
                "Backup & Version Manager",
                "Import backups, track versions with SHA-256 hashes, verify and compare — restore is manual only",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search backups…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self.refresh)
        toolbar.addWidget(self._search, 1)

        self._category_filter = QComboBox()
        self._category_filter.addItem("All categories", "")
        for category in BackupCategory:
            self._category_filter.addItem(category.value, category.value)
        self._category_filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._category_filter)

        self._btn_new = QPushButton(qta.icon("fa5s.plus", color=PALETTE.text), "New Backup")
        self._btn_new.clicked.connect(self._create_backup)
        toolbar.addWidget(self._btn_new)

        self._btn_import = QPushButton(qta.icon("fa5s.file-import", color=PALETTE.text), "Import Version…")
        self._btn_import.clicked.connect(self._import_version)
        toolbar.addWidget(self._btn_import)

        self._btn_verify = QPushButton(qta.icon("fa5s.check-circle", color=PALETTE.text), "Verify")
        self._btn_verify.clicked.connect(self._verify_version)
        toolbar.addWidget(self._btn_verify)

        self._btn_compare = QPushButton(qta.icon("fa5s.code-branch", color=PALETTE.text), "Compare")
        self._btn_compare.clicked.connect(self._compare_versions)
        toolbar.addWidget(self._btn_compare)

        self._btn_checklist = QPushButton(qta.icon("fa5s.clipboard-list", color=PALETTE.text), "Restore Checklist")
        self._btn_checklist.clicked.connect(self._show_checklist)
        toolbar.addWidget(self._btn_checklist)

        self._btn_delete = QPushButton(qta.icon("fa5s.trash-alt", color=PALETTE.red), "Delete")
        self._btn_delete.clicked.connect(self._delete_backup)
        toolbar.addWidget(self._btn_delete)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("Backups"))
        self._backups_table = QTableWidget(0, 4)
        self._backups_table.setHorizontalHeaderLabels(["Name", "Category", "Machine", "Versions"])
        self._backups_table.setAlternatingRowColors(True)
        self._backups_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._backups_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._backups_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._backups_table.verticalHeader().setVisible(False)
        self._backups_table.horizontalHeader().setStretchLastSection(True)
        self._backups_table.itemSelectionChanged.connect(self._on_backup_selected)
        left_layout.addWidget(self._backups_table, 1)
        self._backups_empty = EmptyState(
            "No backups yet",
            "Create a backup entry, then import files to build its version history.",
            icon=qta.icon("fa5s.database", color=PALETTE.text_dim),
        )
        left_layout.addWidget(self._backups_empty, 1)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("Version History"))
        self._versions_table = QTableWidget(0, 7)
        self._versions_table.setHorizontalHeaderLabels(
            ["Version", "File", "SHA-256", "Size", "By", "Created", "Notes"]
        )
        self._versions_table.setAlternatingRowColors(True)
        self._versions_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._versions_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._versions_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._versions_table.verticalHeader().setVisible(False)
        self._versions_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._versions_table.horizontalHeader().setStretchLastSection(True)
        self._versions_table.itemSelectionChanged.connect(self._update_buttons)
        right_layout.addWidget(self._versions_table, 1)

        self._result_log = QPlainTextEdit()
        self._result_log.setReadOnly(True)
        self._result_log.setMaximumBlockCount(300)
        self._result_log.setFixedHeight(110)
        right_layout.addWidget(self._result_log)
        splitter.addWidget(right)

        splitter.setSizes([520, 620])
        layout.addWidget(splitter, 1)

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        backups = self._service.list_backups(
            text=self._search.text(),
            category=self._category_filter.currentData() or "",
        )
        machine_names = {m.id: m.name for m in self._projects.list_machines()}
        self._backups_table.setRowCount(len(backups))
        for row, backup in enumerate(backups):
            versions = self._service.list_versions(backup.id)
            values = [
                backup.name,
                backup.category,
                machine_names.get(backup.machine_id, "") if backup.machine_id else "",
                str(len(versions)),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, backup.id)
                self._backups_table.setItem(row, column, item)

        has_backups = self._backups_table.rowCount() > 0
        self._backups_table.setVisible(has_backups)
        self._backups_empty.setVisible(not has_backups)
        self._update_buttons()
        self._refresh_versions()

    def _selected_backup_id(self) -> int | None:
        row = self._backups_table.currentRow()
        if row < 0:
            return None
        item = self._backups_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _refresh_versions(self) -> None:
        backup_id = self._selected_backup_id()
        versions = self._service.list_versions(backup_id) if backup_id is not None else []
        self._versions_table.setRowCount(len(versions))
        for row, version in enumerate(versions):
            created = version.created_at.strftime("%Y-%m-%d %H:%M") if version.created_at else ""
            values = [
                f"v{version.version_number}",
                version.file_name,
                version.file_hash[:16] + "…",
                _format_size(version.file_size),
                version.created_by,
                created,
                version.notes,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, version.id)
                if column == 2:
                    item.setToolTip(version.file_hash)
                self._versions_table.setItem(row, column, item)
        self._update_buttons()

    def _update_buttons(self) -> None:
        has_backup = self._selected_backup_id() is not None
        selected_versions = len(self._versions_table.selectedItems())
        self._btn_import.setEnabled(has_backup)
        self._btn_delete.setEnabled(has_backup)
        self._btn_verify.setEnabled(selected_versions > 0)
        self._btn_compare.setEnabled(selected_versions > 0)
        self._btn_checklist.setEnabled(selected_versions > 0)

    def _on_backup_selected(self) -> None:
        self._refresh_versions()

    def _selected_version_ids(self) -> list[int]:
        rows = sorted({index.row() for index in self._versions_table.selectedIndexes()})
        ids = []
        for row in rows:
            item = self._versions_table.item(row, 0)
            if item is not None:
                ids.append(item.data(Qt.ItemDataRole.UserRole))
        return ids

    # -- actions ---------------------------------------------------------
    def _create_backup(self) -> None:
        machines = [(m.id, m.name) for m in self._projects.list_machines()]
        devices = [(d.id, f"{d.device_id} — {d.name}") for d in self._projects.list_devices()]
        dialog = BackupDialog(machines=machines, devices=devices, parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        entity = dialog.get_entity()
        try:
            self._service.create_backup(
                entity.name,
                entity.category,
                entity.machine_id,
                entity.device_id,
                entity.description,
            )
        except ValidationError as error:
            QMessageBox.warning(self, "New Backup", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001 - surface unexpected errors
            QMessageBox.critical(self, "New Backup", str(error))
            return
        self.refresh()
        self.data_changed.emit()

    def _import_version(self) -> None:
        backup_id = self._selected_backup_id()
        if backup_id is None:
            QMessageBox.information(self, "Import Version", "Select a backup first.")
            return
        dialog = ImportVersionDialog(self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        file_path, notes, created_by = dialog.get_values()
        if not file_path:
            QMessageBox.warning(self, "Import Version", "Select a file to import.")
            return
        try:
            version = self._service.import_version(backup_id, file_path, notes, created_by)
        except ValidationError as error:
            QMessageBox.warning(self, "Import Version", "\n".join(error.errors))
            return
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Import Version", str(error))
            return
        self._result_log.appendPlainText(
            f"Imported v{version.version_number}: {version.file_name} "
            f"({_format_size(version.file_size)}, SHA-256 {version.file_hash[:16]}…)"
        )
        self.refresh()
        self.data_changed.emit()

    def _verify_version(self) -> None:
        ids = self._selected_version_ids()
        if not ids:
            return
        for version_id in ids:
            try:
                result = self._service.verify_version(version_id)
            except ValidationError as error:
                QMessageBox.warning(self, "Verify", "\n".join(error.errors))
                return
            self._result_log.appendPlainText(f"Verify v#{version_id}: {result.status} — {result.message}")

    def _compare_versions(self) -> None:
        ids = self._selected_version_ids()
        if len(ids) != 2:
            QMessageBox.information(self, "Compare", "Select exactly two versions to compare.")
            return
        try:
            result = self._service.compare_versions(ids[0], ids[1])
        except ValidationError as error:
            QMessageBox.warning(self, "Compare", "\n".join(error.errors))
            return
        self._result_log.appendPlainText(
            f"Compare v#{result.version_a} vs v#{result.version_b}: {result.message} "
            f"(sizes {_format_size(result.size_a)} / {_format_size(result.size_b)})"
        )
        for line in result.diff_lines[:60]:
            self._result_log.appendPlainText(line.rstrip("\n"))

    def _show_checklist(self) -> None:
        ids = self._selected_version_ids()
        if not ids:
            return
        try:
            steps = self._service.restore_checklist(ids[0])
        except ValidationError as error:
            QMessageBox.warning(self, "Restore Checklist", "\n".join(error.errors))
            return
        QMessageBox.information(
            self,
            "Restore Checklist (manual)",
            "AFET never restores automatically. Follow these steps in the vendor tool:\n\n" + "\n".join(steps),
        )

    def _delete_backup(self) -> None:
        backup_id = self._selected_backup_id()
        if backup_id is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete Backup",
            "Soft-delete this backup and all its versions?\nThe files stay on disk; history is hidden.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_backup(backup_id)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Delete Backup", str(error))
            return
        self.refresh()
        self.data_changed.emit()
