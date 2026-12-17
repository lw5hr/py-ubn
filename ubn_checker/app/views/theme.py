#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Light and dark themes for the Qt interface.

Colors are role-based tokens (surface, text, accent...). apply_theme() sets the
Fusion style, a QPalette and a small stylesheet built from the same tokens, and
returns the matching ChartTheme for matplotlib charts.

Author: LW5HR
"""

import sys
from dataclasses import dataclass

from PyQt6.QtGui import QColor, QPalette, QFont
from PyQt6.QtWidgets import QApplication

from ..reports.charts import ChartTheme, LIGHT as LIGHT_CHART, DARK as DARK_CHART

THEME_SYSTEM, THEME_LIGHT, THEME_DARK = "system", "light", "dark"


@dataclass(frozen=True)
class Tokens:
    window: str          # app background behind cards
    surface: str         # cards, tables, charts
    surface_alt: str     # headers, alternate rows, hover
    border: str
    text: str
    text2: str           # secondary text
    accent: str          # interactive color (primary button, selection)
    accent_hover: str
    text_on_accent: str
    focus: str
    chart: ChartTheme


LIGHT = Tokens(
    window="#f4f5f7", surface="#ffffff", surface_alt="#f0f2f5", border="#dfe2e6",
    text="#191919", text2="#5f6368", accent="#1b64be", accent_hover="#1757ac",
    text_on_accent="#ffffff", focus="#257de0", chart=LIGHT_CHART,
)

DARK = Tokens(
    window="#17181a", surface="#1f2023", surface_alt="#26282c", border="#36393e",
    text="#ececec", text2="#a0a4ab", accent="#338ced", accent_hover="#519ced",
    text_on_accent="#0b0b0c", focus="#6aabf1", chart=DARK_CHART,
)


def system_prefers_dark() -> bool:
    """Windows 'apps use dark mode' setting (Qt 6.4 has no colorScheme API)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return value == 0
    except OSError:
        return False


def resolve(mode: str) -> Tokens:
    if mode == THEME_DARK:
        return DARK
    if mode == THEME_LIGHT:
        return LIGHT
    return DARK if system_prefers_dark() else LIGHT


def _palette(t: Tokens) -> QPalette:
    p = QPalette()
    role = QPalette.ColorRole
    group = QPalette.ColorGroup
    p.setColor(role.Window, QColor(t.window))
    p.setColor(role.WindowText, QColor(t.text))
    p.setColor(role.Base, QColor(t.surface))
    p.setColor(role.AlternateBase, QColor(t.surface_alt))
    p.setColor(role.Text, QColor(t.text))
    p.setColor(role.Button, QColor(t.surface))
    p.setColor(role.ButtonText, QColor(t.text))
    p.setColor(role.ToolTipBase, QColor(t.surface))
    p.setColor(role.ToolTipText, QColor(t.text))
    p.setColor(role.PlaceholderText, QColor(t.text2))
    p.setColor(role.Highlight, QColor(t.accent))
    p.setColor(role.HighlightedText, QColor(t.text_on_accent))
    p.setColor(role.Link, QColor(t.accent))
    p.setColor(role.Mid, QColor(t.border))
    p.setColor(role.Midlight, QColor(t.surface_alt))
    p.setColor(role.Dark, QColor(t.border))
    for r in (role.WindowText, role.Text, role.ButtonText):
        p.setColor(group.Disabled, r, QColor(t.text2))
    return p


def _stylesheet(t: Tokens) -> str:
    return f"""
    QToolBar {{ background: {t.surface}; border: none; border-bottom: 1px solid {t.border};
                padding: 4px 8px; spacing: 6px; }}
    QToolBar QToolButton {{ padding: 5px 10px; border-radius: 6px; }}
    QToolBar QToolButton:hover {{ background: {t.surface_alt}; }}
    QToolBar QToolButton:focus {{ outline: none; border: 1px solid {t.focus}; }}

    QTabWidget::pane {{ border: 1px solid {t.border}; border-radius: 8px; top: -1px;
                        background: {t.window}; }}
    QTabBar::tab {{ padding: 7px 16px; margin-right: 2px; color: {t.text2};
                    border: none; border-bottom: 2px solid transparent; }}
    QTabBar::tab:selected {{ color: {t.text}; border-bottom: 2px solid {t.accent}; }}
    QTabBar::tab:hover:!selected {{ color: {t.text}; }}

    QFrame#card {{ background: {t.surface}; border: 1px solid {t.border}; border-radius: 8px; }}
    QFrame#contextBar {{ background: {t.surface}; border-bottom: 1px solid {t.border}; }}
    QLabel#cardLabel {{ color: {t.text2}; font-size: 8pt; font-weight: 600;
                        letter-spacing: 0.5px; }}
    QLabel#cardValue {{ font-size: 18pt; font-weight: 600; }}
    QLabel#cardSub, QLabel#muted {{ color: {t.text2}; }}
    QLabel#sectionTitle {{ font-size: 11pt; font-weight: 600; }}
    QLabel#pageTitle {{ font-size: 15pt; font-weight: 600; }}
    QLabel#heroTitle {{ font-size: 20pt; font-weight: 600; }}
    QLabel#stepNumber {{ background: {t.accent}; color: {t.text_on_accent};
                         border-radius: 14px; font-weight: 700; }}
    QLabel#stepNumberDone {{ background: {t.surface_alt}; color: {t.text};
                             border-radius: 14px; font-weight: 700; }}

    QTableView {{ background: {t.surface}; alternate-background-color: {t.surface_alt};
                  gridline-color: {t.border}; border: 1px solid {t.border};
                  border-radius: 6px; selection-background-color: {t.accent};
                  selection-color: {t.text_on_accent}; }}
    QHeaderView::section {{ background: {t.surface_alt}; color: {t.text2}; border: none;
                            border-bottom: 1px solid {t.border}; padding: 5px 6px;
                            font-weight: 600; }}

    QPushButton {{ padding: 6px 14px; border-radius: 6px; border: 1px solid {t.border};
                   background: {t.surface}; }}
    QPushButton:hover {{ background: {t.surface_alt}; }}
    QPushButton:focus {{ border: 1px solid {t.focus}; }}
    QPushButton#primary {{ background: {t.accent}; color: {t.text_on_accent};
                           border: 1px solid {t.accent}; font-weight: 600; }}
    QPushButton#primary:hover {{ background: {t.accent_hover}; }}
    QPushButton:disabled {{ color: {t.text2}; background: {t.surface_alt}; }}

    QComboBox, QLineEdit {{ padding: 4px 8px; border: 1px solid {t.border}; border-radius: 6px;
                            background: {t.surface}; min-height: 20px; }}
    QComboBox:focus, QLineEdit:focus {{ border: 1px solid {t.focus}; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QSplitter::handle {{ background: transparent; }}
    QStatusBar {{ background: {t.surface}; border-top: 1px solid {t.border}; color: {t.text2}; }}
    QToolTip {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.border};
                padding: 4px; }}
    """


def apply_theme(app: QApplication, mode: str) -> Tokens:
    """Apply the theme to the whole application and return its tokens."""
    t = resolve(mode)
    app.setStyle("Fusion")
    font = QFont("Segoe UI", 10) if sys.platform == "win32" else app.font()
    app.setFont(font)
    app.setPalette(_palette(t))
    app.setStyleSheet(_stylesheet(t))
    return t
