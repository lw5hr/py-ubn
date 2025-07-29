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
        self.action_exit = QAction("E&xit", main_window)
        
        # Create Help menu actions
        self.action_about = QAction("&About", main_window)
        
        # Add actions to File menu
        self.menu_file.addAction(self.action_open_adif)
        self.menu_file.addAction(self.action_open_ubn)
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
        
        # Create summary section
        summary_group = QGroupBox("Summary")
        summary_layout = QVBoxLayout(summary_group)
        
        self.lbl_total_qsos = QLabel("Total QSOs: 0")
        self.lbl_total_errors = QLabel("Total Errors: 0")
        self.lbl_error_percentage = QLabel("Error Percentage: 0.00%")
        
        summary_layout.addWidget(self.lbl_total_qsos)
        summary_layout.addWidget(self.lbl_total_errors)
        summary_layout.addWidget(self.lbl_error_percentage)
        
        layout.addWidget(summary_group)
        
        # Create QSOs by operator chart section (moved from visualization tab)
        qsos_chart_group = QGroupBox("QSOs by Operator")
        qsos_chart_layout = QVBoxLayout(qsos_chart_group)

        # Create figure and canvas for pie chart
        self.summary_pie_figure = Figure(figsize=(8, 6), dpi=100)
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
        """Create loading indicator components."""
        # Create loading progress bar
        self.loading_progress = QProgressBar()
        self.loading_progress.setRange(0, 0)  # Indeterminate progress
        self.loading_progress.setVisible(False)
        self.loading_progress.setMaximumHeight(20)
        
        # Create loading label
        self.loading_label = QLabel("Processing file...")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_label.setVisible(False)
        
        # Add loading components to status bar
        self.status_bar.addWidget(self.loading_label)
        self.status_bar.addPermanentWidget(self.loading_progress)
        
    def show_loading(self, message="Processing file..."):
        """Show loading indicator with optional custom message."""
        self.loading_label.setText(message)
        self.loading_label.setVisible(True)
        self.loading_progress.setVisible(True)
        
        # Disable file menu actions during loading
        self.action_open_adif.setEnabled(False)
        self.action_open_ubn.setEnabled(False)
        
    def hide_loading(self):
        """Hide loading indicator."""
        self.loading_label.setVisible(False)
        self.loading_progress.setVisible(False)
        
        # Re-enable file menu actions
        self.action_open_adif.setEnabled(True)
        self.action_open_ubn.setEnabled(True)
        
    def update_pie_chart(self, operator_qsos):
        """
        Update the pie chart with QSOs by operator.
        
        Args:
            operator_qsos: Dictionary mapping operators to their QSO count
        """
        # Clear the figure
        self.pie_figure.clear()
        
        # Create a subplot
        ax = self.pie_figure.add_subplot(111)
        
        # Create the pie chart
        labels = list(operator_qsos.keys())
        sizes = list(operator_qsos.values())
        
        ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle
        
        # Set title
        ax.set_title('QSOs by Operator')
        
        # Redraw the canvas
        self.pie_canvas.draw()
        
    def update_summary_pie_chart(self, operator_qsos):
        """
        Update the pie chart in the Summary tab with QSOs by operator.

        Args:
            operator_qsos: Dictionary mapping operators to their QSO count
        """
        # Clear the figure
        self.summary_pie_figure.clear()

        # Create a subplot with larger size for better visibility
        ax = self.summary_pie_figure.add_subplot(111)

        # Create the pie chart with improved visibility
        labels = list(operator_qsos.keys())
        sizes = list(operator_qsos.values())

        # Generate colors for better distinction
        colors = plt.cm.Set3(range(len(labels)))

        # Create pie chart with enhanced formatting and smaller fonts
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct='%1.1f%%',
            startangle=90,
            colors=colors,
            textprops={'fontsize': 8, 'weight': 'bold'},  # Reduced from 10 to 8
            explode=[0.05] * len(labels)  # Slightly separate all slices for better visibility
        )

        # Enhance text visibility with smaller fonts
        for autotext in autotexts:
            autotext.set_color('black')
            autotext.set_fontsize(7)  # Reduced from 9 to 7
            autotext.set_weight('bold')

        # Enhance label visibility with smaller fonts
        for text in texts:
            text.set_fontsize(8)  # Reduced from 10 to 8
            text.set_weight('bold')

        ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle

        # Set title with smaller font
        ax.set_title('QSOs by Operator', fontsize=12, fontweight='bold', pad=15)  # Reduced from 14 to 12

        # Adjust layout to prevent label cutoff
        self.summary_pie_figure.tight_layout()

        # Redraw the canvas
        self.summary_pie_canvas.draw()

    def update_bar_chart(self, operator_error_percentages):
        """
        Update the bar chart with error percentages by operator.
        
        Args:
            operator_error_percentages: Dictionary mapping operators to their error percentage
        """
        # Clear the figure
        self.bar_figure.clear()
        
        # Create a subplot with better spacing
        ax = self.bar_figure.add_subplot(111)
        
        # Create the bar chart with improved visibility
        operators = list(operator_error_percentages.keys())
        error_percentages = list(operator_error_percentages.values())
        
        # Generate colors for better distinction
        colors = plt.cm.Set1(range(len(operators)))

        bars = ax.bar(operators, error_percentages, color=colors, edgecolor='black', linewidth=1)

        # Add percentage labels on top of each bar with smaller fonts
        for i, bar in enumerate(bars):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{height:.1f}%\n({operators[i]})',
                    ha='center', va='bottom', fontsize=7, fontweight='bold')  # Reduced from 9 to 7

        # Set labels and title with smaller fonts
        ax.set_xlabel('Operator', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_ylabel('Error Percentage (%)', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_title('Error Percentage by Operator', fontsize=12, fontweight='bold', pad=15)  # Reduced from 14 to 12

        # Improve x-axis labels visibility with smaller fonts
        ax.tick_params(axis='x', labelsize=8, labelrotation=45)  # Reduced from 10 to 8
        ax.tick_params(axis='y', labelsize=8)  # Reduced from 10 to 8

        # Add grid for better readability
        ax.grid(True, alpha=0.3, axis='y')

        # Adjust layout to prevent label cutoff
        self.bar_figure.tight_layout()

        # Redraw the canvas
        self.bar_canvas.draw()
        
    def update_invalid_calls_chart(self, operator_invalid_calls):
        """
        Update the invalid calls chart with the given data.
        
        Args:
            operator_invalid_calls: Dictionary mapping operators to their invalid calls count
        """
        # Clear the figure
        self.invalid_calls_figure.clear()
        
        # Create a subplot with better spacing
        ax = self.invalid_calls_figure.add_subplot(111)
        
        # Create the bar chart with improved visibility
        operators = list(operator_invalid_calls.keys())
        invalid_calls = list(operator_invalid_calls.values())
        
        # Generate colors for better distinction
        colors = plt.cm.Set2(range(len(operators)))

        bars = ax.bar(operators, invalid_calls, color=colors, edgecolor='black', linewidth=1)

        # Add count labels on top of each bar with smaller fonts
        for i, bar in enumerate(bars):
            height = bar.get_height()
            if height > 0:  # Only add label if there are invalid calls
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                        f'{int(height)}\n({operators[i]})',
                        ha='center', va='bottom', fontsize=7, fontweight='bold')  # Reduced from 9 to 7

        # Set labels and title with smaller fonts
        ax.set_xlabel('Operator', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_ylabel('Invalid Calls Count', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_title('Invalid Calls by Operator', fontsize=12, fontweight='bold', pad=15)  # Reduced from 14 to 12

        # Improve x-axis labels visibility with smaller fonts
        ax.tick_params(axis='x', labelsize=8, labelrotation=45)  # Reduced from 10 to 8
        ax.tick_params(axis='y', labelsize=8)  # Reduced from 10 to 8

        # Add grid for better readability
        ax.grid(True, alpha=0.3, axis='y')

        # Adjust layout to prevent label cutoff
        self.invalid_calls_figure.tight_layout()

        # Redraw the canvas
        self.invalid_calls_canvas.draw()
        
    def update_bad_exchanges_chart(self, operator_bad_exchanges):
        """
        Update the bad exchanges chart with the given data.
        
        Args:
            operator_bad_exchanges: Dictionary mapping operators to their bad exchanges count
        """
        # Clear the figure
        self.bad_exchanges_figure.clear()
        
        # Create a subplot with better spacing
        ax = self.bad_exchanges_figure.add_subplot(111)
        
        # Create the bar chart with improved visibility
        operators = list(operator_bad_exchanges.keys())
        bad_exchanges = list(operator_bad_exchanges.values())
        
        # Generate colors for better distinction
        colors = plt.cm.Dark2(range(len(operators)))

        bars = ax.bar(operators, bad_exchanges, color=colors, edgecolor='black', linewidth=1)

        # Add count labels on top of each bar with smaller fonts
        for i, bar in enumerate(bars):
            height = bar.get_height()
            if height > 0:  # Only add label if there are bad exchanges
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                        f'{int(height)}\n({operators[i]})',
                        ha='center', va='bottom', fontsize=7, fontweight='bold')  # Reduced from 9 to 7

        # Set labels and title with smaller fonts
        ax.set_xlabel('Operator', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_ylabel('Bad Exchanges Count', fontsize=10, fontweight='bold')  # Reduced from 12 to 10
        ax.set_title('Bad Exchanges by Operator', fontsize=12, fontweight='bold', pad=15)  # Reduced from 14 to 12

        # Improve x-axis labels visibility with smaller fonts
        ax.tick_params(axis='x', labelsize=8, labelrotation=45)  # Reduced from 10 to 8
        ax.tick_params(axis='y', labelsize=8)  # Reduced from 10 to 8

        # Add grid for better readability
        ax.grid(True, alpha=0.3, axis='y')

        # Adjust layout to prevent label cutoff
        self.bad_exchanges_figure.tight_layout()

        # Redraw the canvas
        self.bad_exchanges_canvas.draw()
