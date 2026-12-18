"""Motion Utilities page: servo/motion calculators + motion profile chart."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from afet.application.motion_calcs import MOTION_CALCULATORS, motion_profile
from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.calculator import CalculatorPanel, MotionProfileChart
from afet.ui.widgets.common import SectionHeader


class MotionPage(QWidget):
    """Motion and mechanical calculators with profile visualization."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "Motion Utilities",
                "Servo and motion commissioning calculators — nothing here sends commands to real hardware",
            )
        )

        splitter = QSplitter(Qt.Orientation.Vertical)
        self._panel = CalculatorPanel(MOTION_CALCULATORS)
        splitter.addWidget(self._panel)
        splitter.addWidget(self._build_profile_section())
        splitter.setSizes([420, 300])
        layout.addWidget(splitter, 1)

    # -- motion profile --------------------------------------------------
    def _build_profile_section(self) -> QWidget:
        group = QGroupBox("Motion Profile Visualization")
        layout = QHBoxLayout(group)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(6)
        self._profile_distance = self._spin(form, "Distance", "mm", 100.0)
        self._profile_vmax = self._spin(form, "Max Velocity", "mm/s", 100.0)
        self._profile_accel = self._spin(form, "Acceleration", "mm/s²", 500.0)
        self._profile_decel = self._spin(form, "Deceleration", "mm/s²", 500.0)
        self._btn_profile = QPushButton("Compute Profile")
        self._btn_profile.clicked.connect(self._compute_profile)
        form.addRow(self._btn_profile)
        self._profile_summary = QLabel("Enter values and press Compute Profile.")
        self._profile_summary.setObjectName("CardCaption")
        self._profile_summary.setWordWrap(True)
        form.addRow(self._profile_summary)

        form_widget = QWidget()
        form_widget.setLayout(form)
        form_widget.setFixedWidth(300)
        layout.addWidget(form_widget)

        self._profile_chart = MotionProfileChart()
        layout.addWidget(self._profile_chart, 1)
        return group

    @staticmethod
    def _spin(form: QFormLayout, label: str, unit: str, default: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.0, 1e9)
        spin.setDecimals(3)
        spin.setValue(default)
        spin.setSuffix(f" {unit}")
        form.addRow(label, spin)
        return spin

    def _compute_profile(self) -> None:
        profile = motion_profile(
            self._profile_distance.value(),
            self._profile_vmax.value(),
            self._profile_accel.value(),
            self._profile_decel.value(),
        )
        self._profile_chart.set_profile(profile)
        if profile.warnings:
            self._profile_summary.setText("\n".join(f"WARNING: {w}" for w in profile.warnings))
            self._profile_summary.setStyleSheet(f"color: {PALETTE.orange};")
            return
        self._profile_summary.setText(
            f"t_accel {profile.t_accel:.3f} s · t_const {profile.t_const:.3f} s · "
            f"t_decel {profile.t_decel:.3f} s · total {profile.total_time:.3f} s · "
            f"peak {profile.peak_velocity:.1f} mm/s"
        )
        self._profile_summary.setStyleSheet(f"color: {PALETTE.text};")
