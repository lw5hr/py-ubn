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
import pandas as pd
import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QFileDialog, QMessageBox, QTableWidgetItem, 
    QHeaderView, QApplication
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QClipboard

# Import reportlab for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image

from ..views.main_window_ui import MainWindowUI
from ..parsers.ubn_reader import UbnReader
from ..parsers.adif_reader import AdifReader
from ..models.ubn_result import UbnResult
from ..utils.sharing import copy_to_clipboard, open_containing_folder, share_via_email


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
        self.ubn_summary = None  # Add UBN summary storage
        self.current_file_path = None
        self.qsos = []  # Store QSOs loaded from ADIF file
        self.adif_file_path = None
        self.last_exported_file = None  # Track the most recently exported file
        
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
        self.ui.action_export_csv.triggered.connect(self.export_to_csv)
        self.ui.action_export_excel.triggered.connect(self.export_to_excel)
        self.ui.action_export_pdf.triggered.connect(self.export_to_pdf)
        self.ui.action_exit.triggered.connect(self.close)
        
        # Share menu actions
        self.ui.action_share_email.triggered.connect(self.share_via_email)
        self.ui.action_copy_to_clipboard.triggered.connect(self.copy_to_clipboard)
        self.ui.action_open_folder.triggered.connect(self.open_containing_folder)
        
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
                self.ui.show_progress("Processing UBN file...")

                # Force UI update to show the loading indicator
                QApplication.processEvents()

                # Process the UBN file with the loaded QSOs
                ubn_reader = UbnReader()
                self.ubn_result, self.ubn_summary = ubn_reader.read_ubn_file(file_path, self.qsos)
                self.current_file_path = file_path
                
                # Update the UI with the results
                self.update_ui_with_results()
                
                # Update the UI to show both files are loaded
                self.ui.lbl_current_file.setText(
                    f"ADIF File: {os.path.basename(self.adif_file_path)} | UBN File: {os.path.basename(file_path)}"
                )
                
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Failed to load UBN file: {str(e)}"
                )
            finally:
                # Always hide loading indicator
                self.ui.hide_progress()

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
                self.ui.show_progress("Loading ADIF file...")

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
                self.ui.hide_progress()

                # Show success message
                QMessageBox.information(
                    self,
                    "File Loaded",
                    f"Successfully loaded ADIF file: {os.path.basename(file_path)}"
                )
            except Exception as e:
                # Hide loading indicator on error
                self.ui.hide_progress()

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
        
        # Calculate error percentages - but first fix the QSO counts
        self._fix_qso_counts()
        self.ubn_result.calculate_error_percentages()
        
        # Update operator stats table
        self.ui.update_operator_stats_table(self.ubn_result.operator_stats)
        
        # Update UBN file summary if available
        if hasattr(self, 'ubn_summary') and self.ubn_summary:
            print(f"DEBUG: UBN Summary found - Raw QSOs: {self.ubn_summary.raw_qso}, Final QSOs: {self.ubn_summary.final_qso}")
            self.ui.update_summary_labels(self.ubn_summary)

            # Use UBN file data if any values were parsed
            if (self.ubn_summary.final_qso > 0 or self.ubn_summary.raw_qso > 0 or
                self.ubn_summary.not_in_log > 0 or self.ubn_summary.incorrect_calls > 0):
                # Use UBN file data
                total_qsos = self.ubn_summary.final_qso if self.ubn_summary.final_qso > 0 else self.ubn_summary.raw_qso
                total_errors = (self.ubn_summary.not_in_log +
                              self.ubn_summary.incorrect_calls +
                              self.ubn_summary.incorrect_exchanges)
                error_percentage = self.ubn_summary.error_rate if self.ubn_summary.error_rate > 0 else ((total_errors / total_qsos * 100) if total_qsos > 0 else 0)
                print(f"DEBUG: Using UBN data - QSOs: {total_qsos}, Errors: {total_errors}, Rate: {error_percentage}")
            else:
                # Fallback to our calculation
                total_qsos = sum(self.ubn_result.total_by_op.values())
                total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
                error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0
                print(f"DEBUG: Using calculated data - QSOs: {total_qsos}, Errors: {total_errors}")
        else:
            print("DEBUG: No UBN summary found, using calculated data")
            # Fallback to our calculation
            total_qsos = sum(self.ubn_result.total_by_op.values())
            total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
            error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0

        # Update calculated summary
        self.ui.update_calculated_summary(total_qsos, total_errors, error_percentage)
        
        # Update charts
        self.update_charts()
        
        # Switch to the summary tab to show the UBN results
        self.ui.tab_widget.setCurrentIndex(0)
    
    def _fix_qso_counts(self):
        """Fix QSO counts to match actual QSOs from ADIF file, not inflated counts."""
        # Count actual QSOs by operator from the ADIF file
        actual_qso_counts = {}
        for qso in self.qsos:
            actual_qso_counts[qso.operator] = actual_qso_counts.get(qso.operator, 0) + 1
        
        # Update the UBN result with correct counts
        self.ubn_result.total_by_op = actual_qso_counts.copy()
        
        # Update operator stats with correct QSO counts
        for operator, count in actual_qso_counts.items():
            if operator in self.ubn_result.operator_stats:
                self.ubn_result.operator_stats[operator].total_qsos = count
            else:
                # Create operator stats if missing
                from ..models.operator_error_stats import OperatorErrorStats
                self.ubn_result.operator_stats[operator] = OperatorErrorStats(
                    operator=operator,
                    total_qsos=count
                )
        
        print(f"DEBUG: Fixed QSO counts - {actual_qso_counts}")
    

    def update_ui_with_qsos(self, qsos):
        """Update the UI with the QSOs."""
        # Update QSO table
        self.ui.update_qso_table(qsos)
        
        # Get QSOs by operator for pie chart
        operator_qsos = {}
        for qso in qsos:
            operator_qsos[qso.operator] = operator_qsos.get(qso.operator, 0) + 1

        # Update summary pie chart with QSOs by operator (show totals instead of percentages initially)
        self.ui.update_pie_chart_with_totals(operator_qsos)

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
        # Get operator stats for charts
        if self.ubn_result and self.ubn_result.operator_stats:
            # Update summary pie chart with QSO counts
            self.ui.update_pie_chart(self.ubn_result.operator_stats)

            # Update bar chart with error percentages
            self.ui.update_bar_chart(self.ubn_result.operator_stats)

            # Update invalid calls chart (NIL errors)
            self.ui.update_invalid_calls_chart(self.ubn_result.operator_stats)

            # Update bad exchanges chart
            self.ui.update_bad_exchanges_chart(self.ubn_result.operator_stats)

    def export_to_csv(self):
        """Export the operator statistics to a CSV file."""
        # Check if data is available to export
        if not self.ubn_result:
            QMessageBox.warning(
                self,
                "No Data",
                "No UBN data available to export. Please load a UBN file first."
            )
            return
            
        # Open a file dialog to let the user choose where to save the file
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export to CSV",
            "",
            "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return  # User cancelled
            
        try:
            # Create a DataFrame from the operator statistics
            data = []
            for operator, stats in self.ubn_result.operator_stats.items():
                data.append({
                    'Operator': stats.operator,
                    'Total QSOs': stats.total_qsos,
                    'NIL Errors': stats.nil_errors,
                    'Bad Exchange Errors': stats.bad_exchange_errors,
                    'Unique Errors': stats.unique_errors,
                    'Total Errors': stats.total_errors,
                    'Error Percentage': stats.error_percentage
                })
                
            # Create a DataFrame and export to CSV
            df = pd.DataFrame(data)
            df.to_csv(file_path, index=False)
            
            # Update last exported file
            self.last_exported_file = file_path
            
            # Create a second DataFrame for invalid callsigns
            if self.ubn_result.invalid_calls:
                invalid_calls_data = [{'Invalid Callsign': call} for call in self.ubn_result.invalid_calls]
                invalid_calls_df = pd.DataFrame(invalid_calls_data)
                
                # Export to a separate CSV file with "_invalid_calls" suffix
                invalid_calls_path = os.path.splitext(file_path)[0] + "_invalid_calls.csv"
                invalid_calls_df.to_csv(invalid_calls_path, index=False)
                
                # Show success message
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Data exported to:\n{file_path}\n{invalid_calls_path}"
                )
            else:
                # Show success message
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Data exported to:\n{file_path}"
                )
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export data: {str(e)}"
            )
            
    def export_to_excel(self):
        """Export the operator statistics to an Excel file."""
        # Check if data is available to export
        if not self.ubn_result:
            QMessageBox.warning(
                self,
                "No Data",
                "No UBN data available to export. Please load a UBN file first."
            )
            return
            
        # Open a file dialog to let the user choose where to save the file
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export to Excel",
            "",
            "Excel Files (*.xlsx);;All Files (*)"
        )
        
        if not file_path:
            return  # User cancelled
            
        try:
            # Create a DataFrame from the operator statistics
            data = []
            for operator, stats in self.ubn_result.operator_stats.items():
                data.append({
                    'Operator': stats.operator,
                    'Total QSOs': stats.total_qsos,
                    'NIL Errors': stats.nil_errors,
                    'Bad Exchange Errors': stats.bad_exchange_errors,
                    'Unique Errors': stats.unique_errors,
                    'Total Errors': stats.total_errors,
                    'Error Percentage': stats.error_percentage
                })
                
            # Create a DataFrame for operator statistics
            df = pd.DataFrame(data)
            
            # Create a DataFrame for invalid callsigns
            invalid_calls_data = [{'Invalid Callsign': call} for call in self.ubn_result.invalid_calls]
            invalid_calls_df = pd.DataFrame(invalid_calls_data)
            
            # Export both DataFrames to different sheets in the same Excel file
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Operator Statistics', index=False)
                if not invalid_calls_df.empty:
                    invalid_calls_df.to_excel(writer, sheet_name='Invalid Callsigns', index=False)
            
            # Update last exported file
            self.last_exported_file = file_path
            
            # Show success message
            QMessageBox.information(
                self,
                "Export Successful",
                f"Data exported to:\n{file_path}"
            )
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export data: {str(e)}"
            )
            
    def export_to_pdf(self):
        """Export the operator statistics to a PDF file."""
        # Check if data is available to export
        if not self.ubn_result:
            QMessageBox.warning(
                self,
                "No Data",
                "No UBN data available to export. Please load a UBN file first."
            )
            return
            
        # Open a file dialog to let the user choose where to save the file
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export to PDF",
            "",
            "PDF Files (*.pdf);;All Files (*)"
        )
        
        if not file_path:
            return  # User cancelled
            
        try:
            # Create a PDF document
            doc = SimpleDocTemplate(file_path, pagesize=letter)
            
            # Create a list to hold the elements of the PDF
            elements = []
            
            # Get styles for paragraphs
            styles = getSampleStyleSheet()
            title_style = styles['Title']
            heading_style = styles['Heading1']
            normal_style = styles['Normal']
            
            # Add title
            elements.append(Paragraph("UBN Checker Report", title_style))
            elements.append(Spacer(1, 0.25 * inch))
            
            # Add date and time
            current_datetime = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elements.append(Paragraph(f"Generated on: {current_datetime}", normal_style))
            elements.append(Spacer(1, 0.1 * inch))
            
            # Add file information
            if hasattr(self, 'adif_file_path') and self.adif_file_path:
                elements.append(Paragraph(f"ADIF File: {os.path.basename(self.adif_file_path)}", normal_style))
            if hasattr(self, 'current_file_path') and self.current_file_path:
                elements.append(Paragraph(f"UBN File: {os.path.basename(self.current_file_path)}", normal_style))
            elements.append(Spacer(1, 0.25 * inch))
            
            # Add summary section
            elements.append(Paragraph("Summary", heading_style))
            elements.append(Spacer(1, 0.1 * inch))
            
            # Calculate summary data
            total_qsos = sum(self.ubn_result.total_by_op.values())
            total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
            error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0
            
            # Add summary data
            summary_data = [
                ["Total QSOs:", str(total_qsos)],
                ["Total Errors:", str(total_errors)],
                ["Error Percentage:", f"{error_percentage:.2f}%"]
            ]
            
            # Create summary table
            summary_table = Table(summary_data, colWidths=[2 * inch, 1.5 * inch])
            summary_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
            ]))
            elements.append(summary_table)
            elements.append(Spacer(1, 0.25 * inch))
            
            # Add operator statistics section
            elements.append(Paragraph("Operator Statistics", heading_style))
            elements.append(Spacer(1, 0.1 * inch))
            
            # Create data for operator statistics table
            operator_data = [
                ["Operator", "Total QSOs", "NIL Errors", "Bad Exchange", "Unique", "Total Errors", "Error %"]
            ]
            
            # Sort operators by error percentage (highest first)
            sorted_operators = sorted(
                self.ubn_result.operator_stats.items(),
                key=lambda x: x[1].error_percentage,
                reverse=True
            )
            
            # Add data for each operator
            for operator, stats in sorted_operators:
                operator_data.append([
                    operator,
                    str(stats.total_qsos),
                    str(stats.nil_errors),
                    str(stats.bad_exchange_errors),
                    str(stats.unique_errors),
                    str(stats.total_errors),
                    f"{stats.error_percentage:.2f}%"
                ])
            
            # Create operator statistics table
            operator_table = Table(operator_data, repeatRows=1)
            operator_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(operator_table)
            elements.append(Spacer(1, 0.25 * inch))
            
            # Add invalid callsigns section if there are any
            if self.ubn_result.invalid_calls:
                elements.append(Paragraph("Invalid Callsigns", heading_style))
                elements.append(Spacer(1, 0.1 * inch))
                
                # Create data for invalid callsigns table
                invalid_calls_data = [["Invalid Callsign"]]
                for call in sorted(self.ubn_result.invalid_calls):
                    invalid_calls_data.append([call])
                
                # Create invalid_calls table
                invalid_calls_table = Table(invalid_calls_data, repeatRows=1)
                invalid_calls_table.setStyle(TableStyle([
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                    ('TOPPADDING', (0, 0), (-1, -1), 3),
                ]))
                elements.append(invalid_calls_table)
            
            # Build the PDF document
            doc.build(elements)
            
            # Update last exported file
            self.last_exported_file = file_path
            
            # Show success message
            QMessageBox.information(
                self,
                "Export Successful",
                f"Data exported to:\n{file_path}"
            )
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export data: {str(e)}"
            )
            
    def share_via_email(self):
        """Share the last exported file via email."""
        share_via_email(self, self.last_exported_file)
        
    def copy_to_clipboard(self):
        """Copy the path of the last exported file to the clipboard."""
        copy_to_clipboard(self, self.last_exported_file)
        
    def open_containing_folder(self):
        """Open the folder containing the last exported file."""
        open_containing_folder(self, self.last_exported_file)

    def load_adif_file(self, file_path):
        """Load an ADIF file and update the UI."""
        try:
            self.ui.show_progress("Loading ADIF file...", 10)

            # Parse ADIF file
            self.ui.show_progress("Parsing ADIF file...", 30)
            self.qsos = self.adif_reader.read_file(file_path)

            self.ui.show_progress("Processing QSOs...", 60)
            print(f"Loaded {len(self.qsos)} QSOs from ADIF file")

            # Update file label
            self.ui.update_file_label(file_path)

            # Update QSO table
            self.ui.show_progress("Updating tables...", 80)
            self.ui.update_qso_table(self.qsos)

            # Count QSOs by operator and update pie chart with total counts
            operator_qsos = {}
            for qso in self.qsos:
                operator_qsos[qso.operator] = operator_qsos.get(qso.operator, 0) + 1

            self.ui.show_progress("Updating charts...", 90)
            self.ui.update_pie_chart_with_totals(operator_qsos)

            # Clear previous UBN data
            self.clear_ubn_data()

            self.ui.hide_progress()

            QMessageBox.information(self.main_window, "Success",
                                  f"Successfully loaded {len(self.qsos)} QSOs from ADIF file.")

        except Exception as e:
            self.ui.hide_progress()
            print(f"Error loading ADIF file: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self.main_window, "Error",
                               f"Failed to load ADIF file: {str(e)}")

    def load_ubn_file(self, file_path):
        """Load a UBN file and analyze it against the loaded QSOs."""
        if not self.qsos:
            QMessageBox.warning(self.main_window, "Warning",
                              "Please load an ADIF file first.")
            return

        try:
            self.ui.show_progress("Loading UBN file...", 10)

            # Parse UBN file
            self.ui.show_progress("Parsing UBN file...", 30)
            self.ubn_result, self.ubn_summary = self.ubn_reader.read_ubn_file(file_path, self.qsos)

            self.ui.show_progress("Fixing QSO counts...", 50)
            # Fix QSO counts to match actual ADIF data
            self._fix_qso_counts()

            self.ui.show_progress("Calculating error percentages...", 70)
            # Calculate error percentages with fixed counts
            self.ubn_result.calculate_error_percentages()

            self.ui.show_progress("Updating display...", 90)
            # Update UI with the results
            self.update_summary_display()

            self.ui.hide_progress()

            QMessageBox.information(self.main_window, "Success",
                                  f"Successfully loaded and analyzed UBN file.")

        except Exception as e:
            self.ui.hide_progress()
            print(f"Error loading UBN file: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self.main_window, "Error",
                               f"Failed to load UBN file: {str(e)}")

    def clear_ubn_data(self):
        """Clear UBN analysis data and reset displays."""
        self.ubn_result = None
        self.ubn_summary = None

        # Clear operator stats table
        self.ui.table_operator_stats.setRowCount(0)

        # Reset summary labels to default values
        from ..models.ubn_summary import UbnSummary
        empty_summary = UbnSummary()
        self.ui.update_summary_labels(empty_summary)
        self.ui.update_calculated_summary(0, 0, 0.0)

        # Clear charts
        self.clear_charts()

    def clear_charts(self):
        """Clear all charts in the visualization tab."""
        # Clear pie chart
        self.ui.summary_pie_figure.clear()
        self.ui.summary_pie_canvas.draw()

        # Clear bar chart
        self.ui.bar_figure.clear()
        self.ui.bar_canvas.draw()

        # Clear invalid calls chart
        self.ui.invalid_calls_figure.clear()
        self.ui.invalid_calls_canvas.draw()

        # Clear bad exchanges chart
        self.ui.bad_exchanges_figure.clear()
        self.ui.bad_exchanges_canvas.draw()

    def update_summary_display(self):
        """Update the summary display with UBN results."""
        if not self.ubn_result:
            return

        # Update operator stats table
        self.ui.update_operator_stats_table(self.ubn_result.operator_stats)

        # Update UBN file summary if available
        if self.ubn_summary:
            print(f"DEBUG: UBN Summary found - Raw QSOs: {self.ubn_summary.raw_qso}, Final QSOs: {self.ubn_summary.final_qso}")
            self.ui.update_summary_labels(self.ubn_summary)

            # Use UBN file data if any values were parsed
            if (self.ubn_summary.final_qso > 0 or self.ubn_summary.raw_qso > 0 or
                self.ubn_summary.not_in_log > 0 or self.ubn_summary.incorrect_calls > 0):
                # Use UBN file data
                total_qsos = self.ubn_summary.final_qso if self.ubn_summary.final_qso > 0 else self.ubn_summary.raw_qso
                total_errors = (self.ubn_summary.not_in_log +
                              self.ubn_summary.incorrect_calls +
                              self.ubn_summary.incorrect_exchanges)
                error_percentage = self.ubn_summary.error_rate if self.ubn_summary.error_rate > 0 else ((total_errors / total_qsos * 100) if total_qsos > 0 else 0)
                print(f"DEBUG: Using UBN data - QSOs: {total_qsos}, Errors: {total_errors}, Rate: {error_percentage}")
            else:
                # Fallback to our calculation
                total_qsos = sum(self.ubn_result.total_by_op.values())
                total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
                error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0
                print(f"DEBUG: Using calculated data - QSOs: {total_qsos}, Errors: {total_errors}")
        else:
            print("DEBUG: No UBN summary found, using calculated data")
            # Fallback to our calculation
            total_qsos = sum(self.ubn_result.total_by_op.values())
            total_errors = sum(op_stats.total_errors for op_stats in self.ubn_result.operator_stats.values())
            error_percentage = (total_errors / total_qsos * 100) if total_qsos > 0 else 0

        # Update calculated summary
        self.ui.update_calculated_summary(total_qsos, total_errors, error_percentage)

        # Update charts
        self.update_charts()

        # Switch to the summary tab to show the UBN results
        self.ui.tab_widget.setCurrentIndex(0)
