"""Placeholder page for modules that are not implemented yet.

Shows an explicit NOT_IMPLEMENTED state — never a fake UI.
"""

from __future__ import annotations

import qtawesome as qta
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from afet.ui.theme.theme import PALETTE
from afet.ui.widgets.common import EmptyState, SectionHeader


class PlaceholderPage(QWidget):
    """Explicit placeholder for a future module."""

    def __init__(self, title: str, milestone: str, description: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(SectionHeader(title, f"Planned for {milestone}"))
        layout.addWidget(
            EmptyState(
                "NOT_IMPLEMENTED",
                description,
                qta.icon("fa5s.hourglass-half", color=PALETTE.text_dim),
            ),
            1,
        )
