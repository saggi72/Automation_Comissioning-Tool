"""Production Analyzer page: import production data, OEE KPIs and charts."""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from afet.application.production_service import ProductionService
from afet.application.project_service import ProjectService
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import BarChartWidget, LineChartWidget, SectionHeader, Series, StatCard


class ProductionPage(QWidget):
    """Production data analysis: OEE, UPH, MTBF/MTTR, Pareto and trends."""

    data_changed = pyqtSignal()

    def __init__(self, service: ProductionService, projects: ProjectService, parent=None):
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
                "Production Analyzer",
                "Import production and downtime data to compute OEE, UPH, MTBF/MTTR and Pareto analysis",
            )
        )

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        toolbar.addWidget(QLabel("Machine:"))
        self._machine_combo = QComboBox()
        self._machine_combo.setMinimumWidth(220)
        self._machine_combo.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self._machine_combo)

        self._btn_import = QPushButton(qta.icon("fa5s.file-import", color=PALETTE.text), "Import Production Data")
        self._btn_import.clicked.connect(self._import_production)
        toolbar.addWidget(self._btn_import)

        self._btn_import_downtime = QPushButton(
            qta.icon("fa5s.file-import", color=PALETTE.text), "Import Downtime Events"
        )
        self._btn_import_downtime.clicked.connect(self._import_downtime)
        toolbar.addWidget(self._btn_import_downtime)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        cards = QHBoxLayout()
        cards.setSpacing(10)
        self._card_oee = StatCard("OEE", "—", "Overall Equipment Effectiveness", PALETTE.green,
                                  icon=qta.icon("fa5s.chart-line", color=PALETTE.green))
        self._card_availability = StatCard("Availability", "—", "Run / Planned", PALETTE.accent)
        self._card_performance = StatCard("Performance", "—", "Ideal / Actual", PALETTE.cyan)
        self._card_quality = StatCard("Quality", "—", "Good / Produced", PALETTE.purple)
        for card in (self._card_oee, self._card_availability, self._card_performance, self._card_quality):
            cards.addWidget(card)
        layout.addLayout(cards)

        cards2 = QHBoxLayout()
        cards2.setSpacing(10)
        self._card_uph = StatCard("UPH", "—", "Units per hour", PALETTE.orange)
        self._card_mtbf = StatCard("MTBF", "—", "Mean time between failures", PALETTE.accent)
        self._card_mttr = StatCard("MTTR", "—", "Mean time to repair", PALETTE.red)
        self._card_records = StatCard("Records", "—", "Production records", PALETTE.text_dim)
        for card in (self._card_uph, self._card_mtbf, self._card_mttr, self._card_records):
            cards2.addWidget(card)
        layout.addLayout(cards2)

        charts = QHBoxLayout()
        charts.setSpacing(10)

        trend_box = QVBoxLayout()
        trend_box.addWidget(QLabel("OEE Trend"))
        self._trend_chart = LineChartWidget()
        trend_box.addWidget(self._trend_chart)
        charts.addLayout(trend_box, 1)

        pareto_box = QVBoxLayout()
        pareto_box.addWidget(QLabel("Downtime Pareto"))
        self._pareto_chart = BarChartWidget()
        pareto_box.addWidget(self._pareto_chart)
        charts.addLayout(pareto_box, 1)

        cycle_box = QVBoxLayout()
        cycle_box.addWidget(QLabel("Cycle Time Distribution (s/unit)"))
        self._cycle_chart = LineChartWidget()
        cycle_box.addWidget(self._cycle_chart)
        charts.addLayout(cycle_box, 1)

        layout.addLayout(charts, 1)

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        current = self._machine_combo.currentData()
        self._machine_combo.blockSignals(True)
        self._machine_combo.clear()
        self._machine_combo.addItem("All machines", None)
        for machine in self._projects.list_machines():
            self._machine_combo.addItem(machine.name, machine.id)
        if current is not None:
            index = self._machine_combo.findData(current)
            if index >= 0:
                self._machine_combo.setCurrentIndex(index)
        self._machine_combo.blockSignals(False)
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        machine_id = self._machine_combo.currentData()
        summary = self._service.oee_summary(machine_id)
        self._card_oee.set_value(f"{summary.oee * 100:.1f}%", f"{summary.records} records")
        self._card_availability.set_value(f"{summary.availability * 100:.1f}%")
        self._card_performance.set_value(f"{summary.performance * 100:.1f}%")
        self._card_quality.set_value(f"{summary.quality * 100:.1f}%")
        self._card_uph.set_value(f"{summary.uph:.0f}")
        self._card_records.set_value(str(summary.records))

        mtbf = self._service.mtbf_mttr(machine_id)
        self._card_mtbf.set_value(f"{mtbf.mtbf_minutes:.0f} min", f"{mtbf.failures} failures")
        self._card_mttr.set_value(f"{mtbf.mttr_minutes:.0f} min")

        trend = self._service.oee_trend(machine_id)
        self._trend_chart.set_data(
            [date[5:] for date, _ in trend],
            [Series("OEE %", [value * 100 for _, value in trend], PALETTE.green)],
            0.0,
            100.0,
        )

        pareto = self._service.downtime_pareto(machine_id)
        self._pareto_chart.set_data(
            [reason for reason, _ in pareto],
            [Series("Minutes", [minutes for _, minutes in pareto], PALETTE.orange)],
        )

        cycle = self._service.cycle_time_distribution(machine_id)
        if cycle:
            values = [value for _, value in cycle]
            self._cycle_chart.set_data(
                [date[5:] for date, _ in cycle],
                [Series("s/unit", values, PALETTE.cyan)],
                0.0,
                max(values) * 1.2 or 1.0,
            )
        else:
            self._cycle_chart.set_data([], [])

    # -- actions ---------------------------------------------------------
    def _import_production(self) -> None:
        machine_id = self._machine_combo.currentData()
        if machine_id is None:
            QMessageBox.warning(self, "Import", "Select a specific machine first.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Import Production Data", "", "Data files (*.csv *.xlsx)")
        if not path:
            return
        try:
            result = self._service.import_production_data(machine_id, path)
        except Exception as error:  # noqa: BLE001 - surface unexpected errors
            QMessageBox.critical(self, "Import", str(error))
            return
        message = f"Imported {result.created} record(s)."
        if result.errors:
            message += "\n\n" + "\n".join(result.errors[:10])
        QMessageBox.information(self, "Import", message)
        self._refresh_stats()
        self.data_changed.emit()

    def _import_downtime(self) -> None:
        machine_id = self._machine_combo.currentData()
        if machine_id is None:
            QMessageBox.warning(self, "Import", "Select a specific machine first.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Import Downtime Events", "", "Data files (*.csv *.xlsx)")
        if not path:
            return
        try:
            result = self._service.import_downtime_events(machine_id, path)
        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(self, "Import", str(error))
            return
        message = f"Imported {result.created} event(s)."
        if result.errors:
            message += "\n\n" + "\n".join(result.errors[:10])
        QMessageBox.information(self, "Import", message)
        self._refresh_stats()
        self.data_changed.emit()
