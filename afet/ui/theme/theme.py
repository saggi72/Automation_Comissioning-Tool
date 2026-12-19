"""Industrial dark theme for AFET.

Color palette and global Qt stylesheet. Icons come from qtawesome
(Font Awesome glyphs), never emoji.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    bg: str = "#141a26"
    bg_alt: str = "#1a2233"
    surface: str = "#1e2839"
    surface_alt: str = "#243044"
    border: str = "#2e3c54"
    text: str = "#e6edf7"
    text_dim: str = "#8fa3bf"
    accent: str = "#2f81f7"
    accent_hover: str = "#4a94ff"
    green: str = "#2ea043"
    orange: str = "#d29922"
    red: str = "#f85149"
    purple: str = "#a371f7"
    cyan: str = "#39c5cf"


PALETTE = Palette()

STYLESHEET = f"""
* {{
    font-family: "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
}}
QMainWindow, QWidget#CentralRoot {{
    background-color: {PALETTE.bg};
    color: {PALETTE.text};
}}
QWidget {{
    color: {PALETTE.text};
}}
QToolTip {{
    background-color: {PALETTE.surface_alt};
    color: {PALETTE.text};
    border: 1px solid {PALETTE.border};
    padding: 4px 8px;
}}
QMenuBar {{
    background-color: {PALETTE.bg_alt};
    color: {PALETTE.text};
}}
QMenuBar::item {{
    background-color: transparent;
    padding: 4px 10px;
}}
QMenuBar::item:selected {{
    background-color: {PALETTE.surface_alt};
}}
QMenu {{
    background-color: {PALETTE.surface};
    color: {PALETTE.text};
    border: 1px solid {PALETTE.border};
}}
QMenu::item {{
    padding: 6px 24px;
}}
QMenu::item:selected {{
    background-color: {PALETTE.accent};
    color: white;
}}

/* ---- Top navigation ---- */
QFrame#TopNav {{
    background-color: {PALETTE.bg_alt};
    border-bottom: 1px solid {PALETTE.border};
}}
QLabel#AppTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {PALETTE.text};
}}
QPushButton#NavButton {{
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    color: {PALETTE.text_dim};
    font-size: 11px;
}}
QPushButton#NavButton:hover {{
    background-color: {PALETTE.surface_alt};
    color: {PALETTE.text};
}}
QPushButton#NavButton:checked {{
    background-color: {PALETTE.accent};
    color: white;
}}

/* ---- Sidebar ---- */
QFrame#Sidebar {{
    background-color: {PALETTE.bg_alt};
    border-right: 1px solid {PALETTE.border};
}}
QLabel#SidebarTitle {{
    font-weight: 600;
    color: {PALETTE.text_dim};
    font-size: 11px;
    letter-spacing: 1px;
}}
QTreeWidget {{
    background-color: {PALETTE.bg_alt};
    border: none;
    outline: none;
}}
QTreeWidget::item {{
    padding: 4px 2px;
    border-radius: 4px;
}}
QTreeWidget::item:hover {{
    background-color: {PALETTE.surface_alt};
}}
QTreeWidget::item:selected {{
    background-color: {PALETTE.accent};
    color: white;
}}

/* ---- Cards / panels ---- */
QFrame#Card {{
    background-color: {PALETTE.surface};
    border: 1px solid {PALETTE.border};
    border-radius: 8px;
}}
QLabel#CardTitle {{
    font-weight: 600;
    font-size: 13px;
    color: {PALETTE.text};
}}
QLabel#CardValue {{
    font-size: 26px;
    font-weight: 700;
}}
QLabel#CardCaption {{
    color: {PALETTE.text_dim};
    font-size: 11px;
}}
QLabel#PageTitle {{
    font-size: 22px;
    font-weight: 700;
}}
QLabel#PageSubtitle {{
    color: {PALETTE.text_dim};
    font-size: 12px;
}}
QLabel#SectionTitle {{
    font-weight: 600;
    font-size: 14px;
}}

/* ---- Scroll areas ---- */
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

/* ---- Splitters ---- */
QSplitter {{
    background: transparent;
}}
QSplitter::handle {{
    background-color: {PALETTE.border};
}}
QSplitter::handle:horizontal {{
    width: 4px;
}}
QSplitter::handle:vertical {{
    height: 4px;
}}

/* ---- Buttons ---- */
QPushButton {{
    background-color: {PALETTE.surface_alt};
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    padding: 6px 14px;
    color: {PALETTE.text};
}}
QPushButton:hover {{
    background-color: {PALETTE.border};
}}
QPushButton:pressed {{
    background-color: {PALETTE.accent};
}}
QPushButton#PrimaryButton {{
    background-color: {PALETTE.accent};
    border: none;
    color: white;
    font-weight: 600;
}}
QPushButton#PrimaryButton:hover {{
    background-color: {PALETTE.accent_hover};
}}
QPushButton#DangerButton {{
    background-color: transparent;
    border: 1px solid {PALETTE.red};
    color: {PALETTE.red};
}}
QPushButton#DangerButton:hover {{
    background-color: {PALETTE.red};
    color: white;
}}

/* ---- Inputs ---- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit, QDateEdit {{
    background-color: {PALETTE.bg};
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    padding: 6px 8px;
    color: {PALETTE.text};
    selection-background-color: {PALETTE.accent};
}}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {PALETTE.accent};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background-color: {PALETTE.surface};
    border: 1px solid {PALETTE.border};
    selection-background-color: {PALETTE.accent};
}}

/* ---- Lists ---- */
QListWidget, QListView {{
    background-color: {PALETTE.surface};
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    color: {PALETTE.text};
    outline: none;
}}
QListWidget::item, QListView::item {{
    padding: 8px 10px;
    border-radius: 4px;
}}
QListWidget::item:hover, QListView::item:hover {{
    background-color: {PALETTE.surface_alt};
}}
QListWidget::item:selected, QListView::item:selected {{
    background-color: {PALETTE.accent};
    color: white;
}}

/* ---- Tables ---- */
QTableView, QTableWidget {{
    background-color: {PALETTE.surface};
    alternate-background-color: {PALETTE.surface_alt};
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    gridline-color: {PALETTE.border};
    selection-background-color: {PALETTE.accent};
}}
QHeaderView::section {{
    background-color: {PALETTE.bg_alt};
    color: {PALETTE.text_dim};
    border: none;
    border-bottom: 1px solid {PALETTE.border};
    padding: 6px 8px;
    font-weight: 600;
}}

/* ---- Tabs ---- */
QTabWidget::pane {{
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    background-color: {PALETTE.surface};
}}
QTabBar::tab {{
    background: transparent;
    color: {PALETTE.text_dim};
    padding: 8px 16px;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {PALETTE.text};
    border-bottom: 2px solid {PALETTE.accent};
}}

/* ---- Checkboxes ---- */
QCheckBox {{
    color: {PALETTE.text};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {PALETTE.border};
    border-radius: 3px;
    background-color: {PALETTE.bg};
}}
QCheckBox::indicator:checked {{
    background-color: {PALETTE.accent};
    border-color: {PALETTE.accent};
}}

/* ---- Scrollbars ---- */
QScrollBar:vertical {{
    background: {PALETTE.bg_alt};
    width: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {PALETTE.border};
    border-radius: 5px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {PALETTE.text_dim};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background: {PALETTE.bg_alt};
    height: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:horizontal {{
    background: {PALETTE.border};
    border-radius: 5px;
    min-width: 24px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
}}

/* ---- Status bar ---- */
QStatusBar {{
    background-color: {PALETTE.bg_alt};
    border-top: 1px solid {PALETTE.border};
    color: {PALETTE.text_dim};
}}
QStatusBar QLabel {{
    color: {PALETTE.text_dim};
    padding: 0 8px;
}}

/* ---- Dock ---- */
QDockWidget {{
    color: {PALETTE.text};
    titlebar-close-icon: none;
}}
QDockWidget::title {{
    background: {PALETTE.bg_alt};
    padding: 6px;
}}

/* ---- Dialogs ---- */
QDialog {{
    background-color: {PALETTE.bg_alt};
}}
QMessageBox {{
    background-color: {PALETTE.bg_alt};
}}
QGroupBox {{
    border: 1px solid {PALETTE.border};
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: {PALETTE.text_dim};
}}
"""
