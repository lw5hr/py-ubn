#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Checker Application Entry Point

This module serves as the main entry point for the UBN Checker application.
It initializes the application, sets up the UI, and starts the main event loop.

Author: LW5HR
"""

import sys
import os
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

# Add parent directory to path for debug imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import debug functionality
try:
    from debug_config import get_debug_logger, debug_method, configure_debug, DebugConfig
    DEBUG_AVAILABLE = True
except ImportError:
    # Fallback if debug_config is not available
    DEBUG_AVAILABLE = False
    
    class MockLogger:
        def info(self, msg): print(f"INFO: {msg}")
        def debug(self, msg): pass
        def error(self, msg): print(f"ERROR: {msg}")
        def warning(self, msg): print(f"WARNING: {msg}")
    
    def get_debug_logger():
        return MockLogger()
    
    def debug_method():
        def decorator(func):
            return func
        return decorator

# Initialize logger
logger = get_debug_logger()


def resource_path(name):
    """Path of a file in ubn_checker/resources, also inside the PyInstaller bundle."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "resources", name)

@debug_method()
def main():
    """
    Main function that initializes and runs the application.
    """
    logger.info("UBN Checker application starting...")
    
    # Setup basic debug configuration if available
    if DEBUG_AVAILABLE:
        # Check for debug arguments
        if "--debug" in sys.argv:
            configure_debug(
                log_level=DebugConfig.DEBUG,
                console_level=DebugConfig.DEBUG,
                performance_mode="--performance" in sys.argv
            )
            logger.info("Debug mode enabled")
        else:
            configure_debug(
                log_level=DebugConfig.INFO,
                console_level=DebugConfig.INFO
            )
    
    try:
        logger.debug("Creating QApplication...")
        # Create the application
        app = QApplication(sys.argv)
        from app.version import APP_NAME, __version__
        app.setApplicationName(APP_NAME)
        app.setApplicationVersion(__version__)
        app.setOrganizationName("LW5HR")
        icon_file = resource_path("ubn_checker.ico")
        if os.path.exists(icon_file):
            app.setWindowIcon(QIcon(icon_file))
        
        logger.debug("Importing MainWindow...")
        # Import and create the main window
        from app.controllers.main_window import MainWindow
        
        logger.debug("Creating MainWindow instance...")
        window = MainWindow()
        
        logger.debug("Showing main window...")
        window.show()
        
        # Print a message to confirm the UI is running
        print("UBN Checker application starting...")
        if DEBUG_AVAILABLE and "--debug" in sys.argv:
            print("Debug mode enabled - check logs/ directory for detailed logs")
        
        logger.info("Starting application event loop...")
        # Start the application event loop
        exit_code = app.exec()
        
        logger.info(f"Application exiting with code: {exit_code}")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        if DEBUG_AVAILABLE:
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
