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
    QStatusBar, QFileDialog, QMessageBox, QGroupBox, QProgressBar
)
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import QAction, QIcon, QMovie

# Import matplotlib for charts
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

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
        self.create_qso_tab()
        self.create_visualization_tab()
        
        # Add tabs to tab widget
        self.tab_widget.addTab(self.summary_tab, "Summary")
        self.tab_widget.addTab(self.operator_stats_tab, "Operator Stats")
        self.tab_widget.addTab(self.qso_tab, "QSOs")
        self.tab_widget.addTab(self.visualization_tab, "Visualization")
        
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
        self.table_operator_stats.setColumnCount(7)
        self.table_operator_stats.setHorizontalHeaderLabels([
            "Operator", "NIL", "Bad Exchange", "Unique", "Total Errors", "Total QSOs", "Error %"
        ])
        
        # Set table properties
        self.table_operator_stats.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_operator_stats.verticalHeader().setVisible(False)
        self.table_operator_stats.setAlternatingRowColors(True)
        self.table_operator_stats.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.table_operator_stats)
        
    def create_qso_tab(self):
        """Create the QSO tab."""
        self.qso_tab = QWidget()
        layout = QVBoxLayout(self.qso_tab)
        
        # Create QSO table
        self.table_qsos = QTableWidget()
        self.table_qsos.setColumnCount(6)
        self.table_qsos.setHorizontalHeaderLabels([
            "Call", "Date", "Time", "Band", "Mode", "Operator"
        ])
        
        # Set table properties
        self.table_qsos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_qsos.verticalHeader().setVisible(False)
        self.table_qsos.setAlternatingRowColors(True)
        self.table_qsos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.table_qsos)
        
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
            self.table_operator_stats.setItem(i, 2, QTableWidgetItem(str(stats.bad_exchange_errors)))
            self.table_operator_stats.setItem(i, 3, QTableWidgetItem(str(stats.unique_errors)))
            self.table_operator_stats.setItem(i, 4, QTableWidgetItem(str(stats.total_errors)))
            self.table_operator_stats.setItem(i, 5, QTableWidgetItem(str(stats.total_qsos)))
            self.table_operator_stats.setItem(i, 6, QTableWidgetItem(f"{stats.error_percentage:.2f}%"))
            
    def update_qso_table(self, qsos):
        """
        Update the QSO table with the given QSOs.
        
        Args:
            qsos: List of QSO objects
        """
        self.table_qsos.setRowCount(0)
        
        for i, qso in enumerate(qsos):
            self.table_qsos.insertRow(i)
            
            self.table_qsos.setItem(i, 0, QTableWidgetItem(qso.call))
            self.table_qsos.setItem(i, 1, QTableWidgetItem(qso.date.strftime("%Y-%m-%d")))
            self.table_qsos.setItem(i, 2, QTableWidgetItem(qso.time.strftime("%H:%M:%S")))
            self.table_qsos.setItem(i, 3, QTableWidgetItem(qso.band))
            self.table_qsos.setItem(i, 4, QTableWidgetItem(qso.mode))
            self.table_qsos.setItem(i, 5, QTableWidgetItem(qso.operator))
            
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
