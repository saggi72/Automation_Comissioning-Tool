"""Generic calculator UI: dynamic forms from CalcDef + motion profile chart."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from afet.application.motion_calcs import MotionProfile
from afet.domain.calculations import CalcDef
from afet.ui.theme.theme import PALETTE


class CalculatorPanel(QWidget):
    """List of calculators on the left, dynamic input form on the right."""

    def __init__(self, calculators: tuple[CalcDef, ...], parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._list = QListWidget()
        self._list.setFixedWidth(250)
        self._stack = QStackedWidget()
        self._forms: dict[str, tuple[CalcDef, dict[str, QWidget], QLabel]] = {}

        for calc in calculators:
            self._list.addItem(calc.name)
            self._stack.addWidget(self._build_form(calc))
        self._list.currentRowChanged.connect(self._stack.setCurrentIndex)

        layout.addWidget(self._list)
        layout.addWidget(self._stack, 1)
        if calculators:
            self._list.setCurrentRow(0)

    # -- form building ---------------------------------------------------
    def _build_form(self, calc: CalcDef) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        description = QLabel(calc.description)
        description.setObjectName("CardCaption")
        description.setWordWrap(True)
        layout.addWidget(description)

        form = QFormLayout()
        form.setSpacing(8)
        widgets: dict[str, QWidget] = {}
        for calc_input in calc.inputs:
            if calc_input.choices:
                combo = QComboBox()
                for label, value in calc_input.choices:
                    combo.addItem(label, value)
                widgets[calc_input.key] = combo
                form.addRow(calc_input.label, combo)
            else:
                spin = QDoubleSpinBox()
                spin.setRange(-1e9, 1e9)
                spin.setDecimals(4)
                spin.setValue(calc_input.default)
                if calc_input.unit:
                    spin.setSuffix(f" {calc_input.unit}")
                widgets[calc_input.key] = spin
                form.addRow(calc_input.label, spin)
        layout.addLayout(form)

        compute_button = QPushButton("Compute")
        compute_button.clicked.connect(lambda: self._compute(calc.id))
        layout.addWidget(compute_button, 0, Qt.AlignmentFlag.AlignLeft)

        result_box = QLabel("Enter values and press Compute.")
        result_box.setWordWrap(True)
        result_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        result_box.setObjectName("CardCaption")
        layout.addWidget(result_box)
        layout.addStretch(1)

        self._forms[calc.id] = (calc, widgets, result_box)
        return page

    # -- computation -----------------------------------------------------
    def _gather(self, widgets: dict[str, QWidget]) -> dict[str, float]:
        values: dict[str, float] = {}
        for key, widget in widgets.items():
            if isinstance(widget, QComboBox):
                values[key] = float(widget.currentData())
            else:
                values[key] = widget.value()
        return values

    def _compute(self, calc_id: str) -> None:
        calc, widgets, result_box = self._forms[calc_id]
        try:
            result = calc.compute(**self._gather(widgets))
        except Exception as error:  # noqa: BLE001 - surface unexpected errors in the panel
            result_box.setText(f"ERROR: {error}")
            result_box.setStyleSheet(f"color: {PALETTE.red};")
            return

        lines: list[str] = []
        if result.errors:
            lines.append("ERROR: " + "; ".join(result.errors))
        elif result.value is not None:
            lines.append(f"Result: {result.value:.6g} {result.unit}".rstrip())
        if result.formula:
            lines.append(f"Formula: {result.formula}")
        if result.note:
            lines.append(f"Note: {result.note}")
        for warning in result.warnings:
            lines.append(f"WARNING: {warning}")
        result_box.setText("\n".join(lines))
        if result.errors:
            result_box.setStyleSheet(f"color: {PALETTE.red};")
        elif result.warnings:
            result_box.setStyleSheet(f"color: {PALETTE.orange};")
        else:
            result_box.setStyleSheet(f"color: {PALETTE.text};")

    # -- test helpers ----------------------------------------------------
    def set_input(self, calc_id: str, key: str, value: float) -> None:
        """Set one input widget value (used by tests and presets)."""
        _calc, widgets, _box = self._forms[calc_id]
        widget = widgets[key]
        if isinstance(widget, QComboBox):
            index = widget.findData(value)
            if index >= 0:
                widget.setCurrentIndex(index)
        else:
            widget.setValue(value)

    def compute(self, calc_id: str) -> str:
        """Run a calculator and return the displayed result text."""
        self._compute(calc_id)
        return self._forms[calc_id][2].text()


class MotionProfileChart(QWidget):
    """Painted velocity-vs-time chart for a trapezoidal/triangular profile."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._profile: MotionProfile | None = None
        self.setMinimumHeight(220)

    def set_profile(self, profile: MotionProfile | None) -> None:
        self._profile = profile
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(PALETTE.surface))

        left, top, right, bottom = 64, 24, 24, 44
        plot = QRectF(left, top, max(self.width() - left - right, 10), max(self.height() - top - bottom, 10))

        grid_pen = QPen(QColor(PALETTE.border))
        grid_pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(grid_pen)
        for fraction in (0.25, 0.5, 0.75, 1.0):
            y = plot.bottom() - plot.height() * fraction
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        axis_pen = QPen(QColor(PALETTE.text_dim))
        painter.setPen(axis_pen)
        painter.drawLine(QPointF(plot.left(), plot.top()), QPointF(plot.left(), plot.bottom()))
        painter.drawLine(QPointF(plot.left(), plot.bottom()), QPointF(plot.right(), plot.bottom()))

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE.text_dim))
        painter.drawText(QRectF(plot.left() - 60, plot.top() - 18, 120, 16), Qt.AlignmentFlag.AlignLeft, "Velocity (mm/s)")
        painter.drawText(QRectF(plot.right() - 80, plot.bottom() + 24, 80, 16), Qt.AlignmentFlag.AlignRight, "Time (s)")

        profile = self._profile
        if profile is None or profile.total_time <= 0 or profile.peak_velocity <= 0:
            painter.setPen(QColor(PALETTE.text_dim))
            painter.drawText(plot, Qt.AlignmentFlag.AlignCenter, "No profile — enter values and press Compute")
            return

        peak = profile.peak_velocity
        total = profile.total_time

        def to_point(t: float, v: float) -> QPointF:
            x = plot.left() + plot.width() * (t / total)
            y = plot.bottom() - plot.height() * (v / peak)
            return QPointF(x, y)

        points = QPolygonF(
            [
                to_point(0.0, 0.0),
                to_point(profile.t_accel, peak),
                to_point(profile.t_accel + profile.t_const, peak),
                to_point(total, 0.0),
            ]
        )
        fill = QColor(PALETTE.accent)
        fill.setAlpha(50)
        painter.setPen(QPen(QColor(PALETTE.accent), 2))
        painter.setBrush(fill)
        painter.drawPolygon(points)

        painter.setPen(QColor(PALETTE.text))
        painter.drawText(
            QRectF(plot.left(), plot.top() - 18, plot.width(), 16),
            Qt.AlignmentFlag.AlignRight,
            f"peak {peak:.1f} mm/s · total {total:.3f} s"
            + (" · triangular" if profile.triangular else " · trapezoidal"),
        )
