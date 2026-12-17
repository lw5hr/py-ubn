#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sharing Utilities

This module provides utilities for sharing files from the UBN Checker application.

Author: LW5HR
"""

import os
import webbrowser
from PyQt6.QtWidgets import QApplication, QMessageBox

def copy_to_clipboard(parent, file_path):
    """
    Copy the path of a file to the clipboard.
    
    Args:
        parent: The parent widget for message boxes
        file_path: The path of the file to copy
    """
    if not file_path:
        QMessageBox.warning(
            parent,
            "No File",
            "No file has been exported yet. Please export a file first."
        )
        return
        
    # Get the clipboard
    clipboard = QApplication.clipboard()
    
    # Set the text to the clipboard
    clipboard.setText(file_path)
    
    # Show success message
    QMessageBox.information(
        parent,
        "Copy Successful",
        f"File path copied to clipboard:\n{file_path}"
    )
    
def open_containing_folder(parent, file_path):
    """
    Open the folder containing a file.
    
    Args:
        parent: The parent widget for message boxes
        file_path: The path of the file whose folder to open
    """
    if not file_path:
        QMessageBox.warning(
            parent,
            "No File",
            "No file has been exported yet. Please export a file first."
        )
        return
        
    # Get the directory of the file
    directory = os.path.dirname(file_path)
    
    # Open the directory in the file explorer
    try:
        # For Windows
        os.startfile(directory)
    except AttributeError:
        # For Linux and macOS
        import subprocess
        subprocess.Popen(['xdg-open', directory])
        
def share_via_email(parent, file_path):
    """
    Share a file via email by opening the default email client.
    
    Args:
        parent: The parent widget for message boxes
        file_path: The path of the file to share
    """
    if not file_path:
        QMessageBox.warning(
            parent,
            "No File",
            "No file has been exported yet. Please export a file first."
        )
        return
        
    # Get the file name
    file_name = os.path.basename(file_path)
    
    # Create the email subject and body
    subject = f"UBN Checker Report: {file_name}"
    body = f"Please find attached the UBN Checker report: {file_name}"
    
    # Create the mailto URL
    mailto_url = f"mailto:?subject={subject}&body={body}"
    
    # Open the default email client
    try:
        webbrowser.open(mailto_url)
        
        # Show information message
        QMessageBox.information(
            parent,
            "Email Client Opened",
            f"Your default email client has been opened.\n\nPlease attach the file manually:\n{file_path}"
        )
    except Exception as e:
        QMessageBox.critical(
            parent,
            "Email Error",
            f"Failed to open email client: {str(e)}"
        )
