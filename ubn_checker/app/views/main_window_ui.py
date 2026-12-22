#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main Window UI

Builds the widgets of the main window: menu bar, toolbar, a welcome page that
guides the two loading steps, and the results tabs (Summary, Operators, Bands,
Errors, Lost Mults, Run vs Inband, Timeline, Insights).

The view only displays data. The controller computes an Analysis
(reports/insights.py) and calls render(); charts come from reports/charts.py so
the app and the PDF report draw the same thing.

Author: LW5HR
"""

import csv

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QAction, QActionGroup, QColor, QFont, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QToolButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter, QTabWidget, QMenu,
    QStatusBar, QFileDialog, QMessageBox, QProgressBar, QComboBox, QLineEdit,
    QFrame, QScrollArea, QStackedWidget, QToolBar, QSizePolicy, QStyle,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from ..reports import charts
from ..reports.insights import TYPE_ORDER, MIN_SAMPLE, CALL_PATTERNS, band_key
from . import theme as theme_mod


# --------------------------------------------------------------------------
# Small building blocks
# --------------------------------------------------------------------------
class _NumericItem(QTableWidgetItem):
    """Table item that shows formatted text but sorts by its numeric value."""

    def __init__(self, value, text=None):
        super().__init__(str(value) if text is None else text)
        self._value = value
        self.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def __lt__(self, other):
        if isinstance(other, _NumericItem):
            return self._value < other._value
        return super().__lt__(other)


def _item(text) -> QTableWidgetItem:
    return QTableWidgetItem("" if text is None else str(text))


def _table(headers, sortable=True, stretch_last=False) -> QTableWidget:
    t = QTableWidget()
    t.setColumnCount(len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    t.setShowGrid(False)
    t.setSortingEnabled(sortable)
    h = t.horizontalHeader()
    h.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    h.setHighlightSections(False)
    if stretch_last:
        h.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        h.setStretchLastSection(True)
    return t


def _label(text="", name=None, wrap=False) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    lbl.setWordWrap(wrap)
    return lbl


def _card(layout_cls=QVBoxLayout, margins=(14, 12, 14, 12)):
    frame = QFrame()
    frame.setObjectName("card")
    layout = layout_cls(frame)
    layout.setContentsMargins(*margins)
    return frame, layout


def _dot_icon(color: str, size: int = 10) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(QColor(color))
    return QIcon(pix)


class KpiCard(QFrame):
    """Card with a small label, a large value and a secondary line."""

    def __init__(self, label: str):
        super().__init__()
        self.setObjectName("card")
        self._stripe = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(2)
        self.lbl = _label(label.upper(), "cardLabel")
        self.value = _label("–", "cardValue")
        self.sub = _label("", "cardSub")
        lay.addWidget(self.lbl)
        lay.addWidget(self.value)
        lay.addWidget(self.sub)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set(self, value: str, sub: str = ""):
        self.value.setText(value)
        self.sub.setText(sub)
        self.setAccessibleName(f"{self.lbl.text()}: {value}. {sub}")

    def set_stripe(self, color, border):
        """Colored top edge that ties the card to the chart color of its error type."""
        self.setStyleSheet(
            f"QFrame#card {{ border: 1px solid {border}; border-top: 3px solid {color}; }}"
            if color else "")


class ChartView(QWidget):
    """A matplotlib canvas that redraws through a charts.draw_* function."""

    def __init__(self, height=4.0):
        super().__init__()
        self.figure = Figure(figsize=(8, height), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.canvas)

    def draw(self, fn, *args, **kwargs):
        fn(self.figure, *args, **kwargs)
        self.canvas.draw_idle()


# --------------------------------------------------------------------------
# Main window UI
# --------------------------------------------------------------------------
class MainWindowUI:
    """Creates and manages the widgets of the main window."""

    def setup_ui(self, main_window):
        self.main_window = main_window
        self.tokens = theme_mod.LIGHT
        main_window.resize(1280, 820)
        main_window.setMinimumSize(900, 600)

        self._create_actions(main_window)
        self._create_menu_bar(main_window)
        self._create_toolbar(main_window)

        central = QWidget()
        main_window.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._create_context_bar()
        root.addWidget(self.context_bar)

        self.stack = QStackedWidget()
        root.addWidget(self.stack)
        self.stack.addWidget(self._create_welcome_page())

        tabs_page = QWidget()
        tabs_layout = QVBoxLayout(tabs_page)
        tabs_layout.setContentsMargins(12, 10, 12, 10)
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        self.tab_widget.tabBar().setDrawBase(False)
        tabs_layout.addWidget(self.tab_widget)
        self.stack.addWidget(tabs_page)

        self.tab_widget.addTab(self._create_summary_tab(), "Summary")
        self.tab_widget.addTab(self._create_operators_tab(), "Operators")
        self.tab_widget.addTab(self._create_bands_tab(), "Bands")
        self.tab_widget.addTab(self._create_errors_tab(), "Errors")
        self.tab_widget.addTab(self._create_lost_mults_tab(), "Lost Mults")
        self.station_tab_index = self.tab_widget.addTab(self._create_station_tab(), "Run vs Inband")
        self.tab_widget.addTab(self._create_timeline_tab(), "Timeline")
        self.tab_widget.addTab(self._create_insights_tab(), "Insights")

        self._create_status_bar(main_window)
        self.show_welcome()

    # ---- actions, menus, toolbar -------------------------------------------
    def _create_actions(self, w):
        icon = w.style().standardIcon
        SP = QStyle.StandardPixmap
        self.action_open_adif = QAction(icon(SP.SP_DialogOpenButton), "Open &ADIF…", w)
        self.action_open_adif.setShortcut("Ctrl+O")
        self.action_open_adif.setToolTip("Open the ADIF log exported from your logger (Ctrl+O)")
        self.action_open_ubn = QAction(icon(SP.SP_FileDialogContentsView), "Open &UBN…", w)
        self.action_open_ubn.setShortcut("Ctrl+U")
        self.action_open_ubn.setToolTip("Open the UBN log-checking report (Ctrl+U)")
        self.action_export_pdf = QAction(icon(SP.SP_DialogSaveButton), "Export &PDF report…", w)
        self.action_export_pdf.setShortcut("Ctrl+P")
        self.action_export_excel = QAction("Export to &Excel…", w)
        self.action_export_csv = QAction("Export to &CSV…", w)
        self.action_share_email = QAction("Share via &Email…", w)
        self.action_copy_to_clipboard = QAction("&Copy Path to Clipboard", w)
        self.action_open_folder = QAction("Open Containing &Folder", w)
        self.action_exit = QAction("E&xit", w)
        self.action_about = QAction("&About UBN Checker", w)

        self.theme_group = QActionGroup(w)
        self.theme_actions = {}
        for mode, text in ((theme_mod.THEME_SYSTEM, "Use &system setting"),
                           (theme_mod.THEME_LIGHT, "&Light"),
                           (theme_mod.THEME_DARK, "&Dark")):
            act = QAction(text, w, checkable=True)
            act.setData(mode)
            self.theme_group.addAction(act)
            self.theme_actions[mode] = act
        self.export_actions = [self.action_export_pdf, self.action_export_excel,
                               self.action_export_csv]

    def _create_menu_bar(self, w):
        mb = w.menuBar()
        m_file = mb.addMenu("&File")
        m_file.addAction(self.action_open_adif)
        m_file.addAction(self.action_open_ubn)
        m_file.addSeparator()
        m_export = m_file.addMenu("&Export")
        for a in self.export_actions:
            m_export.addAction(a)
        m_share = m_file.addMenu("&Share")
        m_share.addAction(self.action_share_email)
        m_share.addAction(self.action_copy_to_clipboard)
        m_share.addAction(self.action_open_folder)
        m_file.addSeparator()
        m_file.addAction(self.action_exit)

        m_view = mb.addMenu("&View")
        m_theme = m_view.addMenu("&Theme")
        for act in self.theme_actions.values():
            m_theme.addAction(act)

        m_help = mb.addMenu("&Help")
        m_help.addAction(self.action_about)

    def _create_toolbar(self, w):
        tb = QToolBar("Main")
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        w.addToolBar(tb)
        tb.addAction(self.action_open_adif)
        tb.addAction(self.action_open_ubn)
        tb.addSeparator()
        tb.addAction(self.action_export_pdf)
        more = QToolButton()
        more.setText("More exports")
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(more)
        menu.addAction(self.action_export_excel)
        menu.addAction(self.action_export_csv)
        more.setMenu(menu)
        self.btn_more_exports = more
        tb.addWidget(more)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        tb.addWidget(spacer)
        theme_btn = QToolButton()
        theme_btn.setText("Theme")
        theme_btn.setToolTip("Light, dark or the Windows setting")
        theme_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tmenu = QMenu(theme_btn)
        for act in self.theme_actions.values():
            tmenu.addAction(act)
        theme_btn.setMenu(tmenu)
        tb.addWidget(theme_btn)
        self.toolbar = tb

    def _create_context_bar(self):
        self.context_bar = QFrame()
        self.context_bar.setObjectName("contextBar")
        lay = QHBoxLayout(self.context_bar)
        lay.setContentsMargins(16, 10, 16, 10)
        col = QVBoxLayout()
        col.setSpacing(0)
        self.lbl_title = _label("", "pageTitle")
        self.lbl_meta = _label("", "muted")
        self.lbl_title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        col.addWidget(self.lbl_title)
        col.addWidget(self.lbl_meta)
        lay.addLayout(col)
        lay.addStretch()
        self.lbl_files = _label("", "muted")
        self.lbl_files.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.lbl_files)
        # kept for compatibility with older controller code
        self.lbl_current_file = self.lbl_files

    def _create_status_bar(self, w):
        self.status_bar = QStatusBar(w)
        w.setStatusBar(self.status_bar)
        self.loading_label = QLabel("")
        self.status_bar.addWidget(self.loading_label)
        self.lbl_status_stats = QLabel("")
        self.status_bar.addPermanentWidget(self.lbl_status_stats)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(180)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)

    # ---- welcome page --------------------------------------------------------
    def _create_welcome_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        card, lay = _card(margins=(32, 28, 32, 28))
        card.setMaximumWidth(620)
        card.setMinimumWidth(520)
        lay.setSpacing(10)
        lay.addWidget(_label("Check your contest log", "heroTitle"))
        lay.addWidget(_label(
            "UBN Checker matches the sponsor's log-checking report (UBN) with your ADIF log "
            "and shows error rates by operator, band and time.", "muted", wrap=True))
        lay.addSpacing(12)

        def step(number, title, hint, button_text, action):
            box = QHBoxLayout()
            box.setSpacing(14)
            badge = _label(str(number), "stepNumber")
            badge.setFixedSize(28, 28)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
            text = QVBoxLayout()
            text.setSpacing(2)
            text.addWidget(_label(title, "sectionTitle"))
            status = _label(hint, "muted", wrap=True)
            text.addWidget(status)
            box.addLayout(text, 1)
            btn = QPushButton(button_text)
            btn.clicked.connect(action.trigger)
            box.addWidget(btn, 0, Qt.AlignmentFlag.AlignVCenter)
            lay.addLayout(box)
            return badge, status, btn

        self.step1_badge, self.step1_status, self.btn_welcome_adif = step(
            1, "Load the ADIF log", "Exported from your logger (N1MM+, DXLog, Win-Test…).",
            "Open ADIF…", self.action_open_adif)
        lay.addSpacing(6)
        self.step2_badge, self.step2_status, self.btn_welcome_ubn = step(
            2, "Load the UBN report", "The .txt log-checking report from the contest sponsor.",
            "Open UBN…", self.action_open_ubn)
        lay.addSpacing(14)
        lay.addWidget(_label("Tip: you can also drop both files on this window.", "muted"))
        self._set_welcome_step(adif_loaded=False)

        row.addWidget(card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(2)
        return page

    def _set_welcome_step(self, adif_loaded: bool, adif_text: str = ""):
        self.btn_welcome_adif.setObjectName("" if adif_loaded else "primary")
        self.btn_welcome_ubn.setObjectName("primary" if adif_loaded else "")
        self.btn_welcome_ubn.setEnabled(adif_loaded)
        self.step1_badge.setText("✓" if adif_loaded else "1")
        self.step1_badge.setObjectName("stepNumberDone" if adif_loaded else "stepNumber")
        self.step2_badge.setObjectName("stepNumber" if adif_loaded else "stepNumberDone")
        if adif_loaded:
            self.step1_status.setText(adif_text)
            self.btn_welcome_adif.setText("Change…")
        for wdg in (self.btn_welcome_adif, self.btn_welcome_ubn, self.step1_badge,
                    self.step2_badge):
            wdg.style().unpolish(wdg)
            wdg.style().polish(wdg)

    def show_welcome(self, adif_loaded: bool = False, adif_text: str = ""):
        self._set_welcome_step(adif_loaded, adif_text)
        self.stack.setCurrentIndex(0)
        (self.btn_welcome_ubn if adif_loaded else self.btn_welcome_adif).setFocus()
        self.context_bar.setVisible(False)
        self.action_open_ubn.setEnabled(adif_loaded)
        for a in self.export_actions:
            a.setEnabled(False)
        self.btn_more_exports.setEnabled(False)
        self.lbl_status_stats.setText(adif_text)

    # ---- Summary ---------------------------------------------------------------
    def _create_summary_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        scroll.setWidget(page)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        lay.setSpacing(12)

        kpis = QHBoxLayout()
        kpis.setSpacing(12)
        self.kpi_score = KpiCard("Final score")
        self.kpi_qsos = KpiCard("Final QSOs")
        self.kpi_rate = KpiCard("Error rate")
        self.kpi_mults = KpiCard("Final mults")
        for c in (self.kpi_score, self.kpi_qsos, self.kpi_rate, self.kpi_mults):
            kpis.addWidget(c)
        lay.addLayout(kpis)

        errs = QHBoxLayout()
        errs.setSpacing(12)
        self.err_cards = {t: KpiCard(t) for t in TYPE_ORDER}
        self.err_cards["Bad Call"].lbl.setText("BAD CALL")
        self.err_cards["Bad Exchange"].lbl.setText("BAD EXCHANGE")
        self.card_dupes = KpiCard("Dupes removed")
        self.card_unique = KpiCard("Unique calls")
        for c in list(self.err_cards.values()) + [self.card_dupes, self.card_unique]:
            c.value.setStyleSheet("font-size: 14pt; font-weight: 600;")
            errs.addWidget(c)
        lay.addLayout(errs)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)
        fcard, flay = _card()
        flay.addWidget(_label("Key findings", "sectionTitle"))
        self.lbl_findings = _label("", wrap=True)
        self.lbl_findings.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_findings.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.lbl_findings.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        flay.addWidget(self.lbl_findings, 1)
        bottom.addWidget(fcard, 2)

        ccard, clay = _card()
        clay.addWidget(_label("Error rate by operator", "sectionTitle"))
        self.chart_summary_ops = ChartView(height=3.6)
        self.chart_summary_ops.setMinimumHeight(320)
        clay.addWidget(self.chart_summary_ops, 1)
        bottom.addWidget(ccard, 3)
        lay.addLayout(bottom, 1)
        return scroll

    # ---- Operators -------------------------------------------------------------
    def _create_operators_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        self.table_operator_stats = _table(
            ["#", "Operator", "QSOs", "NIL", "Bad Call", "Bad Exchange", "Errors",
             "Error %", "vs. team"])
        self.table_operator_stats.horizontalHeaderItem(8).setToolTip(
            "Difference from the team error rate, in percentage points")
        lay.addWidget(self.table_operator_stats, 1)
        self.lbl_operators_note = _label("", "muted", wrap=True)
        lay.addWidget(self.lbl_operators_note)
        return page

    # ---- Bands -----------------------------------------------------------------
    def _create_bands_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        splitter = QSplitter(Qt.Orientation.Vertical)

        top = QWidget()
        tl = QVBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.addWidget(_label("Error rate by operator and band", "sectionTitle"))
        tl.addWidget(_label(
            f"Errors on the band ÷ the operator's QSOs on that band. "
            f"Cells with fewer than {MIN_SAMPLE} QSOs are not shaded.", "muted", wrap=True))
        self.table_heatmap = _table(["Operator"], sortable=False)
        self.table_heatmap.setAlternatingRowColors(False)
        self.table_heatmap.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        tl.addWidget(self.table_heatmap)
        self.heat_legend = QHBoxLayout()
        self.heat_legend.setSpacing(0)
        tl.addLayout(self.heat_legend)
        tl.addStretch()
        splitter.addWidget(top)

        bottom = QWidget()
        bl = QVBoxLayout(bottom)
        bl.setContentsMargins(0, 8, 0, 0)
        bl.addWidget(_label("Detail by operator and band", "sectionTitle"))
        self.table_band_report = _table(
            ["Operator", "Band", "QSOs", "NIL", "Bad Call", "Bad Exchange", "Errors",
             "Band Error %", "% of Op. Total"])
        hdr = self.table_band_report.horizontalHeaderItem
        hdr(7).setToolTip("Errors on this band ÷ the operator's QSOs on this band")
        hdr(8).setToolTip("Errors on this band ÷ all of the operator's QSOs "
                          "(the band's share of the operator's error rate)")
        bl.addWidget(self.table_band_report, 1)
        splitter.addWidget(bottom)
        splitter.setSizes([380, 320])
        lay.addWidget(splitter)
        return page

    # ---- Errors ----------------------------------------------------------------
    def _create_errors_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        bar = QHBoxLayout()
        bar.setSpacing(8)

        def combo(label):
            bar.addWidget(_label(label, "muted"))
            c = QComboBox()
            c.setMinimumWidth(110)
            c.currentIndexChanged.connect(self._apply_error_filter)
            bar.addWidget(c)
            return c

        self.cmb_qso_operator = combo("Operator")
        self.cmb_qso_type = combo("Type")
        self.cmb_qso_band = combo("Band")
        self.txt_qso_search = QLineEdit()
        self.txt_qso_search.setPlaceholderText("Search call…")
        self.txt_qso_search.setClearButtonEnabled(True)
        self.txt_qso_search.setMaximumWidth(220)
        self.txt_qso_search.textChanged.connect(self._apply_error_filter)
        bar.addWidget(self.txt_qso_search)
        bar.addStretch()
        self.lbl_qso_count = _label("", "muted")
        bar.addWidget(self.lbl_qso_count)
        self.btn_export_error_qsos = QPushButton("Export CSV")
        self.btn_export_error_qsos.clicked.connect(self._export_error_qsos)
        bar.addWidget(self.btn_export_error_qsos)
        lay.addLayout(bar)

        self.table_qsos = _table(["UTC", "Operator", "Band", "Mode", "Type", "Logged call",
                                  "Exchange", "Correct", "Station"])
        lay.addWidget(self.table_qsos, 1)
        self._all_error_qsos = []
        return page

    # ---- Lost multipliers ------------------------------------------------------
    def _create_lost_mults_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        bar = QHBoxLayout()
        bar.addWidget(_label("Operator", "muted"))
        self.cmb_lost_mults_operator = QComboBox()
        self.cmb_lost_mults_operator.setMinimumWidth(110)
        self.cmb_lost_mults_operator.currentIndexChanged.connect(self._apply_lost_mults_filter)
        bar.addWidget(self.cmb_lost_mults_operator)
        bar.addStretch()
        self.lbl_lost_mults_summary = _label("", "muted")
        bar.addWidget(self.lbl_lost_mults_summary)
        self.btn_export_lost_mults = QPushButton("Export CSV")
        self.btn_export_lost_mults.clicked.connect(self._export_lost_mults)
        bar.addWidget(self.btn_export_lost_mults)
        lay.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.table_lost_mults = _table(["UTC", "Operator", "Band", "Mode", "Logged call",
                                        "Correct", "Reason"])
        splitter.addWidget(self.table_lost_mults)
        ccard, clay = _card()
        clay.addWidget(_label("Lost multipliers by operator", "sectionTitle"))
        self.chart_lost = ChartView(height=2.6)
        clay.addWidget(self.chart_lost)
        splitter.addWidget(ccard)
        splitter.setSizes([380, 260])
        lay.addWidget(splitter, 1)
        self._all_lost_mults = []
        return page

    # ---- Run vs Inband ---------------------------------------------------------
    def _create_station_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.table_station = _table(["Operator", "Run QSOs", "Inband QSOs", "Total QSOs",
                                     "Run %", "Inband %"])
        splitter.addWidget(self.table_station)
        ccard, clay = _card()
        clay.addWidget(_label("Run vs Inband QSOs by operator", "sectionTitle"))
        self.chart_station = ChartView(height=2.6)
        clay.addWidget(self.chart_station)
        splitter.addWidget(ccard)
        splitter.setSizes([260, 320])
        lay.addWidget(splitter)
        return page

    # ---- Timeline --------------------------------------------------------------
    def _create_timeline_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        card, clay = _card()
        clay.addWidget(_label("QSOs and error rate over the contest", "sectionTitle"))
        clay.addWidget(_label(
            f"Team totals in 3-hour blocks (UTC). Blocks with fewer than {MIN_SAMPLE} QSOs "
            f"are left out. The dashed line is the team average.", "muted", wrap=True))
        self.chart_timeline = ChartView(height=5)
        clay.addWidget(self.chart_timeline, 1)
        lay.addWidget(card, 1)
        return page

    # ---- Insights --------------------------------------------------------------
    def _create_insights_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 12, 4, 4)
        lay.setSpacing(10)
        fcard, flay = _card()
        flay.addWidget(_label("Key findings", "sectionTitle"))
        self.lbl_insights_findings = _label("", wrap=True)
        self.lbl_insights_findings.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_insights_findings.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        flay.addWidget(self.lbl_insights_findings)
        lay.addWidget(fcard)

        lay.addWidget(_label("By operator", "sectionTitle"))
        self.table_insights = _table(["Operator", "Error %", "vs. team", "Main error",
                                      "Weakest band", "Bad Call patterns", "Suggestions"],
                                     sortable=False)
        h = self.table_insights.horizontalHeader()
        for col in range(6):
            h.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table_insights.setWordWrap(True)
        self.table_insights.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table_insights, 1)
        lay.addWidget(_label(
            "Suggestions come from fixed rules that compare each operator with the team, "
            "not from AI. Review them in context.", "muted", wrap=True))
        return page

    # ======================================================================
    # Rendering
    # ======================================================================
    def render(self, a, ubn_result, summary, station_stats, tokens, files_text=""):
        """Fill every tab from an Analysis (see reports/insights.py)."""
        self.tokens = tokens
        self._data = (a, ubn_result, summary, station_stats)
        self.stack.setCurrentIndex(1)
        self.status_bar.clearMessage()
        self.context_bar.setVisible(True)
        self.action_open_ubn.setEnabled(True)
        for act in self.export_actions:
            act.setEnabled(True)
        self.btn_more_exports.setEnabled(True)

        self.lbl_title.setText(a.title or "Log checking results")
        meta = [a.header.get("category", ""),
                f"{len([r for r in a.operators if r.ranked])} operators",
                f"UBN processed {a.header['processed']}" if a.header.get("processed") else ""]
        self.lbl_meta.setText("  ·  ".join(m for m in meta if m))
        self.lbl_files.setText(files_text)
        self.lbl_status_stats.setText(
            f"{a.total_qsos:,} QSOs  ·  {a.total_errors} errors  ·  {a.team_rate:.2f}%")

        self._render_summary(a, summary)
        self._render_operators(a)
        self._render_bands(a, ubn_result)
        self._render_errors(ubn_result.error_qsos)
        self._render_lost_mults(ubn_result.lost_multipliers)
        self._render_station(station_stats)
        self._render_timeline(a)
        self._render_insights(a)

    def rerender(self, tokens):
        """Redraw with new theme tokens (after a theme change)."""
        if getattr(self, "_data", None):
            a, ubn_result, summary, station_stats = self._data
            self.render(a, ubn_result, summary, station_stats, tokens, self.lbl_files.text())
        else:
            self.tokens = tokens

    def _findings_html(self, a) -> str:
        t = self.tokens
        items = "".join(f"<li style='margin-bottom:6px'>{f}</li>" for f in a.findings)
        return (f"<ul style='margin-left:-22px; color:{t.text}'>{items}</ul>"
                if items else f"<span style='color:{t.text2}'>No findings.</span>")

    def _render_summary(self, a, s):
        if s and s.raw_score:
            red = (s.raw_score - s.final_score) / s.raw_score * 100
            self.kpi_score.set(f"{s.final_score:,}", f"raw {s.raw_score:,}  ·  −{red:.1f}%")
        else:
            self.kpi_score.set("–", "not in the UBN report")
        if s and s.raw_qso:
            self.kpi_qsos.set(f"{s.final_qso:,}",
                              f"raw {s.raw_qso:,}  ·  −{s.raw_qso - s.final_qso:,}")
        else:
            self.kpi_qsos.set(f"{a.total_qsos:,}", "from the ADIF, dupes excluded")
        self.kpi_rate.set(f"{a.team_rate:.2f}%", f"{a.total_errors} errors")
        if s and s.raw_mults:
            self.kpi_mults.set(f"{s.final_mults:,}",
                               f"raw {s.raw_mults:,}  ·  −{s.raw_mults - s.final_mults}")
        else:
            self.kpi_mults.set("–", "not in the UBN report")

        base = (s.raw_qso if s and s.raw_qso else a.total_qsos) or 1
        for etype, card in self.err_cards.items():
            n = a.type_counts[etype]
            card.set(f"{n:,}", f"{n / base * 100:.2f}% of QSOs")
            card.set_stripe(self.tokens.chart.type_colors[etype], self.tokens.border)
        dupes = s.duplicates_removed if s else 0
        unique = s.calls_unique if s else 0
        self.card_dupes.set(f"{dupes:,}", "not counted as errors")
        self.card_unique.set(f"{unique:,}", "kept, not removed")

        self.lbl_findings.setText(self._findings_html(a))
        self.chart_summary_ops.draw(charts.draw_operator_rates, a, self.tokens.chart)

    def _render_operators(self, a):
        t = self.table_operator_stats
        t.setSortingEnabled(False)
        t.setRowCount(0)
        muted = QColor(self.tokens.text2)
        bold = QFont()
        bold.setBold(True)
        for i, r in enumerate(a.operators):
            t.insertRow(i)
            cells = [
                _NumericItem(r.rank if r.ranked else 999, str(r.rank) if r.ranked else ""),
                _item(r.op),
                _NumericItem(r.qsos, f"{r.qsos:,}"),
                _NumericItem(r.nil), _NumericItem(r.bad_call), _NumericItem(r.bad_exch),
                _NumericItem(r.errors),
                _NumericItem(r.rate, f"{r.rate:.2f}%"),
                _NumericItem(r.vs_team if r.ranked else 0,
                             f"{r.vs_team:+.2f}" if r.ranked else ""),
            ]
            cells[7].setFont(bold)
            for c, cell in enumerate(cells):
                if not r.ranked:
                    cell.setForeground(muted)
                t.setItem(i, c, cell)
        t.setSortingEnabled(True)
        note = (f"Team: {a.total_qsos:,} QSOs, {a.total_errors} errors, "
                f"{a.team_rate:.2f}%. Each rate is the operator's errors ÷ their own QSOs "
                f"(dupes excluded).")
        if any(not r.ranked for r in a.operators):
            note += f" Grey rows have fewer than {MIN_SAMPLE} QSOs and are not ranked."
        self.lbl_operators_note.setText(note)

    def _render_bands(self, a, ubn_result):
        chart_t = self.tokens.chart
        ops = [r for r in a.operators if r.ranked]
        bands = a.bands
        hm = self.table_heatmap
        hm.clear()
        hm.setColumnCount(len(bands) + 2)
        hm.setHorizontalHeaderLabels(["Operator"] + bands + ["All"])
        hm.setRowCount(len(ops) + 1)
        bold = QFont()
        bold.setBold(True)

        def cell(e, q, shade=True):
            if not q:
                it = _item("–")
                it.setForeground(QColor(self.tokens.text2))
            else:
                rate = e / q * 100
                it = _item(f"{rate:.1f}%\n{e}/{q}")
                it.setToolTip(f"{e} errors in {q} QSOs")
                if shade and q >= MIN_SAMPLE:
                    idx = chart_t.heat_index(rate)
                    it.setBackground(QColor(chart_t.seq_ramp[idx]))
                    it.setForeground(QColor(chart_t.seq_ink[idx]))
                elif q < MIN_SAMPLE:
                    it.setForeground(QColor(self.tokens.text2))
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            return it

        for ri, r in enumerate(ops):
            hm.setItem(ri, 0, _item(r.op))
            for ci, b in enumerate(bands, start=1):
                e, q = a.matrix.get(r.op, {}).get(b, (0, 0))
                hm.setItem(ri, ci, cell(e, q))
            hm.setItem(ri, len(bands) + 1, cell(r.errors, r.qsos, shade=False))
        team = _item("Team")
        team.setFont(bold)
        hm.setItem(len(ops), 0, team)
        for ci, b in enumerate(bands, start=1):
            e, q = a.team_band[b]
            hm.setItem(len(ops), ci, cell(e, q, shade=False))
        hm.setItem(len(ops), len(bands) + 1, cell(a.total_errors, a.total_qsos, shade=False))
        hm.resizeRowsToContents()
        height = hm.horizontalHeader().sizeHint().height() + 4
        height += sum(hm.rowHeight(r) for r in range(hm.rowCount()))
        hm.setMinimumHeight(min(height, 460))
        hm.setMaximumHeight(height)

        while self.heat_legend.count():
            w = self.heat_legend.takeAt(0).widget()
            if w:
                w.hide()  # out of the layout but still painted until deleted
                w.deleteLater()
        bins = chart_t.seq_bins
        labels = ["< 1%"] + [f"{x}–{y}%" for x, y in zip(bins, bins[1:])] + [f"≥ {bins[-1]}%"]
        for color, ink, text in zip(chart_t.seq_ramp, chart_t.seq_ink, labels):
            sw = QLabel(text)
            sw.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sw.setFixedSize(64, 20)
            sw.setStyleSheet(f"background:{color}; color:{ink}; font-size:8pt;")
            self.heat_legend.addWidget(sw)
        self.heat_legend.addStretch()

        # detail table
        t = self.table_band_report
        t.setSortingEnabled(False)
        t.setRowCount(0)
        rows = []
        for op, stats in ubn_result.operator_stats.items():
            for band, bs in stats.band_stats.items():
                rows.append((op or "(blank)", band, bs))
        rows.sort(key=lambda x: (x[0], band_key(x[1])))
        for i, (op, band, bs) in enumerate(rows):
            t.insertRow(i)
            t.setItem(i, 0, _item(op))
            t.setItem(i, 1, _item(band))
            t.setItem(i, 2, _NumericItem(bs.total_qsos))
            t.setItem(i, 3, _NumericItem(bs.nil_errors))
            t.setItem(i, 4, _NumericItem(bs.bad_call_errors))
            t.setItem(i, 5, _NumericItem(bs.bad_exchange_errors))
            t.setItem(i, 6, _NumericItem(bs.total_errors))
            t.setItem(i, 7, _NumericItem(bs.band_error_percentage,
                                         f"{bs.band_error_percentage:.2f}%"))
            t.setItem(i, 8, _NumericItem(bs.error_percentage, f"{bs.error_percentage:.2f}%"))
        t.setSortingEnabled(True)

    # ---- Errors table ------------------------------------------------------------
    def _render_errors(self, error_qsos):
        self._all_error_qsos = list(error_qsos)

        def refill(combo, values):
            current = combo.currentText()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("All")
            combo.addItems(values)
            idx = combo.findText(current)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            combo.blockSignals(False)

        refill(self.cmb_qso_operator, sorted({e.operator for e in error_qsos}))
        refill(self.cmb_qso_type, [t for t in TYPE_ORDER
                                   if any(e.error_type == t for e in error_qsos)])
        refill(self.cmb_qso_band, sorted({e.band for e in error_qsos}, key=band_key))
        self._apply_error_filter()

    def _filtered_errors(self):
        op = self.cmb_qso_operator.currentText()
        typ = self.cmb_qso_type.currentText()
        band = self.cmb_qso_band.currentText()
        text = self.txt_qso_search.text().strip().upper()
        return [e for e in self._all_error_qsos
                if (op in ("", "All") or e.operator == op)
                and (typ in ("", "All") or e.error_type == typ)
                and (band in ("", "All") or e.band == band)
                and (not text or text in e.call.upper() or text in (e.correct or "").upper())]

    def _apply_error_filter(self, *_):
        rows = self._filtered_errors()
        t = self.table_qsos
        t.setSortingEnabled(False)
        t.setRowCount(0)
        icons = {k: _dot_icon(v) for k, v in self.tokens.chart.type_colors.items()}
        for i, e in enumerate(rows):
            t.insertRow(i)
            t.setItem(i, 0, _item(f"{e.date} {e.time}"))
            t.setItem(i, 1, _item(e.operator))
            t.setItem(i, 2, _item(e.band))
            t.setItem(i, 3, _item(e.mode))
            typ = _item(e.error_type)
            if e.error_type in icons:
                typ.setIcon(icons[e.error_type])
            t.setItem(i, 4, typ)
            t.setItem(i, 5, _item(e.call))
            t.setItem(i, 6, _item(e.exchange))
            t.setItem(i, 7, _item(e.correct or "–"))
            t.setItem(i, 8, _item(e.station or "–"))
        t.setSortingEnabled(True)
        self.lbl_qso_count.setText(f"{len(rows)} of {len(self._all_error_qsos)} errors")

    def _export_error_qsos(self):
        rows = self._filtered_errors()
        if not rows:
            QMessageBox.information(self.main_window, "Export", "No errors to export.")
            return
        path, _ = QFileDialog.getSaveFileName(self.main_window, "Export errors", "errors.csv",
                                              "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Date", "Time", "Operator", "Band", "Mode", "Type", "Logged call",
                        "Exchange", "Correct", "Station"])
            for e in rows:
                w.writerow([e.date, e.time, e.operator, e.band, e.mode, e.error_type, e.call,
                            e.exchange, e.correct, e.station])
        self.status_bar.showMessage(f"Exported {len(rows)} errors to {path}", 6000)

    # ---- Lost multipliers ----------------------------------------------------------
    def _render_lost_mults(self, lost):
        self._all_lost_mults = list(lost)
        combo = self.cmb_lost_mults_operator
        current = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("All")
        combo.addItems(sorted({lm.operator for lm in lost if lm.operator}))
        idx = combo.findText(current)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        combo.blockSignals(False)
        self._apply_lost_mults_filter()
        self.chart_lost.draw(charts.draw_lost_mults, lost, self.tokens.chart)

    def _filtered_lost(self):
        op = self.cmb_lost_mults_operator.currentText()
        return [lm for lm in self._all_lost_mults if op in ("", "All") or lm.operator == op]

    def _apply_lost_mults_filter(self, *_):
        rows = self._filtered_lost()
        t = self.table_lost_mults
        t.setSortingEnabled(False)
        t.setRowCount(0)
        for i, lm in enumerate(sorted(rows, key=lambda m: (m.date, m.time))):
            t.insertRow(i)
            for c, v in enumerate([f"{lm.date} {lm.time}", lm.operator or "–", lm.band,
                                   lm.mode, lm.logged_call, lm.correct_call or "–", lm.reason]):
                t.setItem(i, c, _item(v))
        t.setSortingEnabled(True)
        self.lbl_lost_mults_summary.setText(
            f"{len(rows)} of {len(self._all_lost_mults)} lost multipliers")

    def _export_lost_mults(self):
        rows = self._filtered_lost()
        if not rows:
            QMessageBox.information(self.main_window, "Export", "No lost multipliers to export.")
            return
        path, _ = QFileDialog.getSaveFileName(self.main_window, "Export lost multipliers",
                                              "lost-multipliers.csv", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Date", "Time", "Operator", "Band", "Mode", "Logged call", "Correct",
                        "Reason"])
            for lm in rows:
                w.writerow([lm.date, lm.time, lm.operator, lm.band, lm.mode, lm.logged_call,
                            lm.correct_call, lm.reason])
        self.status_bar.showMessage(f"Exported {len(rows)} lost multipliers to {path}", 6000)

    # ---- Run vs Inband -------------------------------------------------------------
    def _render_station(self, station_stats):
        has_data = bool(station_stats)
        self.tab_widget.setTabVisible(self.station_tab_index, has_data)
        t = self.table_station
        t.setSortingEnabled(False)
        t.setRowCount(0)
        for i, op in enumerate(sorted(station_stats)):
            run = station_stats[op].get("Run", 0)
            inband = station_stats[op].get("Inband", 0)
            total = run + inband
            t.insertRow(i)
            t.setItem(i, 0, _item(op))
            t.setItem(i, 1, _NumericItem(run, f"{run:,}"))
            t.setItem(i, 2, _NumericItem(inband, f"{inband:,}"))
            t.setItem(i, 3, _NumericItem(total, f"{total:,}"))
            rp = run / total * 100 if total else 0
            t.setItem(i, 4, _NumericItem(rp, f"{rp:.1f}%"))
            t.setItem(i, 5, _NumericItem(100 - rp if total else 0,
                                         f"{100 - rp:.1f}%" if total else "–"))
        t.setSortingEnabled(True)
        self.chart_station.draw(charts.draw_station, station_stats, self.tokens.chart)

    # ---- Timeline / Insights -----------------------------------------------------------
    def _render_timeline(self, a):
        self.chart_timeline.draw(charts.draw_timeline, a, self.tokens.chart)

    def _render_insights(self, a):
        self.lbl_insights_findings.setText(self._findings_html(a))
        t = self.table_insights
        t.setRowCount(0)
        muted = QColor(self.tokens.text2)
        for r in a.operators:
            c = a.coaching.get(r.op)
            if not c:
                continue
            i = t.rowCount()
            t.insertRow(i)
            patterns = ", ".join(f"{CALL_PATTERNS[p]} ({n})" for p, n in c.bust_patterns[:2])
            main = (f"{c.main_error} ({c.main_error_share:.0f}%)"
                    if c.main_error != "-" else "–")
            band = (f"{c.weakest_band} ({c.weakest_band_rate:.1f}%)"
                    if c.weakest_band != "-" else "–")
            values = [r.op, f"{r.rate:.2f}%", f"{r.vs_team:+.2f}" if r.ranked else "–",
                      main, band, patterns or "–", "\n".join(c.suggestions) or "–"]
            for col, v in enumerate(values):
                it = _item(v)
                if col in (1, 2):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if not r.ranked:
                    it.setForeground(muted)
                t.setItem(i, col, it)

    # ======================================================================
    # Progress
    # ======================================================================
    def show_progress(self, message="Loading…", value=None):
        self.loading_label.setText(message)
        self.progress_bar.setVisible(True)
        if value is None:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(value)

    def hide_progress(self):
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100)
        self.loading_label.setText("")
