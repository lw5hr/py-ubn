#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Test script for the UBN Checker UI.

This script directly imports and runs the MainWindow class to test if the UI works correctly.
"""

import sys
from PyQt6.QtWidgets import QApplication
from app.controllers.main_window import MainWindow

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
    
    # Start the application event loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
