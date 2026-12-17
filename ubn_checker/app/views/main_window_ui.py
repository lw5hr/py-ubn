#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main Window UI

This module defines the MainWindowUI class, which creates and manages the UI elements
for the main window of the UBN Checker application.

Author: LW5HR
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QTabWidget, QListWidget, QListWidgetItem, QMenuBar, QMenu,
    QStatusBar, QFileDialog, QMessageBox, QGroupBox, QProgressBar,
    QComboBox
)
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QAction, QIcon, QMovie

# Import matplotlib for charts
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class _NumericItem(QTableWidgetItem):
    """Table item that shows formatted text but sorts by its numeric value."""

    def __init__(self, value, text=None):
        super().__init__(str(value) if text is None else text)
        self._value = value

    def __lt__(self, other):
        if isinstance(other, _NumericItem):
            return self._value < other._value
        return super().__lt__(other)


class MainWindowUI:
    """
    Creates and manages the UI elements for the main window of the UBN Checker application.
    """
    
    def setup_ui(self, main_window):
        """
        Set up the UI elements for the main window.
        
        Args:
            main_window: The main window instance
        """
        # Set window properties
        main_window.setWindowTitle("UBN Checker")
        main_window.resize(1000, 700)
        
        # Create central widget
        self.central_widget = QWidget(main_window)
        main_window.setCentralWidget(self.central_widget)
        
        # Create main layout
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # Create menu bar
        self.create_menu_bar(main_window)
        
        # Create status bar
        self.status_bar = QStatusBar(main_window)
        main_window.setStatusBar(self.status_bar)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_summary_tab()
        self.create_operator_stats_tab()
        self.create_band_report_tab()
        self.create_qso_tab()
        self.create_lost_mults_tab()
        self.create_station_tab()
        self.create_visualization_tab()
        self.create_ai_error_analysis_tab()

        # Add tabs to tab widget
        self.tab_widget.addTab(self.summary_tab, "Summary")
        self.tab_widget.addTab(self.operator_stats_tab, "Operator Stats")
        self.tab_widget.addTab(self.band_report_tab, "By Band")
        self.tab_widget.addTab(self.qso_tab, "QSOs")
        self.tab_widget.addTab(self.lost_mults_tab, "Lost Mults")
        self.tab_widget.addTab(self.station_tab, "Run vs Inband")
        self.tab_widget.addTab(self.visualization_tab, "Visualization")
        self.tab_widget.addTab(self.ai_error_analysis_tab, "AI Error Analysis")

        # Create loading indicator
        self.create_loading_indicator()
        
    def create_menu_bar(self, main_window):
        """
        Create the menu bar for the main window.
        
        Args:
            main_window: The main window instance
        """
        # Create menu bar
        self.menu_bar = QMenuBar(main_window)
        main_window.setMenuBar(self.menu_bar)
        
        # Create File menu
        self.menu_file = QMenu("&File", self.menu_bar)
        self.menu_bar.addMenu(self.menu_file)
        
        # Create Help menu
        self.menu_help = QMenu("&Help", self.menu_bar)
        self.menu_bar.addMenu(self.menu_help)
        
        # Create File menu actions
        self.action_open_ubn = QAction("&Open UBN File...", main_window)
        self.action_open_adif = QAction("Open &ADIF File...", main_window)
        
        # Create Export submenu
        self.menu_export = QMenu("&Export", self.menu_file)
        self.action_export_csv = QAction("Export to &CSV...", main_window)
        self.action_export_excel = QAction("Export to &Excel...", main_window)
        self.action_export_pdf = QAction("Export to &PDF...", main_window)
        self.menu_export.addAction(self.action_export_csv)
        self.menu_export.addAction(self.action_export_excel)
        self.menu_export.addAction(self.action_export_pdf)
        
        # Create Share submenu
        self.menu_share = QMenu("&Share", self.menu_file)
        self.action_share_email = QAction("Share via &Email...", main_window)
        self.action_copy_to_clipboard = QAction("&Copy Path to Clipboard", main_window)
        self.action_open_folder = QAction("Open Containing &Folder", main_window)
        self.menu_share.addAction(self.action_share_email)
        self.menu_share.addAction(self.action_copy_to_clipboard)
        self.menu_share.addAction(self.action_open_folder)
        
        self.action_exit = QAction("E&xit", main_window)
        
        # Create Help menu actions
        self.action_about = QAction("&About", main_window)
        
        # Add actions to File menu
        self.menu_file.addAction(self.action_open_adif)
        self.menu_file.addAction(self.action_open_ubn)
        self.menu_file.addSeparator()
        self.menu_file.addMenu(self.menu_export)
        self.menu_file.addMenu(self.menu_share)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.action_exit)
        
        # Add actions to Help menu
        self.menu_help.addAction(self.action_about)
        
    def create_summary_tab(self):
        """Create the summary tab."""
        self.summary_tab = QWidget()
        layout = QVBoxLayout(self.summary_tab)
        
        # Create file section
        file_group = QGroupBox("File")
        file_layout = QHBoxLayout(file_group)
        
        self.lbl_current_file = QLabel("No file loaded")
        
        file_layout.addWidget(self.lbl_current_file)
        
        layout.addWidget(file_group)
        
        # Create UBN file summary section
        ubn_summary_group = QGroupBox("UBN File Summary")
        ubn_summary_layout = QVBoxLayout(ubn_summary_group)
        
        # Create two columns for better organization
        summary_columns = QHBoxLayout()
        
        # Left column - QSO counts and scores
        left_column = QVBoxLayout()
        self.lbl_raw_qso = QLabel("Raw QSOs: 0")
        self.lbl_final_qso = QLabel("Final QSOs: 0")
        self.lbl_raw_score = QLabel("Raw Score: 0")
        self.lbl_final_score = QLabel("Final Score: 0")
        self.lbl_error_rate = QLabel("Error Rate: 0.0%")
        self.lbl_score_reduction = QLabel("Score Reduction: 0.0%")
        
        left_column.addWidget(self.lbl_raw_qso)
        left_column.addWidget(self.lbl_final_qso)
        left_column.addWidget(self.lbl_raw_score)
        left_column.addWidget(self.lbl_final_score)
        left_column.addWidget(self.lbl_error_rate)
        left_column.addWidget(self.lbl_score_reduction)
        
        # Right column - Error breakdown
        right_column = QVBoxLayout()
        self.lbl_not_in_log = QLabel("Not in Log: 0")
        self.lbl_incorrect_calls = QLabel("Incorrect Calls: 0")
        self.lbl_incorrect_exchanges = QLabel("Incorrect Exchanges: 0")
        self.lbl_missing_exchanges = QLabel("Missing Exchanges: 0")
        self.lbl_duplicates_removed = QLabel("Duplicates Removed: 0")
        self.lbl_calls_unique = QLabel("Calls Unique: 0")
        
        right_column.addWidget(self.lbl_not_in_log)
        right_column.addWidget(self.lbl_incorrect_calls)
        right_column.addWidget(self.lbl_incorrect_exchanges)
        right_column.addWidget(self.lbl_missing_exchanges)
        right_column.addWidget(self.lbl_duplicates_removed)
        right_column.addWidget(self.lbl_calls_unique)
        
        summary_columns.addLayout(left_column)
        summary_columns.addLayout(right_column)
        ubn_summary_layout.addLayout(summary_columns)
        
        layout.addWidget(ubn_summary_group)
        
        # Create calculated summary section
        calc_summary_group = QGroupBox("Calculated Summary")
        calc_summary_layout = QVBoxLayout(calc_summary_group)
        
        self.lbl_total_qsos = QLabel("Total QSOs: 0")
        self.lbl_total_errors = QLabel("Total Errors: 0")
        self.lbl_error_percentage = QLabel("Error Percentage: 0.00%")
        
        calc_summary_layout.addWidget(self.lbl_total_qsos)
        calc_summary_layout.addWidget(self.lbl_total_errors)
        calc_summary_layout.addWidget(self.lbl_error_percentage)
        
        layout.addWidget(calc_summary_group)
        
        # Create QSOs by operator chart section (moved from visualization tab)
        qsos_chart_group = QGroupBox("QSOs by Operator")
        qsos_chart_layout = QVBoxLayout(qsos_chart_group)

        # Create figure and canvas for pie chart
        self.summary_pie_figure = Figure(figsize=(8, 4), dpi=100)
        self.summary_pie_canvas = FigureCanvas(self.summary_pie_figure)
        qsos_chart_layout.addWidget(self.summary_pie_canvas)

        layout.addWidget(qsos_chart_group)

        # Add stretch to push everything to the top
        layout.addStretch()
        
    def create_operator_stats_tab(self):
        """Create the operator stats tab."""
        self.operator_stats_tab = QWidget()
        layout = QVBoxLayout(self.operator_stats_tab)
        
        # Create operator stats table
        self.table_operator_stats = QTableWidget()
        self.table_operator_stats.setColumnCount(8)
        self.table_operator_stats.setHorizontalHeaderLabels([
            "Operator", "NIL", "Bad Call", "Bad Exchange", "Unique", "Total Errors", "Total QSOs", "Error %"
        ])
        
        # Set table properties
        self.table_operator_stats.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_operator_stats.verticalHeader().setVisible(False)
        self.table_operator_stats.setAlternatingRowColors(True)
        self.table_operator_stats.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.table_operator_stats)

    def create_band_report_tab(self):
        """Create the By Band report tab."""
        self.band_report_tab = QWidget()
        layout = QVBoxLayout(self.band_report_tab)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # --- Table ---
        table_container = QWidget()
        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)

        self.table_band_report = QTableWidget()
        self.table_band_report.setColumnCount(9)
        self.table_band_report.setHorizontalHeaderLabels([
            "Operator", "Band", "QSOs", "NIL", "Bad Call", "Bad Exchange", "Total Errors",
            "Band Error %", "% of Op. Total"
        ])
        header = self.table_band_report.horizontalHeaderItem
        header(7).setToolTip("Errors on this band / the operator's QSOs on this band")
        header(8).setToolTip("Errors on this band / all of the operator's QSOs "
                             "(the band's share of the operator's error %)")
        self.table_band_report.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_band_report.verticalHeader().setVisible(False)
        self.table_band_report.setAlternatingRowColors(True)
        self.table_band_report.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_band_report.setSortingEnabled(True)
        table_layout.addWidget(self.table_band_report)

        splitter.addWidget(table_container)

        # --- Chart ---
        chart_group = QGroupBox("Errors by Operator and Band")
        chart_layout = QVBoxLayout(chart_group)
        self.band_chart_figure = Figure(figsize=(8, 4), dpi=100)
        self.band_chart_canvas = FigureCanvas(self.band_chart_figure)
        chart_layout.addWidget(self.band_chart_canvas)
        splitter.addWidget(chart_group)

        splitter.setSizes([300, 300])
        layout.addWidget(splitter)

    def update_band_report_table(self, operator_stats):
        """Populate the By Band table from operator_stats.band_stats."""
        from ..models.band_error_stats import BAND_ORDER

        self.table_band_report.setSortingEnabled(False)
        self.table_band_report.setRowCount(0)

        rows = []
        for op, stats in operator_stats.items():
            for band, bs in stats.band_stats.items():
                rows.append((op, band, bs))

        # Sort by operator then by standard band order (low → high)
        def sort_key(r):
            op, band, _ = r
            idx = BAND_ORDER.index(band) if band in BAND_ORDER else 99
            return (op, idx)

        rows.sort(key=sort_key)

        for i, (op, band, bs) in enumerate(rows):
            self.table_band_report.insertRow(i)
            self.table_band_report.setItem(i, 0, QTableWidgetItem(op))
            self.table_band_report.setItem(i, 1, QTableWidgetItem(band))
            self.table_band_report.setItem(i, 2, _NumericItem(bs.total_qsos))
            self.table_band_report.setItem(i, 3, _NumericItem(bs.nil_errors))
            self.table_band_report.setItem(i, 4, _NumericItem(bs.bad_call_errors))
            self.table_band_report.setItem(i, 5, _NumericItem(bs.bad_exchange_errors))
            self.table_band_report.setItem(i, 6, _NumericItem(bs.total_errors))
            self.table_band_report.setItem(i, 7, _NumericItem(bs.band_error_percentage,
                                                              f"{bs.band_error_percentage:.2f}%"))
            self.table_band_report.setItem(i, 8, _NumericItem(bs.error_percentage,
                                                              f"{bs.error_percentage:.2f}%"))

        self.table_band_report.setSortingEnabled(True)

    def update_band_report_chart(self, operator_stats):
        """Draw a grouped bar chart: one bar-group per operator, one bar per band."""
        import numpy as np
        from ..models.band_error_stats import BAND_ORDER

        self.band_chart_figure.clear()

        # Collect all bands that have any errors across all operators
        active_bands = set()
        for stats in operator_stats.values():
            for band, bs in stats.band_stats.items():
                if bs.total_errors > 0:
                    active_bands.add(band)

        if not active_bands:
            self.band_chart_canvas.draw()
            return

        bands = sorted(active_bands, key=lambda b: BAND_ORDER.index(b) if b in BAND_ORDER else 99)
        operators = sorted(operator_stats.keys())

        n_ops = len(operators)
        n_bands = len(bands)
        x = np.arange(n_ops)
        width = 0.8 / n_bands  # bars share the operator slot

        # Color palette — one colour per band
        cmap = plt.get_cmap("tab10")
        colors = [cmap(i % 10) for i in range(n_bands)]

        ax = self.band_chart_figure.add_subplot(111)

        for bi, (band, color) in enumerate(zip(bands, colors)):
            values = []
            for op in operators:
                bs = operator_stats[op].band_stats.get(band)
                values.append(bs.total_errors if bs else 0)
            offset = (bi - n_bands / 2 + 0.5) * width
            bars = ax.bar(x + offset, values, width, label=band, color=color, edgecolor="white", linewidth=0.5)
            for bar, val in zip(bars, values):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                            str(val), ha="center", va="bottom", fontsize=6)

        display_ops = [op[:8] for op in operators]
        ax.set_xticks(x)
        ax.set_xticklabels(display_ops, fontsize=8)
        ax.set_ylabel("Errors", fontsize=8)
        ax.set_title("Errors by Operator and Band", fontsize=9, fontweight="bold")
        ax.tick_params(axis="y", labelsize=7)
        ax.legend(title="Band", fontsize=7, title_fontsize=7, loc="upper right")
        ax.yaxis.get_major_locator().set_params(integer=True)

        self.band_chart_figure.tight_layout()
        self.band_chart_canvas.draw()

    def create_qso_tab(self):
        """Create the Error QSOs tab."""
        self.qso_tab = QWidget()
        layout = QVBoxLayout(self.qso_tab)

        # --- Filter + Export bar ---
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Filter by operator:"))
        self.cmb_qso_operator = QComboBox()
        self.cmb_qso_operator.addItem("All")
        self.cmb_qso_operator.currentIndexChanged.connect(self._apply_error_qso_filter)
        bar.addWidget(self.cmb_qso_operator)
        bar.addStretch()
        self.btn_export_error_qsos = QPushButton("Export CSV")
        self.btn_export_error_qsos.clicked.connect(self._export_error_qsos)
        bar.addWidget(self.btn_export_error_qsos)
        layout.addLayout(bar)

        # --- Table ---
        self.table_qsos = QTableWidget()
        self.table_qsos.setColumnCount(10)
        self.table_qsos.setHorizontalHeaderLabels([
            "Operator", "Call", "Exchange", "Correct", "Band", "Mode", "Date", "Time", "Error Type", "Station"
        ])
        self.table_qsos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_qsos.verticalHeader().setVisible(False)
        self.table_qsos.setAlternatingRowColors(True)
        self.table_qsos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_qsos.setSortingEnabled(True)
        layout.addWidget(self.table_qsos)

        # Internal store for filtering
        self._all_error_qsos = []
        
    def update_operator_stats_table(self, operator_stats):
        """
        Update the operator stats table with the given operator stats.
        
        Args:
            operator_stats: Dictionary mapping operators to their error statistics
        """
        self.table_operator_stats.setRowCount(0)
        
        for i, (operator, stats) in enumerate(sorted(operator_stats.items())):
            self.table_operator_stats.insertRow(i)
            
            self.table_operator_stats.setItem(i, 0, QTableWidgetItem(stats.operator))
            self.table_operator_stats.setItem(i, 1, QTableWidgetItem(str(stats.nil_errors)))
            self.table_operator_stats.setItem(i, 2, QTableWidgetItem(str(stats.bad_call_errors)))
            self.table_operator_stats.setItem(i, 3, QTableWidgetItem(str(stats.bad_exchange_errors)))
            self.table_operator_stats.setItem(i, 4, QTableWidgetItem(str(stats.unique_errors)))
            self.table_operator_stats.setItem(i, 5, QTableWidgetItem(str(stats.total_errors)))
            self.table_operator_stats.setItem(i, 6, QTableWidgetItem(str(stats.total_qsos)))
            self.table_operator_stats.setItem(i, 7, QTableWidgetItem(f"{stats.error_percentage:.2f}%"))
            
    def update_qso_table(self, error_qsos):
        """Populate the error QSO table and reset the operator filter."""
        self._all_error_qsos = error_qsos

        # Rebuild operator combo
        self.cmb_qso_operator.blockSignals(True)
        self.cmb_qso_operator.clear()
        self.cmb_qso_operator.addItem("All")
        for op in sorted({eq.operator for eq in error_qsos}):
            self.cmb_qso_operator.addItem(op)
        self.cmb_qso_operator.blockSignals(False)

        self._fill_error_qso_table(error_qsos)

    def _apply_error_qso_filter(self):
        op = self.cmb_qso_operator.currentText()
        filtered = self._all_error_qsos if op == "All" else [
            eq for eq in self._all_error_qsos if eq.operator == op
        ]
        self._fill_error_qso_table(filtered)

    def _fill_error_qso_table(self, error_qsos):
        self.table_qsos.setSortingEnabled(False)
        self.table_qsos.setRowCount(0)
        for i, eq in enumerate(error_qsos):
            self.table_qsos.insertRow(i)
            self.table_qsos.setItem(i, 0, QTableWidgetItem(eq.operator))
            self.table_qsos.setItem(i, 1, QTableWidgetItem(eq.call))
            self.table_qsos.setItem(i, 2, QTableWidgetItem(eq.exchange))
            self.table_qsos.setItem(i, 3, QTableWidgetItem(eq.correct))
            self.table_qsos.setItem(i, 4, QTableWidgetItem(eq.band))
            self.table_qsos.setItem(i, 5, QTableWidgetItem(eq.mode))
            self.table_qsos.setItem(i, 6, QTableWidgetItem(eq.date))
            self.table_qsos.setItem(i, 7, QTableWidgetItem(eq.time))
            self.table_qsos.setItem(i, 8, QTableWidgetItem(eq.error_type))
            self.table_qsos.setItem(i, 9, QTableWidgetItem(eq.station))
        self.table_qsos.setSortingEnabled(True)

    def _export_error_qsos(self):
        import csv
        op = self.cmb_qso_operator.currentText()
        rows = self._all_error_qsos if op == "All" else [
            eq for eq in self._all_error_qsos if eq.operator == op
        ]
        if not rows:
            QMessageBox.information(None, "Export", "No error QSOs to export.")
            return
        path, _ = QFileDialog.getSaveFileName(None, "Export Error QSOs", "", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Operator", "Call", "Exchange", "Correct", "Band", "Mode", "Date", "Time", "Error Type", "Station"])
            for eq in rows:
                writer.writerow([eq.operator, eq.call, eq.exchange, eq.correct, eq.band,
                                  eq.mode, eq.date, eq.time, eq.error_type, eq.station])
        QMessageBox.information(None, "Export", f"Exported {len(rows)} error QSOs to:\n{path}")
            
    def create_lost_mults_tab(self):
        """Create the Lost Multipliers tab."""
        self.lost_mults_tab = QWidget()
        layout = QVBoxLayout(self.lost_mults_tab)

        # Filter bar
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Filter by operator:"))
        self.cmb_lost_mults_operator = QComboBox()
        self.cmb_lost_mults_operator.addItem("All")
        self.cmb_lost_mults_operator.currentIndexChanged.connect(self._apply_lost_mults_filter)
        bar.addWidget(self.cmb_lost_mults_operator)
        bar.addStretch()
        self.lbl_lost_mults_summary = QLabel("Lost multipliers: 0")
        bar.addWidget(self.lbl_lost_mults_summary)
        bar.addStretch()
        self.btn_export_lost_mults = QPushButton("Export CSV")
        self.btn_export_lost_mults.clicked.connect(self._export_lost_mults)
        bar.addWidget(self.btn_export_lost_mults)
        layout.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # Table
        table_container = QWidget()
        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)
        self.table_lost_mults = QTableWidget()
        self.table_lost_mults.setColumnCount(8)
        self.table_lost_mults.setHorizontalHeaderLabels([
            "Operator", "Band", "Mode", "Date", "Time", "Logged Call", "Correct Call", "Reason"
        ])
        self.table_lost_mults.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_lost_mults.verticalHeader().setVisible(False)
        self.table_lost_mults.setAlternatingRowColors(True)
        self.table_lost_mults.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_lost_mults.setSortingEnabled(True)
        table_layout.addWidget(self.table_lost_mults)
        splitter.addWidget(table_container)

        # Chart
        chart_group = QGroupBox("Lost Multipliers by Operator")
        chart_layout = QVBoxLayout(chart_group)
        self.lost_mults_figure = Figure(figsize=(8, 3), dpi=100)
        self.lost_mults_canvas = FigureCanvas(self.lost_mults_figure)
        chart_layout.addWidget(self.lost_mults_canvas)
        splitter.addWidget(chart_group)

        splitter.setSizes([300, 250])
        layout.addWidget(splitter)

        self._all_lost_mults = []

    def update_lost_mults_tab(self, lost_multipliers):
        """Populate the Lost Multipliers tab."""
        self._all_lost_mults = lost_multipliers

        # Rebuild operator combo
        self.cmb_lost_mults_operator.blockSignals(True)
        self.cmb_lost_mults_operator.clear()
        self.cmb_lost_mults_operator.addItem("All")
        for op in sorted({lm.operator for lm in lost_multipliers if lm.operator}):
            self.cmb_lost_mults_operator.addItem(op)
        self.cmb_lost_mults_operator.blockSignals(False)

        self.lbl_lost_mults_summary.setText(f"Lost multipliers: {len(lost_multipliers)}")
        self._fill_lost_mults_table(lost_multipliers)
        self._update_lost_mults_chart(lost_multipliers)

    def _update_lost_mults_chart(self, lost_multipliers):
        """Draw a grouped bar chart: operators on X, bars per reason type."""
        import numpy as np

        self.lost_mults_figure.clear()

        if not lost_multipliers:
            ax = self.lost_mults_figure.add_subplot(111)
            ax.text(0.5, 0.5, "No lost multipliers", ha="center", va="center",
                    transform=ax.transAxes, fontsize=10)
            ax.axis("off")
            self.lost_mults_canvas.draw()
            return

        REASONS = ["Busted Call", "Incorrect Exchange", "Not in Log"]
        COLORS  = ["#e74c3c", "#f39c12", "#3498db"]

        operators = sorted({lm.operator for lm in lost_multipliers if lm.operator})
        if not operators:
            operators = ["Unknown"]

        # Count per operator per reason
        counts = {op: {r: 0 for r in REASONS} for op in operators}
        for lm in lost_multipliers:
            op = lm.operator or "Unknown"
            reason = lm.reason if lm.reason in REASONS else "Not in Log"
            if op in counts:
                counts[op][reason] += 1

        x = np.arange(len(operators))
        n = len(REASONS)
        width = 0.7 / n

        ax = self.lost_mults_figure.add_subplot(111)

        for i, (reason, color) in enumerate(zip(REASONS, COLORS)):
            values = [counts[op][reason] for op in operators]
            offset = (i - n / 2 + 0.5) * width
            bars = ax.bar(x + offset, values, width, label=reason, color=color,
                          edgecolor="white", linewidth=0.5)
            for bar, val in zip(bars, values):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05,
                            str(val), ha="center", va="bottom", fontsize=7, fontweight="bold")

        ax.set_xticks(x)
        ax.set_xticklabels([op[:10] for op in operators], fontsize=8)
        ax.set_ylabel("Lost Multipliers", fontsize=8)
        ax.set_title("Lost Multipliers by Operator", fontsize=9, fontweight="bold")
        ax.tick_params(axis="y", labelsize=7)
        ax.legend(fontsize=7, loc="upper right")
        ax.yaxis.get_major_locator().set_params(integer=True)

        self.lost_mults_figure.tight_layout()
        self.lost_mults_canvas.draw()

    def _apply_lost_mults_filter(self):
        op = self.cmb_lost_mults_operator.currentText()
        filtered = self._all_lost_mults if op == "All" else [
            lm for lm in self._all_lost_mults if lm.operator == op
        ]
        self._fill_lost_mults_table(filtered)

    def _fill_lost_mults_table(self, lost_mults):
        self.table_lost_mults.setSortingEnabled(False)
        self.table_lost_mults.setRowCount(0)
        for i, lm in enumerate(lost_mults):
            self.table_lost_mults.insertRow(i)
            self.table_lost_mults.setItem(i, 0, QTableWidgetItem(lm.operator))
            self.table_lost_mults.setItem(i, 1, QTableWidgetItem(lm.band))
            self.table_lost_mults.setItem(i, 2, QTableWidgetItem(lm.mode))
            self.table_lost_mults.setItem(i, 3, QTableWidgetItem(lm.date))
            self.table_lost_mults.setItem(i, 4, QTableWidgetItem(lm.time))
            self.table_lost_mults.setItem(i, 5, QTableWidgetItem(lm.logged_call))
            self.table_lost_mults.setItem(i, 6, QTableWidgetItem(lm.correct_call))
            self.table_lost_mults.setItem(i, 7, QTableWidgetItem(lm.reason))
        self.table_lost_mults.setSortingEnabled(True)

    def _export_lost_mults(self):
        import csv
        op = self.cmb_lost_mults_operator.currentText()
        rows = self._all_lost_mults if op == "All" else [
            lm for lm in self._all_lost_mults if lm.operator == op
        ]
        if not rows:
            QMessageBox.information(None, "Export", "No lost multipliers to export.")
            return
        path, _ = QFileDialog.getSaveFileName(None, "Export Lost Multipliers", "", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Operator", "Band", "Mode", "Date", "Time", "Logged Call", "Correct Call", "Reason"])
            for lm in rows:
                writer.writerow([lm.operator, lm.band, lm.mode, lm.date, lm.time,
                                  lm.logged_call, lm.correct_call, lm.reason])
        QMessageBox.information(None, "Export", f"Exported {len(rows)} lost multipliers to:\n{path}")

    def create_station_tab(self):
        """Create the Run vs Inband tab."""
        self.station_tab = QWidget()
        layout = QVBoxLayout(self.station_tab)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # Table
        table_container = QWidget()
        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)
        self.table_station = QTableWidget()
        self.table_station.setColumnCount(6)
        self.table_station.setHorizontalHeaderLabels([
            "Operator", "Run QSOs", "Inband QSOs", "Total QSOs", "Run %", "Inband %"
        ])
        self.table_station.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_station.verticalHeader().setVisible(False)
        self.table_station.setAlternatingRowColors(True)
        self.table_station.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_station.setSortingEnabled(True)
        table_layout.addWidget(self.table_station)
        splitter.addWidget(table_container)

        # Chart
        chart_group = QGroupBox("Run vs Inband QSOs by Operator")
        chart_layout = QVBoxLayout(chart_group)
        self.station_figure = Figure(figsize=(8, 3), dpi=100)
        self.station_canvas = FigureCanvas(self.station_figure)
        chart_layout.addWidget(self.station_canvas)
        splitter.addWidget(chart_group)

        splitter.setSizes([200, 300])
        layout.addWidget(splitter)

    def update_station_tab(self, station_stats):
        """Populate the Run vs Inband tab.

        station_stats: dict {operator: {"Run": int, "Inband": int}}
        """
        self.table_station.setSortingEnabled(False)
        self.table_station.setRowCount(0)

        for i, op in enumerate(sorted(station_stats)):
            run = station_stats[op].get("Run", 0)
            inband = station_stats[op].get("Inband", 0)
            total = run + inband
            run_pct = run / total * 100 if total else 0
            inband_pct = inband / total * 100 if total else 0

            self.table_station.insertRow(i)
            self.table_station.setItem(i, 0, QTableWidgetItem(op))
            self.table_station.setItem(i, 1, QTableWidgetItem(str(run)))
            self.table_station.setItem(i, 2, QTableWidgetItem(str(inband)))
            self.table_station.setItem(i, 3, QTableWidgetItem(str(total)))
            self.table_station.setItem(i, 4, QTableWidgetItem(f"{run_pct:.1f}%"))
            self.table_station.setItem(i, 5, QTableWidgetItem(f"{inband_pct:.1f}%"))

        self.table_station.setSortingEnabled(True)
        self._update_station_chart(station_stats)

    def _update_station_chart(self, station_stats):
        """Grouped bar chart: Run (green) and Inband (orange) bars per operator."""
        import numpy as np

        self.station_figure.clear()

        if not station_stats:
            ax = self.station_figure.add_subplot(111)
            ax.text(0.5, 0.5, "No data", ha="center", va="center",
                    transform=ax.transAxes, fontsize=10)
            ax.axis("off")
            self.station_canvas.draw()
            return

        operators = sorted(station_stats)
        run_vals   = [station_stats[op].get("Run",    0) for op in operators]
        inband_vals = [station_stats[op].get("Inband", 0) for op in operators]

        x = np.arange(len(operators))
        width = 0.35

        ax = self.station_figure.add_subplot(111)
        bars_run   = ax.bar(x - width / 2, run_vals,    width, label="Run",    color="#2ecc71", edgecolor="white")
        bars_inband = ax.bar(x + width / 2, inband_vals, width, label="Inband", color="#e67e22", edgecolor="white")

        for bars, vals in [(bars_run, run_vals), (bars_inband, inband_vals)]:
            for bar, val in zip(bars, vals):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                            str(val), ha="center", va="bottom", fontsize=7, fontweight="bold")

        ax.set_xticks(x)
        ax.set_xticklabels([op[:10] for op in operators], fontsize=8)
        ax.set_ylabel("QSOs", fontsize=8)
        ax.set_title("Run vs Inband QSOs by Operator", fontsize=9, fontweight="bold")
        ax.tick_params(axis="y", labelsize=7)
        ax.legend(fontsize=8, loc="upper right")
        ax.yaxis.get_major_locator().set_params(integer=True)

        self.station_figure.tight_layout()
        self.station_canvas.draw()

    def create_visualization_tab(self):
        """Create the visualization tab with charts."""
        self.visualization_tab = QWidget()
        layout = QVBoxLayout(self.visualization_tab)
        
        # Create charts section
        charts_group = QGroupBox("Charts")
        charts_layout = QVBoxLayout(charts_group)
        


        # Create bar chart for errors by operator
        bar_chart_group = QGroupBox("Error Percentage by Operator")
        bar_chart_layout = QVBoxLayout(bar_chart_group)
        
        # Create figure and canvas for bar chart
        self.bar_figure = Figure(figsize=(5, 4), dpi=100)
        self.bar_canvas = FigureCanvas(self.bar_figure)
        bar_chart_layout.addWidget(self.bar_canvas)
        
        # Create bar chart for invalid calls by operator
        invalid_calls_chart_group = QGroupBox("Invalid Calls by Operator")
        invalid_calls_chart_layout = QVBoxLayout(invalid_calls_chart_group)
        
        # Create figure and canvas for invalid calls chart
        self.invalid_calls_figure = Figure(figsize=(5, 4), dpi=100)
        self.invalid_calls_canvas = FigureCanvas(self.invalid_calls_figure)
        invalid_calls_chart_layout.addWidget(self.invalid_calls_canvas)
        
        # Create bar chart for bad exchanges by operator
        bad_exchanges_chart_group = QGroupBox("Bad Exchanges by Operator")
        bad_exchanges_chart_layout = QVBoxLayout(bad_exchanges_chart_group)
        
        # Create figure and canvas for bad exchanges chart
        self.bad_exchanges_figure = Figure(figsize=(5, 4), dpi=100)
        self.bad_exchanges_canvas = FigureCanvas(self.bad_exchanges_figure)
        bad_exchanges_chart_layout.addWidget(self.bad_exchanges_canvas)
        
        # Add charts to layout
        charts_layout.addWidget(bar_chart_group)
        charts_layout.addWidget(invalid_calls_chart_group)
        charts_layout.addWidget(bad_exchanges_chart_group)
        
        layout.addWidget(charts_group)
        
    def create_ai_error_analysis_tab(self):
        """Create the AI error analysis tab."""
        self.ai_error_analysis_tab = QWidget()
        layout = QVBoxLayout(self.ai_error_analysis_tab)

        # Create summary section
        summary_group = QGroupBox("Overall Analysis Summary")
        summary_layout = QVBoxLayout(summary_group)

        self.lbl_ai_total_operators = QLabel("Total Operators: 0")
        self.lbl_ai_total_errors = QLabel("Total Errors: 0")
        self.lbl_ai_avg_error_rate = QLabel("Average Error Rate: 0.00%")
        self.lbl_ai_most_common_error = QLabel("Most Common Error: None")

        summary_layout.addWidget(self.lbl_ai_total_operators)
        summary_layout.addWidget(self.lbl_ai_total_errors)
        summary_layout.addWidget(self.lbl_ai_avg_error_rate)
        summary_layout.addWidget(self.lbl_ai_most_common_error)

        layout.addWidget(summary_group)

        # Create operator analysis table
        analysis_group = QGroupBox("Detailed Operator Analysis")
        analysis_layout = QVBoxLayout(analysis_group)

        self.table_ai_analysis = QTableWidget()
        self.table_ai_analysis.setColumnCount(6)
        self.table_ai_analysis.setHorizontalHeaderLabels([
            "Operator", "Total Errors", "Error Rate", "Dominant Error", "Severity", "Recommendations"
        ])

        # Set table properties
        self.table_ai_analysis.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_ai_analysis.verticalHeader().setVisible(False)
        self.table_ai_analysis.setAlternatingRowColors(True)
        self.table_ai_analysis.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_ai_analysis.setWordWrap(True)

        analysis_layout.addWidget(self.table_ai_analysis)
        layout.addWidget(analysis_group)

        # Create error distribution chart
        chart_group = QGroupBox("Error Type Distribution")
        chart_layout = QVBoxLayout(chart_group)

        self.ai_chart_figure = Figure(figsize=(8, 4), dpi=100)
        self.ai_chart_canvas = FigureCanvas(self.ai_chart_figure)
        chart_layout.addWidget(self.ai_chart_canvas)

        layout.addWidget(chart_group)

    def create_loading_indicator(self):
        """Create loading indicator with progress bar."""
        # Create progress bar widget
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)

        # Add progress bar to status bar
        self.status_bar.addPermanentWidget(self.progress_bar)

        # Create loading label
        self.loading_label = QLabel("")
        self.status_bar.addWidget(self.loading_label)

    def show_progress(self, message="Loading...", value=None):
        """
        Show progress bar with optional message and value.

        Args:
            message: Message to display
            value: Progress value (0-100), None for indeterminate
        """
        self.loading_label.setText(message)
        self.progress_bar.setVisible(True)

        if value is not None:
            self.progress_bar.setValue(value)
        else:
            # Indeterminate progress
            self.progress_bar.setMaximum(0)
            self.progress_bar.setMinimum(0)

    def hide_progress(self):
        """Hide progress bar and loading message."""
        self.progress_bar.setVisible(False)
        self.loading_label.setText("")
        # Reset progress bar to determinate mode
        self.progress_bar.setMaximum(100)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setValue(0)

    def update_summary_labels(self, summary):
        """
        Update the summary labels with UBN file data.

        Args:
            summary: UbnSummary object with file statistics
        """
        # Update UBN file summary
        self.lbl_raw_qso.setText(f"Raw QSOs: {summary.raw_qso}")
        self.lbl_final_qso.setText(f"Final QSOs: {summary.final_qso}")
        self.lbl_raw_score.setText(f"Raw Score: {summary.raw_score}")
        self.lbl_final_score.setText(f"Final Score: {summary.final_score}")
        self.lbl_error_rate.setText(f"Error Rate: {summary.error_rate:.2f}%")
        self.lbl_score_reduction.setText(f"Score Reduction: {summary.score_reduction:.2f}%")

        # Update error breakdown
        self.lbl_not_in_log.setText(f"Not in Log: {summary.not_in_log}")
        self.lbl_incorrect_calls.setText(f"Incorrect Calls: {summary.incorrect_calls}")
        self.lbl_incorrect_exchanges.setText(f"Incorrect Exchanges: {summary.incorrect_exchanges}")
        self.lbl_missing_exchanges.setText(f"Missing Exchanges: {summary.missing_exchanges}")
        self.lbl_duplicates_removed.setText(f"Duplicates Removed: {summary.duplicates_removed}")
        self.lbl_calls_unique.setText(f"Calls Unique: {summary.calls_unique}")

    def update_calculated_summary(self, total_qsos, total_errors, error_percentage):
        """
        Update the calculated summary section.

        Args:
            total_qsos: Total number of QSOs
            total_errors: Total number of errors
            error_percentage: Error percentage
        """
        self.lbl_total_qsos.setText(f"Total QSOs: {total_qsos}")
        self.lbl_total_errors.setText(f"Total Errors: {total_errors}")
        self.lbl_error_percentage.setText(f"Error Percentage: {error_percentage:.2f}%")

    def update_invalid_calls_list(self, invalid_calls):
        """
        Update the invalid calls list.

        Args:
            invalid_calls: Set of invalid callsigns
        """
        # This method was referenced in the error but doesn't exist in current UI
        # For now, we'll just store the data for potential future use
        self.invalid_calls = invalid_calls

    def update_pie_chart(self, operator_stats):
        """
        Update the pie chart with operator QSO counts.

        Args:
            operator_stats: Dictionary mapping operators to their statistics
        """
        # Clear the previous plot
        self.summary_pie_figure.clear()

        if not operator_stats:
            # No data to display
            ax = self.summary_pie_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=12)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            ax = self.summary_pie_figure.add_subplot(111)

            # Extract operator names and QSO counts
            operators = list(operator_stats.keys())
            qso_counts = [stats.total_qsos for stats in operator_stats.values()]

            # Create the pie chart with smaller font sizes
            wedges, texts, autotexts = ax.pie(qso_counts, labels=operators, autopct='%1.1f%%',
                                            startangle=90, textprops={'fontsize': 8})

            # Make percentage text smaller and bold
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontsize(7)
                autotext.set_weight('bold')

            # Make label text smaller
            for text in texts:
                text.set_fontsize(8)

            ax.set_title('QSOs by Operator', fontsize=10, fontweight='bold')

        # Refresh the canvas
        self.summary_pie_figure.tight_layout()
        self.summary_pie_canvas.draw()

    def update_bar_chart(self, operator_stats):
        """
        Update the bar chart with operator error percentages.

        Args:
            operator_stats: Dictionary mapping operators to their statistics
        """
        # Clear the previous plot
        self.bar_figure.clear()

        if not operator_stats:
            # No data to display
            ax = self.bar_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=8)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            # Create bar chart
            ax = self.bar_figure.add_subplot(111)

            # Extract operator names and error percentages
            operators = list(operator_stats.keys())
            error_percentages = [stats.error_percentage for stats in operator_stats.values()]

            # Truncate long operator names for better display
            display_operators = [op[:6] + '..' if len(op) > 8 else op for op in operators]

            # Create the bar chart
            bars = ax.bar(display_operators, error_percentages, color='skyblue', edgecolor='navy')

            # Add value labels on bars
            for bar, percentage in zip(bars, error_percentages):
                height = bar.get_height()
                if height > 0:  # Only show label if there are errors
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.05,
                           f'{percentage:.1f}%', ha='center', va='bottom', fontsize=6)

            ax.set_xlabel('Operator', fontsize=7)
            ax.set_ylabel('Error %', fontsize=7)
            ax.set_title('Error Percentage by Operator', fontsize=8, fontweight='bold', pad=10)
            ax.tick_params(axis='x', labelsize=6, rotation=45)
            ax.tick_params(axis='y', labelsize=6)
            ax.grid(True, alpha=0.3)

        # Adjust layout and refresh
        self.bar_figure.tight_layout(pad=1.5)
        self.bar_canvas.draw()

    def update_invalid_calls_chart(self, operator_stats):
        """
        Update the invalid calls chart.

        Args:
            operator_stats: Dictionary mapping operators to their statistics
        """
        # Clear the previous plot
        self.invalid_calls_figure.clear()

        if not operator_stats:
            # No data to display
            ax = self.invalid_calls_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=8)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            # Create bar chart for NIL errors (invalid calls)
            ax = self.invalid_calls_figure.add_subplot(111)

            # Extract operator names and NIL error counts
            operators = list(operator_stats.keys())
            nil_errors = [stats.nil_errors for stats in operator_stats.values()]

            # Truncate long operator names for better display
            display_operators = [op[:6] + '..' if len(op) > 8 else op for op in operators]

            # Create the bar chart
            bars = ax.bar(display_operators, nil_errors, color='lightcoral', edgecolor='darkred')

            # Add value labels on bars
            for bar, count in zip(bars, nil_errors):
                height = bar.get_height()
                if height > 0:  # Only show label if there are errors
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                           f'{count}', ha='center', va='bottom', fontsize=6)

            ax.set_xlabel('Operator', fontsize=7)
            ax.set_ylabel('Invalid Calls', fontsize=7)
            ax.set_title('Invalid Calls by Operator', fontsize=8, fontweight='bold', pad=10)
            ax.tick_params(axis='x', labelsize=6, rotation=45)
            ax.tick_params(axis='y', labelsize=6)
            ax.grid(True, alpha=0.3)

        # Adjust layout and refresh
        self.invalid_calls_figure.tight_layout(pad=1.5)
        self.invalid_calls_canvas.draw()

    def update_bad_exchanges_chart(self, operator_stats):
        """
        Update the bad exchanges chart.

        Args:
            operator_stats: Dictionary mapping operators to their statistics
        """
        # Clear the previous plot
        self.bad_exchanges_figure.clear()

        if not operator_stats:
            # No data to display
            ax = self.bad_exchanges_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=8)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            # Create bar chart for bad exchange errors
            ax = self.bad_exchanges_figure.add_subplot(111)

            # Extract operator names and bad exchange error counts
            operators = list(operator_stats.keys())
            bad_exchange_errors = [stats.bad_exchange_errors for stats in operator_stats.values()]

            # Truncate long operator names for better display
            display_operators = [op[:6] + '..' if len(op) > 8 else op for op in operators]

            # Create the bar chart
            bars = ax.bar(display_operators, bad_exchange_errors, color='lightgreen', edgecolor='darkgreen')

            # Add value labels on bars
            for bar, count in zip(bars, bad_exchange_errors):
                height = bar.get_height()
                if height > 0:  # Only show label if there are errors
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                           f'{count}', ha='center', va='bottom', fontsize=6)

            ax.set_xlabel('Operator', fontsize=7)
            ax.set_ylabel('Bad Exchanges', fontsize=7)
            ax.set_title('Bad Exchanges by Operator', fontsize=8, fontweight='bold', pad=10)
            ax.tick_params(axis='x', labelsize=6, rotation=45)
            ax.tick_params(axis='y', labelsize=6)
            ax.grid(True, alpha=0.3)

        # Adjust layout and refresh
        self.bad_exchanges_figure.tight_layout(pad=1.5)
        self.bad_exchanges_canvas.draw()

    def update_file_label(self, file_path):
        """
        Update the current file label.

        Args:
            file_path: Path to the currently loaded file
        """
        if file_path:
            import os
            filename = os.path.basename(file_path)
            self.lbl_current_file.setText(f"Current file: {filename}")
        else:
            self.lbl_current_file.setText("No file loaded")

    def update_pie_chart_with_totals(self, operator_qsos):
        """
        Update the pie chart with total QSO counts by operator.

        Args:
            operator_qsos: Dictionary mapping operators to their QSO counts
        """
        # Clear the previous plot
        self.summary_pie_figure.clear()

        if not operator_qsos:
            # No data to display
            ax = self.summary_pie_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=12)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            ax = self.summary_pie_figure.add_subplot(111)

            # Create the pie chart showing total numbers
            labels = list(operator_qsos.keys())
            sizes = list(operator_qsos.values())

            # Generate colors for better distinction
            colors = plt.cm.Set3(range(len(labels)))

            # Create pie chart with total numbers instead of percentages
            wedges, texts, autotexts = ax.pie(
                sizes,
                labels=[f"{label}\n({size} QSOs)" for label, size in zip(labels, sizes)],
                autopct='',  # No percentage labels
                startangle=90,
                colors=colors,
                textprops={'fontsize': 7, 'weight': 'bold'},  # Reduced font size
                explode=[0.05] * len(labels)
            )

            # Enhance label visibility
            for text in texts:
                text.set_fontsize(7)  # Reduced font size
                text.set_weight('bold')

            ax.axis('equal')

            # Set title
            ax.set_title('Total QSOs by Operator', fontsize=11, fontweight='bold', pad=15)  # Reduced font size

        # Adjust layout
        self.summary_pie_figure.tight_layout()

        # Redraw the canvas
        self.summary_pie_canvas.draw()

    def update_ai_error_analysis(self, analysis_results, summary_report):
        """
        Update the AI error analysis tab with analysis results.

        Args:
            analysis_results: Dictionary of operator analysis results
            summary_report: Summary report dictionary
        """
        # Update summary labels
        self.lbl_ai_total_operators.setText(f"Total Operators: {summary_report['total_operators']}")
        self.lbl_ai_total_errors.setText(f"Total Errors: {summary_report['total_errors']}")
        self.lbl_ai_avg_error_rate.setText(f"Average Error Rate: {summary_report['average_error_rate']:.2f}%")
        self.lbl_ai_most_common_error.setText(f"Most Common Error: {summary_report['most_common_error']}")

        # Update analysis table
        self.table_ai_analysis.setRowCount(0)

        for i, (operator, analysis) in enumerate(sorted(analysis_results.items())):
            self.table_ai_analysis.insertRow(i)

            # Set row height for better readability
            self.table_ai_analysis.setRowHeight(i, 80)

            # Operator
            self.table_ai_analysis.setItem(i, 0, QTableWidgetItem(operator))

            # Total Errors
            self.table_ai_analysis.setItem(i, 1, QTableWidgetItem(str(analysis['total_errors'])))

            # Error Rate
            error_rate_item = QTableWidgetItem(f"{analysis['error_rate']:.2f}%")
            self.table_ai_analysis.setItem(i, 2, error_rate_item)

            # Dominant Error Type
            self.table_ai_analysis.setItem(i, 3, QTableWidgetItem(analysis['dominant_error_type']))

            # Severity
            severity_item = QTableWidgetItem(analysis['severity_level'])
            # Color code severity
            if analysis['severity_level'] == 'Critical':
                severity_item.setForeground(Qt.GlobalColor.red)
            elif analysis['severity_level'] == 'High':
                severity_item.setForeground(Qt.GlobalColor.darkRed)
            elif analysis['severity_level'] == 'Moderate':
                severity_item.setForeground(Qt.GlobalColor.darkYellow)
            elif analysis['severity_level'] == 'Good':
                severity_item.setForeground(Qt.GlobalColor.darkGreen)
            else:
                severity_item.setForeground(Qt.GlobalColor.blue)
            self.table_ai_analysis.setItem(i, 4, severity_item)

            # Recommendations
            recommendations_text = '\n'.join(analysis['recommendations'][:2])  # Show first 2
            self.table_ai_analysis.setItem(i, 5, QTableWidgetItem(recommendations_text))

        # Update chart
        self._update_ai_error_chart(summary_report)

    def _update_ai_error_chart(self, summary_report):
        """
        Update the AI error distribution chart.

        Args:
            summary_report: Summary report dictionary
        """
        # Clear the previous plot
        self.ai_chart_figure.clear()

        if 'error_type_distribution' not in summary_report or not summary_report['error_type_distribution']:
            # No data to display
            ax = self.ai_chart_figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No error data to display',
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=10)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
        else:
            ax = self.ai_chart_figure.add_subplot(111)

            error_types = list(summary_report['error_type_distribution'].keys())
            error_counts = list(summary_report['error_type_distribution'].values())

            # Create bar chart
            colors = ['#ff6b6b', '#4ecdc4', '#45b7d1']
            bars = ax.bar(error_types, error_counts, color=colors, edgecolor='black', linewidth=1.2)

            # Add value labels on bars
            for bar, count in zip(bars, error_counts):
                height = bar.get_height()
                if height > 0:
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                           f'{int(count)}', ha='center', va='bottom', fontsize=9, fontweight='bold')

            ax.set_xlabel('Error Type', fontsize=10, fontweight='bold')
            ax.set_ylabel('Count', fontsize=10, fontweight='bold')
            ax.set_title('Overall Error Type Distribution', fontsize=12, fontweight='bold', pad=15)
            ax.tick_params(axis='x', labelsize=9)
            ax.tick_params(axis='y', labelsize=9)
            ax.grid(True, alpha=0.3, axis='y')

            # Add background color
            ax.set_facecolor('#f8f9fa')

        # Adjust layout and refresh
        self.ai_chart_figure.tight_layout()
        self.ai_chart_canvas.draw()

