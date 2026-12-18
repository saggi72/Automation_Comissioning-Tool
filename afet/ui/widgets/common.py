"""Reusable widgets: stat cards, empty states, custom-painted charts.

Charts are painted with QPainter (no external chart library required).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from afet.ui.theme.theme import PALETTE


class StatCard(QFrame):
    """Dashboard statistic card with icon, value and caption."""

    def __init__(self, title: str, value: str, caption: str, color: str, icon=None, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(92)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        if icon is not None:
            icon_label = QLabel()
            icon_label.setPixmap(icon.pixmap(30, 30))
            layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        title_label = QLabel(title)
        title_label.setObjectName("CardCaption")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("CardValue")
        self.value_label.setStyleSheet(f"color: {color};")
        self.caption_label = QLabel(caption)
        self.caption_label.setObjectName("CardCaption")
        text_layout.addWidget(title_label)
        text_layout.addWidget(self.value_label)
        text_layout.addWidget(self.caption_label)
        layout.addLayout(text_layout, 1)

    def set_value(self, value: str, caption: str | None = None) -> None:
        self.value_label.setText(value)
        if caption is not None:
            self.caption_label.setText(caption)


class EmptyState(QWidget):
    """Placeholder shown when a view has no data."""

    def __init__(self, title: str, hint: str = "", icon=None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)
        if icon is not None:
            icon_label = QLabel()
            icon_label.setPixmap(icon.pixmap(48, 48))
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(icon_label)
        title_label = QLabel(title)
        title_label.setObjectName("SectionTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("CardCaption")
            hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint_label.setWordWrap(True)
            layout.addWidget(hint_label)


class SectionHeader(QWidget):
    """Page header with title and subtitle."""

    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        layout.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("PageSubtitle")
            layout.addWidget(subtitle_label)


@dataclass
class Series:
    """A named data series for charts."""

    name: str
    values: list[float]
    color: str


class LineChartWidget(QWidget):
    """Simple multi-series line chart with grid and legend."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.series: list[Series] = []
        self.labels: list[str] = []
        self.y_min = 0.0
        self.y_max = 100.0
        self.setMinimumHeight(180)

    def set_data(self, labels: list[str], series: list[Series], y_min: float = 0.0, y_max: float = 100.0) -> None:
        self.labels = labels
        self.series = series
        self.y_min = y_min
        self.y_max = y_max
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(40, 12, -12, -28)

        painter.fillRect(self.rect(), QColor(PALETTE.surface))

        if not self.series or not self.labels:
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data")
            return

        # grid
        painter.setPen(QPen(QColor(PALETTE.border), 1))
        steps = 4
        for i in range(steps + 1):
            y = rect.top() + rect.height() * i / steps
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            value = self.y_max - (self.y_max - self.y_min) * i / steps
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(QRectF(0, y - 8, 36, 16), Qt.AlignmentFlag.AlignRight, f"{value:.0f}")
            painter.setPen(QPen(QColor(PALETTE.border), 1))

        # x labels
        count = len(self.labels)
        painter.setPen(QColor(PALETTE.text_dim))
        for i, label in enumerate(self.labels):
            x = rect.left() + rect.width() * i / max(count - 1, 1)
            painter.drawText(QRectF(x - 30, rect.bottom() + 6, 60, 16), Qt.AlignmentFlag.AlignCenter, label)

        # series
        span = max(self.y_max - self.y_min, 1e-9)
        for series in self.series:
            pen = QPen(QColor(series.color), 2)
            painter.setPen(pen)
            path = QPainterPath()
            for i, value in enumerate(series.values):
                x = rect.left() + rect.width() * i / max(count - 1, 1)
                y = rect.bottom() - rect.height() * (value - self.y_min) / span
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            painter.drawPath(path)

        # legend
        legend_x = rect.left()
        painter.setFont(QFont("Segoe UI", 8))
        for series in self.series:
            painter.setPen(QColor(series.color))
            painter.drawText(QRectF(legend_x, 0, 120, 14), Qt.AlignmentFlag.AlignLeft, f"● {series.name}")
            legend_x += 110


class BarChartWidget(QWidget):
    """Simple grouped bar chart."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.series: list[Series] = []
        self.labels: list[str] = []
        self.setMinimumHeight(180)

    def set_data(self, labels: list[str], series: list[Series]) -> None:
        self.labels = labels
        self.series = series
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(40, 12, -12, -28)
        painter.fillRect(self.rect(), QColor(PALETTE.surface))

        if not self.series or not self.labels:
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data")
            return

        max_value = max((max(s.values, default=0) for s in self.series), default=0) or 1
        painter.setPen(QPen(QColor(PALETTE.border), 1))
        for i in range(5):
            y = rect.top() + rect.height() * i / 4
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))

        group_width = rect.width() / max(len(self.labels), 1)
        bar_width = group_width * 0.7 / max(len(self.series), 1)
        for gi, label in enumerate(self.labels):
            group_x = rect.left() + gi * group_width + group_width * 0.15
            for si, series in enumerate(self.series):
                value = series.values[gi] if gi < len(series.values) else 0
                height = rect.height() * value / max_value
                bar = QRectF(
                    group_x + si * bar_width,
                    rect.bottom() - height,
                    bar_width * 0.9,
                    height,
                )
                painter.fillRect(bar, QColor(series.color))
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(
                QRectF(rect.left() + gi * group_width, rect.bottom() + 6, group_width, 16),
                Qt.AlignmentFlag.AlignCenter,
                label,
            )
            painter.setPen(QPen(QColor(PALETTE.border), 1))

        legend_x = rect.left()
        painter.setFont(QFont("Segoe UI", 8))
        for series in self.series:
            painter.setPen(QColor(series.color))
            painter.drawText(QRectF(legend_x, 0, 120, 14), Qt.AlignmentFlag.AlignLeft, f"● {series.name}")
            legend_x += 110


class DonutChartWidget(QWidget):
    """Donut chart with center label and legend."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.segments: list[tuple[str, float, str]] = []
        self.center_text = ""
        self.setMinimumHeight(180)

    def set_data(self, segments: list[tuple[str, float, str]], center_text: str = "") -> None:
        self.segments = segments
        self.center_text = center_text
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(PALETTE.surface))

        total = sum(value for _, value, _ in self.segments)
        if total <= 0:
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data")
            return

        size = min(self.height() - 24, self.width() // 2 - 24)
        donut_rect = QRectF(12, (self.height() - size) / 2, size, size)
        start_angle = 90 * 16
        for _, value, color in self.segments:
            span = int(-360 * 16 * value / total)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawPie(donut_rect, start_angle, span)
            start_angle += span

        inner = donut_rect.adjusted(size * 0.28, size * 0.28, -size * 0.28, -size * 0.28)
        painter.setBrush(QColor(PALETTE.surface))
        painter.drawEllipse(inner)

        painter.setPen(QColor(PALETTE.text))
        font = QFont("Segoe UI", 12, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(donut_rect, Qt.AlignmentFlag.AlignCenter, self.center_text)

        legend_x = donut_rect.right() + 24
        legend_y = donut_rect.top() + 8
        painter.setFont(QFont("Segoe UI", 9))
        for name, value, color in self.segments:
            painter.setPen(QColor(color))
            painter.drawText(QRectF(legend_x, legend_y, 160, 18), Qt.AlignmentFlag.AlignLeft, f"● {name}")
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(
                QRectF(legend_x + 120, legend_y, 60, 18),
                Qt.AlignmentFlag.AlignRight,
                f"{value:.0f}",
            )
            legend_y += 22
