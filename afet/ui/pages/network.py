"""Network Diagnostic page: interfaces, ping, TCP port check, protocol adapters.

All operations are read-only. Ping runs in a worker thread so the UI stays
responsive.
"""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from afet.application.network_service import NetworkService
from afet.domain.adapters import AdapterCapability
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import SectionHeader

CAPABILITY_COLORS = {
    AdapterCapability.IMPLEMENTED.value: PALETTE.green,
    AdapterCapability.PARTIALLY_IMPLEMENTED.value: PALETTE.orange,
    AdapterCapability.SIMULATED.value: PALETTE.purple,
    AdapterCapability.NOT_AVAILABLE.value: PALETTE.text_dim,
    AdapterCapability.NOT_VERIFIED.value: PALETTE.orange,
}


class PingWorker(QThread):
    """Run a ping series off the UI thread.

    The worker is interruptible: ``requestInterruption()`` stops the series
    between attempts so the window can close without destroying a running
    thread.
    """

    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, service: NetworkService, host: str, count: int, timeout_ms: int, parent=None):
        super().__init__(parent)
        self._service = service
        self._host = host
        self._count = count
        self._timeout_ms = timeout_ms

    def run(self) -> None:
        try:
            result = self._service.ping_series(
                self._host,
                self._count,
                self._timeout_ms,
                should_stop=self.isInterruptionRequested,
            )
        except Exception as error:  # noqa: BLE001 - report to the UI thread
            self.failed.emit(str(error))
            return
        self.finished_ok.emit(result)


class NetworkPage(QWidget):
    """Industrial network diagnostics."""

    def __init__(self, service: NetworkService, parent=None):
        super().__init__(parent)
        self._service = service
        self._worker: PingWorker | None = None
        self._build_ui()
        self.refresh()

    def refresh(self) -> None:
        """Reload interfaces and adapters (called on navigation)."""
        self.refresh_interfaces()
        self.refresh_adapters()

    def shutdown(self) -> None:
        """Stop the ping worker before the window is destroyed."""
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.wait(5000)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.shutdown()
        super().closeEvent(event)

    # -- UI --------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "Network Diagnostic",
                "Read-only network diagnostics: interfaces, ping, TCP ports and protocol adapter status",
            )
        )

        tabs = QTabWidget()
        tabs.addTab(self._build_interfaces_tab(), "Interfaces")
        tabs.addTab(self._build_ping_tab(), "Ping")
        tabs.addTab(self._build_port_tab(), "TCP Port Check")
        tabs.addTab(self._build_adapters_tab(), "Protocol Adapters")
        layout.addWidget(tabs, 1)

    # -- interfaces ------------------------------------------------------
    def _build_interfaces_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)

        toolbar = QHBoxLayout()
        refresh = QPushButton(qta.icon("fa5s.sync-alt", color=PALETTE.text), "Refresh")
        refresh.clicked.connect(self.refresh_interfaces)
        toolbar.addWidget(refresh)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        self._interfaces_table = QTableWidget(0, 5)
        self._interfaces_table.setHorizontalHeaderLabels(["Interface", "Status", "IPv4", "Netmask", "MAC / Speed"])
        self._interfaces_table.setAlternatingRowColors(True)
        self._interfaces_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._interfaces_table.verticalHeader().setVisible(False)
        self._interfaces_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._interfaces_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self._interfaces_table, 1)
        return tab

    def refresh_interfaces(self) -> None:
        interfaces = self._service.list_interfaces()
        self._interfaces_table.setRowCount(len(interfaces))
        for row, interface in enumerate(interfaces):
            speed = f"{interface.speed_mbps} Mbps" if interface.speed_mbps else ""
            mac_speed = " / ".join(part for part in (interface.mac, speed) if part)
            netmasks = ", ".join(mask for mask in interface.netmask if mask)
            values = [
                interface.name,
                "UP" if interface.is_up else "DOWN",
                ", ".join(interface.ipv4),
                netmasks,
                mac_speed,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 1:
                    item.setForeground(QColor(PALETTE.green if interface.is_up else PALETTE.red))
                self._interfaces_table.setItem(row, column, item)

    # -- ping ------------------------------------------------------------
    def _build_ping_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(10)

        form_row = QHBoxLayout()
        form_row.setSpacing(8)
        form_row.addWidget(QLabel("Host:"))
        self._ping_host = QLineEdit()
        self._ping_host.setPlaceholderText("IP address or hostname, e.g. 192.168.1.10")
        form_row.addWidget(self._ping_host, 1)

        form_row.addWidget(QLabel("Count:"))
        self._ping_count = QSpinBox()
        self._ping_count.setRange(1, 100)
        self._ping_count.setValue(4)
        form_row.addWidget(self._ping_count)

        form_row.addWidget(QLabel("Timeout (ms):"))
        self._ping_timeout = QSpinBox()
        self._ping_timeout.setRange(100, 10000)
        self._ping_timeout.setSingleStep(100)
        self._ping_timeout.setValue(1000)
        form_row.addWidget(self._ping_timeout)

        self._btn_ping = QPushButton(qta.icon("fa5s.satellite-dish", color=PALETTE.text), "Ping")
        self._btn_ping.clicked.connect(self._run_ping)
        form_row.addWidget(self._btn_ping)
        layout.addLayout(form_row)

        self._ping_result = QLabel("Enter a host and press Ping.")
        self._ping_result.setObjectName("SectionTitle")
        layout.addWidget(self._ping_result)

        self._ping_log = QPlainTextEdit()
        self._ping_log.setReadOnly(True)
        self._ping_log.setMaximumBlockCount(500)
        layout.addWidget(self._ping_log, 1)
        return tab

    def _run_ping(self) -> None:
        host = self._ping_host.text().strip()
        if not host:
            self._ping_result.setText("Host is required.")
            return
        if self._worker is not None and self._worker.isRunning():
            return
        self._btn_ping.setEnabled(False)
        self._ping_result.setText(f"Pinging {host}…")
        self._ping_log.appendPlainText(f"--- Ping {host} ({self._ping_count.value()} attempts) ---")
        self._worker = PingWorker(
            self._service, host, self._ping_count.value(), self._ping_timeout.value(), self
        )
        self._worker.finished_ok.connect(self._on_ping_done)
        self._worker.failed.connect(self._on_ping_failed)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_ping_done(self, result) -> None:
        self._btn_ping.setEnabled(True)
        if result.received:
            def fmt(value):
                return "n/a" if value is None else f"{value} ms"

            self._ping_result.setText(
                f"{result.host}: {result.received}/{result.sent} replies, "
                f"loss {result.loss_percent}%, min {fmt(result.min_ms)}, "
                f"avg {fmt(result.avg_ms)}, max {fmt(result.max_ms)}"
            )
            self._ping_result.setStyleSheet(f"color: {PALETTE.green};")
        else:
            self._ping_result.setText(f"{result.host}: no replies — {result.error or 'host unreachable'}")
            self._ping_result.setStyleSheet(f"color: {PALETTE.red};")
        self._ping_log.appendPlainText(
            f"sent={result.sent} received={result.received} loss={result.loss_percent}% "
            f"min={result.min_ms} avg={result.avg_ms} max={result.max_ms}"
        )

    def _on_ping_failed(self, message: str) -> None:
        self._btn_ping.setEnabled(True)
        self._ping_result.setText(f"Ping failed: {message}")
        self._ping_result.setStyleSheet(f"color: {PALETTE.red};")

    # -- port check ------------------------------------------------------
    def _build_port_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(10)

        form_row = QHBoxLayout()
        form_row.setSpacing(8)
        form_row.addWidget(QLabel("Host:"))
        self._port_host = QLineEdit()
        self._port_host.setPlaceholderText("IP address or hostname")
        form_row.addWidget(self._port_host, 1)

        form_row.addWidget(QLabel("Port:"))
        self._port_number = QSpinBox()
        self._port_number.setRange(1, 65535)
        self._port_number.setValue(502)
        form_row.addWidget(self._port_number)

        self._btn_port = QPushButton(qta.icon("fa5s.plug", color=PALETTE.text), "Check Port")
        self._btn_port.clicked.connect(self._run_port_check)
        form_row.addWidget(self._btn_port)
        layout.addLayout(form_row)

        self._port_result = QLabel("Enter a host and port, then press Check Port.")
        self._port_result.setObjectName("SectionTitle")
        layout.addWidget(self._port_result)

        self._port_log = QPlainTextEdit()
        self._port_log.setReadOnly(True)
        self._port_log.setMaximumBlockCount(500)
        layout.addWidget(self._port_log, 1)
        return tab

    def _run_port_check(self) -> None:
        host = self._port_host.text().strip()
        if not host:
            self._port_result.setText("Host is required.")
            return
        port = self._port_number.value()
        result = self._service.check_port(host, port)
        if result.open:
            self._port_result.setText(f"{result.host}:{result.port} — OPEN ({result.response_ms} ms)")
            self._port_result.setStyleSheet(f"color: {PALETTE.green};")
        else:
            self._port_result.setText(f"{result.host}:{result.port} — CLOSED / unreachable ({result.error})")
            self._port_result.setStyleSheet(f"color: {PALETTE.red};")
        self._port_log.appendPlainText(
            f"{result.host}:{result.port} open={result.open} response={result.response_ms}ms error={result.error}"
        )

    # -- adapters --------------------------------------------------------
    def _build_adapters_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)

        note = QLabel(
            "Protocol adapters are declared honestly: NOT_AVAILABLE means the adapter interface exists "
            "but no communication implementation is shipped yet."
        )
        note.setObjectName("CardCaption")
        note.setWordWrap(True)
        layout.addWidget(note)

        self._adapters_table = QTableWidget(0, 5)
        self._adapters_table.setHorizontalHeaderLabels(["Adapter ID", "Protocols", "Operations", "Version", "Capability"])
        self._adapters_table.setAlternatingRowColors(True)
        self._adapters_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._adapters_table.verticalHeader().setVisible(False)
        self._adapters_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._adapters_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self._adapters_table, 1)
        return tab

    def refresh_adapters(self) -> None:
        adapters = self._service.list_adapters()
        self._adapters_table.setRowCount(len(adapters))
        for row, adapter in enumerate(adapters):
            info = adapter.info
            values = [
                info.adapter_id,
                ", ".join(info.supported_protocols),
                ", ".join(info.supported_operations),
                info.version,
                info.capability.value,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column == 4:
                    item.setForeground(QColor(CAPABILITY_COLORS.get(info.capability.value, PALETTE.text)))
                self._adapters_table.setItem(row, column, item)
