#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Checker Application Entry Point - Debug Enhanced Version

This module serves as the main entry point for the UBN Checker application with enhanced debugging capabilities.
It initializes the application, sets up the UI, enables debugging, and starts the main event loop.
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

# Add the current directory to Python path to import debug_config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from debug_config import (
    configure_debug, enable_full_debug, enable_production_debug, 
    get_debug_logger, debug_method, DebugConfig
)

# Initialize debug logger
logger = get_debug_logger()

@debug_method(logger)
def setup_debug_environment():
    """Setup debug environment based on command line arguments or environment variables"""
    
    # Check for debug mode from command line or environment
    debug_mode = "--debug" in sys.argv or os.getenv("UBN_DEBUG", "").lower() in ("1", "true", "yes")
    verbose_mode = "--verbose" in sys.argv or os.getenv("UBN_VERBOSE", "").lower() in ("1", "true", "yes")
    performance_mode = "--performance" in sys.argv or os.getenv("UBN_PERFORMANCE", "").lower() in ("1", "true", "yes")
    
    if debug_mode:
        if verbose_mode:
            logger.info("Enabling full debug mode (verbose)")
            enable_full_debug()
        else:
            logger.info("Enabling standard debug mode")
            configure_debug(
                log_level=DebugConfig.DEBUG,
                console_level=DebugConfig.INFO,
                file_level=DebugConfig.DEBUG,
                performance_mode=performance_mode,
                ui_debug_mode=True,
                file_debug_mode=True
            )
    else:
        logger.info("Using production debug settings")
        enable_production_debug()
    
    # Log system information
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Platform: {sys.platform}")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info(f"Application arguments: {sys.argv}")

@debug_method(logger)
def setup_exception_handling():
    """Setup global exception handling"""
    
    def handle_exception(exc_type, exc_value, exc_traceback):
        """Global exception handler"""
        if issubclass(exc_type, KeyboardInterrupt):
            # Allow Ctrl+C to work normally
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
        
        # Also log to stderr for immediate visibility
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
    
    sys.excepthook = handle_exception

@debug_method(logger)
def create_application():
    """Create and configure the QApplication"""
    logger.info("Creating QApplication...")
    
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("UBN Checker")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("LW5HR")
    app.setOrganizationDomain("github.com/lw5hr")
    
    logger.info("QApplication created successfully")
    return app

@debug_method(logger)
def create_main_window():
    """Create and configure the main window"""
    logger.info("Creating main window...")
    
    try:
        from app.controllers.main_window import MainWindow
        window = MainWindow()
        
        logger.info("Main window created successfully")
        return window
        
    except Exception as e:
        logger.log_exception(e, "creating main window")
        raise

@debug_method(logger)
def setup_debug_shortcuts(app, window):
    """Setup debug keyboard shortcuts"""
    from PyQt6.QtGui import QShortcut, QKeySequence
    from PyQt6.QtCore import Qt
    
    def show_performance_report():
        """Show performance report in console"""
        report = logger.get_performance_report()
        print("\n" + "="*50)
        print(report)
        print("="*50 + "\n")
        logger.info("Performance report displayed")
    
    def show_method_call_report():
        """Show method call report in console"""
        report = logger.get_method_call_report()
        print("\n" + "="*50)
        print(report)
        print("="*50 + "\n")
        logger.info("Method call report displayed")
    
    def toggle_debug_level():
        """Toggle between debug and info log levels"""
        current_level = logger.logger.getEffectiveLevel()
        if current_level == DebugConfig.DEBUG:
            logger.logger.setLevel(DebugConfig.INFO)
            logger.info("Debug level changed to INFO")
        else:
            logger.logger.setLevel(DebugConfig.DEBUG)
            logger.info("Debug level changed to DEBUG")
    
    # Ctrl+Shift+P for performance report
    perf_shortcut = QShortcut(QKeySequence(Qt.Key.Key_P | Qt.Modifier.CTRL | Qt.Modifier.SHIFT), window)
    perf_shortcut.activated.connect(show_performance_report)
    
    # Ctrl+Shift+M for method call report
    method_shortcut = QShortcut(QKeySequence(Qt.Key.Key_M | Qt.Modifier.CTRL | Qt.Modifier.SHIFT), window)
    method_shortcut.activated.connect(show_method_call_report)
    
    # Ctrl+Shift+D to toggle debug level
    debug_shortcut = QShortcut(QKeySequence(Qt.Key.Key_D | Qt.Modifier.CTRL | Qt.Modifier.SHIFT), window)
    debug_shortcut.activated.connect(toggle_debug_level)
    
    logger.info("Debug shortcuts configured:")
    logger.info("  Ctrl+Shift+P: Show performance report")
    logger.info("  Ctrl+Shift+M: Show method call report")
    logger.info("  Ctrl+Shift+D: Toggle debug level")

@debug_method(logger)
def setup_periodic_debug_tasks(app):
    """Setup periodic debug tasks"""
    
    def log_memory_usage():
        """Log current memory usage"""
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            
            if memory_mb > DebugConfig.MEMORY_THRESHOLD / (1024 * 1024):
                logger.warning(f"High memory usage: {memory_mb:.1f} MB")
            else:
                logger.debug(f"Memory usage: {memory_mb:.1f} MB")
                
        except ImportError:
            logger.debug("psutil not available for memory monitoring")
        except Exception as e:
            logger.debug(f"Error checking memory usage: {e}")
    
    # Setup timer for periodic tasks (every 30 seconds)
    timer = QTimer()
    timer.timeout.connect(log_memory_usage)
    timer.start(30000)  # 30 seconds
    
    logger.info("Periodic debug tasks configured")

@debug_method(logger)
def main():
    """
    Main function that initializes and runs the application with enhanced debugging.
    """
    logger.info("="*60)
    logger.info("UBN Checker Application Starting")
    logger.info("="*60)
    
    try:
        # Setup debug environment
        setup_debug_environment()
        
        # Setup global exception handling
        setup_exception_handling()
        
        # Create the application
        app = create_application()
        
        # Create the main window
        window = create_main_window()
        
        # Setup debug features
        setup_debug_shortcuts(app, window)
        setup_periodic_debug_tasks(app)
        
        # Show the window
        logger.info("Showing main window...")
        window.show()
        
        # Print startup message
        print("UBN Checker application starting...")
        print("Debug mode enabled - check logs/ directory for detailed logs")
        print("Debug shortcuts:")
        print("  Ctrl+Shift+P: Show performance report")
        print("  Ctrl+Shift+M: Show method call report")
        print("  Ctrl+Shift+D: Toggle debug level")
        
        logger.info("Starting application event loop...")
        
        # Start the application event loop
        exit_code = app.exec()
        
        logger.info(f"Application exiting with code: {exit_code}")
        
        # Generate final reports
        logger.info("Generating final debug reports...")
        perf_report = logger.get_performance_report()
        method_report = logger.get_method_call_report()
        
        if perf_report != "No performance data collected":
            logger.info(f"Final performance report:\n{perf_report}")
        
        if method_report != "No method call data collected":
            logger.info(f"Final method call report:\n{method_report}")
        
        logger.info("UBN Checker Application Terminated")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.critical("Fatal error in main()", exc_info=True)
        print(f"Fatal error: {e}")
        print("Check logs/ubn_checker_errors.log for details")
        sys.exit(1)

if __name__ == "__main__":
    main()
