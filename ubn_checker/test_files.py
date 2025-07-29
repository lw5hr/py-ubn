#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Test script for loading sample files in the UBN Checker UI.

This script loads sample ADIF and UBN files to test if the application
correctly processes the files and updates the UI.
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from app.controllers.main_window import MainWindow
from app.utils.adif_reader import AdifReader
from app.utils.ubn_reader import UbnReader

def load_files(window):
    """
    Load sample files and display the results.
    
    Args:
        window: The main window instance
    """
    print("Loading sample files...")
    
    # Get the absolute paths to the sample files
    script_dir = os.path.dirname(os.path.abspath(__file__))
    adif_file = os.path.join(script_dir, "sample_adif.adi")
    ubn_file = os.path.join(script_dir, "sample_ubn.txt")
    
    # Check if the files exist
    if not os.path.exists(adif_file):
        print(f"Error: ADIF file not found: {adif_file}")
        return
    if not os.path.exists(ubn_file):
        print(f"Error: UBN file not found: {ubn_file}")
        return
    
    print(f"ADIF file: {adif_file}")
    print(f"UBN file: {ubn_file}")
    
    # Load the ADIF file
    try:
        adif_reader = AdifReader(adif_file)
        window.qsos = adif_reader.read()
        window.adif_file_path = adif_file
        
        # Update the UI with the QSOs
        window.update_ui_with_qsos(window.qsos)
        
        # Update the UI to show the ADIF file is loaded
        window.ui.lbl_current_file.setText(f"ADIF File: {os.path.basename(adif_file)}")
        
        print(f"Successfully loaded ADIF file with {len(window.qsos)} QSOs")
    except Exception as e:
        print(f"Error loading ADIF file: {e}")
        return
    
    # Load the UBN file
    try:
        ubn_reader = UbnReader()
        window.ubn_result = ubn_reader.read_ubn_file(ubn_file, window.qsos)
        window.current_file_path = ubn_file
        
        # Update the UI with the results
        window.update_ui_with_results()
        
        # Update the UI to show both files are loaded
        window.ui.lbl_current_file.setText(
            f"ADIF File: {os.path.basename(adif_file)} | UBN File: {os.path.basename(ubn_file)}"
        )
        
        print("Successfully loaded UBN file")
        print(f"Total QSOs: {sum(window.ubn_result.total_by_op.values())}")
        print(f"Total errors: {sum(op_stats.total_errors for op_stats in window.ubn_result.operator_stats.values())}")
        print(f"Operators: {list(window.ubn_result.operator_stats.keys())}")
    except Exception as e:
        print(f"Error loading UBN file: {e}")
        return
    
    print("Files loaded successfully")

def main():
    """
    Main function that initializes and runs the application.
    """
    # Create the application
    app = QApplication(sys.argv)
    
    # Create and show the main window
    window = MainWindow()
    window.show()
    
    # Print a message to confirm the UI is running
    print("UBN Checker UI is running...")
    
    # Schedule the file loading to happen after the UI is displayed
    QTimer.singleShot(1000, lambda: load_files(window))
    
    # Start the application event loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
