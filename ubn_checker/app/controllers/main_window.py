#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main Window Controller

This module defines the MainWindow class, which serves as the main controller for the UBN Checker application.
It handles the interaction between the UI views and the data models.

Author: LW5HR
"""

import os
import sys
from PyQt6.QtWidgets import (
    QMainWindow, QFileDialog, QMessageBox, QTableWidgetItem, 
    QHeaderView, QApplication
)
from PyQt6.QtCore import Qt, QTimer

from ..views.main_window_ui import MainWindowUI
from ..utils.ubn_reader import UbnReader
from ..utils.adif_reader import AdifReader
from ..models.ubn_result import UbnResult


class MainWindow(QMainWindow):
    """
    Main window controller for the UBN Checker application.
    
    This class handles the interaction between the UI views and the data models.
    It processes user input, updates the models, and refreshes the views.
    """
    
    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        
        # Initialize instance variables
        self.ubn_result = None
        self.current_file_path = None
        self.qsos = []  # Store QSOs loaded from ADIF file
        self.adif_file_path = None
        
        # Set up the UI
        self.ui = MainWindowUI()
        self.ui.setup_ui(self)
        
        # Connect signals to slots
        self.connect_signals()
        
        # Set window title
        self.setWindowTitle("UBN Checker")
        
    def connect_signals(self):
        """Connect UI signals to their respective slots."""
        # File menu actions
        self.ui.action_open_ubn.triggered.connect(self.open_ubn_file)
        self.ui.action_open_adif.triggered.connect(self.open_adif_file)
        self.ui.action_exit.triggered.connect(self.close)
        
        # Help menu actions
        self.ui.action_about.triggered.connect(self.show_about_dialog)
        
    def open_ubn_file(self):
        """Open a UBN file and process it."""
        # Check if ADIF file is loaded first
        if not self.qsos:
            QMessageBox.warning(
                self,
                "No ADIF File",
                "Please load an ADIF file first before loading a UBN file."
            )
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open UBN File",
            "",
            "UBN Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            try:
                # Show loading indicator
                self.ui.show_loading("Processing UBN file...")

                # Force UI update to show the loading indicator
                QApplication.processEvents()

                # Process the UBN file with the loaded QSOs
                ubn_reader = UbnReader()
                self.ubn_result = ubn_reader.read_ubn_file(file_path, self.qsos)
                self.current_file_path = file_path
                
                # Update the UI with the results
                self.update_ui_with_results()
                
                # Update the UI to show both files are loaded
                self.ui.lbl_current_file.setText(
                    f"ADIF File: {os.path.basename(self.adif_file_path)} | UBN File: {os.path.basename(file_path)}"
                )
                
                # Hide loading indicator
                self.ui.hide_loading()

                # Show success message
                QMessageBox.information(
                    self,
                    "File Loaded",
                    f"Successfully loaded UBN file: {os.path.basename(file_path)}"
                )
            except Exception as e:
                # Hide loading indicator on error
                self.ui.hide_loading()

                # Show error message
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Failed to load UBN file: {str(e)}"
                )
    
    def open_adif_file(self):
        """Open an ADIF file and process it."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open ADIF File",
            "",
            "ADIF Files (*.adi *.adif);;All Files (*)"
        )
        
        if file_path:
            try:
                # Show loading indicator
                self.ui.show_loading("Loading ADIF file...")

                # Force UI update to show the loading indicator
                QApplication.processEvents()

                # Process the ADIF file
                adif_reader = AdifReader(file_path)
                self.qsos = adif_reader.read()
                self.adif_file_path = file_path
                
                # Update the UI with the QSOs
                self.update_ui_with_qsos(self.qsos)
                
                # Update the UI to show the ADIF file is loaded
                self.ui.lbl_current_file.setText(f"ADIF File: {os.path.basename(file_path)}")
                
                # Hide loading indicator
                self.ui.hide_loading()

                # Show success message
                QMessageBox.information(
                    self,
                    "File Loaded",
                    f"Successfully loaded ADIF file: {os.path.basename(file_path)}"
                )
            except Exception as e:
                # Hide loading indicator on error
                self.ui.hide_loading()

                # Show error message
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Failed to load ADIF file: {str(e)}"
                )
    
    def update_ui_with_results(self):
        """Update the UI with the UBN results."""
        if not self.ubn_result:
            return
        
        # Calculate error percentages
        self.ubn_result.calculate_error_percentages()
        
        # Update operator stats table
        self.ui.update_operator_stats_table(self.ubn_result.operator_stats)
        
        # Update error summary
        total_qsos = sum(self.ubn_result.total_by_op.values())
        total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
        error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0
        
        self.ui.lbl_total_qsos.setText(f"Total QSOs: {total_qsos}")
        self.ui.lbl_total_errors.setText(f"Total Errors: {total_errors}")
        self.ui.lbl_error_percentage.setText(f"Error Percentage: {error_percentage:.2f}%")
        
        # Note: Invalid calls list removed from Summary tab - data now shown in charts

        # Update charts
        self.update_charts()
    
    def update_ui_with_qsos(self, qsos):
        """Update the UI with the QSOs."""
        # Update QSO table
        self.ui.update_qso_table(qsos)
        
        # Get QSOs by operator
        operator_qsos = self.get_qsos_by_operator()
        
        # Update QSOs by operator table in the Summary tab (if it still exists)
        if hasattr(self.ui, 'update_qsos_by_operator_table'):
            self.ui.update_qsos_by_operator_table(operator_qsos)

        # Update summary pie chart with QSOs by operator (main chart in Summary tab)
        self.ui.update_summary_pie_chart(operator_qsos)

        # Note: Pie chart in visualization tab was removed

    def show_about_dialog(self):
        """Show the about dialog."""
        QMessageBox.about(
            self,
            "About UBN Checker",
            "UBN Checker\n\n"
            "A tool for analyzing UBN (Unique, Bad, NIL) files from amateur radio contests.\n\n"
            "© 2025 LW5HR"
        )
        
    def get_qsos_by_operator(self):
        """
        Get a dictionary mapping operators to their QSO count.
        
        Returns:
            A dictionary mapping operators to their QSO count
        """
        operator_qsos = {}
        
        for qso in self.qsos:
            operator = qso.operator
            operator_qsos[operator] = operator_qsos.get(operator, 0) + 1
            
        return operator_qsos
        
    def get_errors_by_operator(self):
        """
        Get a dictionary mapping operators to their error percentage.
        
        Returns:
            A dictionary mapping operators to their error percentage
        """
        if not self.ubn_result:
            return {}
            
        operator_error_percentages = {}
        
        for operator, stats in self.ubn_result.operator_stats.items():
            operator_error_percentages[operator] = stats.error_percentage
            
        return operator_error_percentages
        
    def get_invalid_calls_by_operator(self):
        """
        Get a dictionary mapping operators to their NIL (Not In Log) error count.
        
        Returns:
            A dictionary mapping operators to their NIL error count
        """
        if not self.ubn_result:
            return {}
            
        operator_nil_errors = {}
        
        for operator, stats in self.ubn_result.operator_stats.items():
            operator_nil_errors[operator] = stats.nil_errors
            
        return operator_nil_errors
        
    def get_bad_exchanges_by_operator(self):
        """
        Get a dictionary mapping operators to their bad exchange error count.
        
        Returns:
            A dictionary mapping operators to their bad exchange error count
        """
        if not self.ubn_result:
            return {}
            
        operator_bad_exchanges = {}
        
        for operator, stats in self.ubn_result.operator_stats.items():
            operator_bad_exchanges[operator] = stats.bad_exchange_errors
            
        return operator_bad_exchanges
        
    def update_charts(self):
        """Update the charts with the latest data."""
        # Get QSOs by operator for the summary pie chart
        operator_qsos = self.get_qsos_by_operator()

        # Update summary pie chart with QSOs by operator (main chart in Summary tab)
        self.ui.update_summary_pie_chart(operator_qsos)

        # Update bar chart with errors by operator as percentages
        operator_errors = self.get_errors_by_operator()
        self.ui.update_bar_chart(operator_errors)
        
        # Update invalid calls chart
        operator_invalid_calls = self.get_invalid_calls_by_operator()
        self.ui.update_invalid_calls_chart(operator_invalid_calls)
        
        # Update bad exchanges chart
        operator_bad_exchanges = self.get_bad_exchanges_by_operator()
        self.ui.update_bad_exchanges_chart(operator_bad_exchanges)
