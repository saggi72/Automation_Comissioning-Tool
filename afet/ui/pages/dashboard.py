"""Dashboard page: live statistics from the database.

All values come from the database. When there is no data, charts show an
explicit "No data" state instead of fabricated values.
"""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from afet.application.project_service import ProjectService
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import (
    BarChartWidget,
    DonutChartWidget,
    LineChartWidget,
    SectionHeader,
    Series,
    StatCard,
)


class DashboardPage(QWidget):
    """Home dashboard with stat cards, charts and recent activity."""

    def __init__(self, service: ProjectService, parent=None):
        super().__init__(parent)
        self._service = service

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        layout.addWidget(
            SectionHeader(
                "Automation Field Engineer Toolkit",
                "Your All-in-One Companion for Commissioning, Troubleshooting and Maintenance",
            )
        )

        # stat cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)
        self._card_projects = StatCard(
            "Total Projects", "0", "Plant hierarchy root", PALETTE.accent, qta.icon("fa5s.sitemap", color=PALETTE.accent)
        )
        self._card_devices = StatCard(
            "Devices", "0", "Registered in inventory", PALETTE.green, qta.icon("fa5s.microchip", color=PALETTE.green)
        )
        self._card_stations = StatCard(
            "Stations", "0", "Across all machines", PALETTE.orange, qta.icon("fa5s.cogs", color=PALETTE.orange)
        )
        self._card_machines = StatCard(
            "Machines", "0", "Across all lines", PALETTE.purple, qta.icon("fa5s.industry", color=PALETTE.purple)
        )
        for card in (self._card_projects, self._card_devices, self._card_stations, self._card_machines):
            cards_layout.addWidget(card)
        layout.addLayout(cards_layout)

        # charts row
        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        production_card = QFrame()
        production_card.setObjectName("Card")
        production_layout = QVBoxLayout(production_card)
        production_layout.setContentsMargins(12, 10, 12, 10)
        production_layout.addWidget(self._card_title("Hierarchy Overview"))
        self._line_chart = LineChartWidget()
        production_layout.addWidget(self._line_chart)
        charts_row.addWidget(production_card, 1)

        alarm_card = QFrame()
        alarm_card.setObjectName("Card")
        alarm_layout = QVBoxLayout(alarm_card)
        alarm_layout.setContentsMargins(12, 10, 12, 10)
        alarm_layout.addWidget(self._card_title("Devices by Type"))
        self._bar_chart = BarChartWidget()
        alarm_layout.addWidget(self._bar_chart)
        charts_row.addWidget(alarm_card, 1)
        layout.addLayout(charts_row)

        # bottom row
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(12)

        status_card = QFrame()
        status_card.setObjectName("Card")
        status_layout = QVBoxLayout(status_card)
        status_layout.setContentsMargins(12, 10, 12, 10)
        status_layout.addWidget(self._card_title("Device Status"))
        self._donut = DonutChartWidget()
        status_layout.addWidget(self._donut)
        bottom_row.addWidget(status_card, 1)

        activity_card = QFrame()
        activity_card.setObjectName("Card")
        activity_layout = QVBoxLayout(activity_card)
        activity_layout.setContentsMargins(12, 10, 12, 10)
        activity_layout.addWidget(self._card_title("Recent Activities"))
        self._activity_list = QListWidget()
        self._activity_list.setFrameShape(QFrame.Shape.NoFrame)
        activity_layout.addWidget(self._activity_list)
        bottom_row.addWidget(activity_card, 1)

        system_card = QFrame()
        system_card.setObjectName("Card")
        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(12, 10, 12, 10)
        system_layout.addWidget(self._card_title("System Status"))
        self._system_list = QListWidget()
        self._system_list.setFrameShape(QFrame.Shape.NoFrame)
        system_layout.addWidget(self._system_list)
        bottom_row.addWidget(system_card, 1)

        layout.addLayout(bottom_row)
        layout.addStretch(1)

    @staticmethod
    def _card_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("CardTitle")
        return label

    def refresh(self) -> None:
        """Reload all dashboard data from the database."""
        stats = self._service.dashboard_stats()
        self._card_projects.set_value(str(stats.projects), "Plant hierarchy root")
        self._card_devices.set_value(str(stats.devices), "Registered in inventory")
        self._card_stations.set_value(str(stats.stations), "Across all machines")
        self._card_machines.set_value(str(stats.machines), "Across all lines")

        # hierarchy overview: counts per level
        self._line_chart.set_data(
            ["Projects", "Plants", "Lines", "Machines", "Stations", "Devices"],
            [
                Series(
                    "Count",
                    [
                        float(stats.projects),
                        float(stats.plants),
                        float(stats.lines),
                        float(stats.machines),
                        float(stats.stations),
                        float(stats.devices),
                    ],
                    PALETTE.accent,
                )
            ],
            y_min=0,
            y_max=max(stats.devices, stats.stations, stats.machines, stats.lines, stats.plants, stats.projects, 1),
        )

        # devices by type
        devices = self._service.list_devices()
        type_counts: dict[str, int] = {}
        for device in devices:
            type_counts[device.device_type] = type_counts.get(device.device_type, 0) + 1
        if type_counts:
            labels = list(type_counts.keys())[:6]
            values = [float(type_counts[label]) for label in labels]
            self._bar_chart.set_data(labels, [Series("Devices", values, PALETTE.cyan)])
        else:
            self._bar_chart.set_data([], [])

        # device status: M01 has no live status yet, so report registration state
        if devices:
            self._donut.set_data(
                [("Registered", float(len(devices)), PALETTE.accent)],
                center_text=str(len(devices)),
            )
        else:
            self._donut.set_data([], center_text="")

        # recent activities from audit log
        self._activity_list.clear()
        logs = self._service.recent_audit_logs(12)
        if logs:
            for log in logs:
                timestamp = log.created_at.strftime("%H:%M:%S") if log.created_at else "--:--:--"
                self._activity_list.addItem(
                    f"{timestamp}  {log.action} {log.entity_type} {log.details}"
                )
        else:
            self._activity_list.addItem("No activity yet — create a project to begin.")

        # system status
        self._system_list.clear()
        self._system_list.addItem("Database: Connected (SQLite)")
        self._system_list.addItem("Logging: Active")
        self._system_list.addItem("Mode: Offline-first")
        self._system_list.addItem("Hardware adapters: NOT_AVAILABLE")
