#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Debug Configuration for UBN Checker Application

This module provides comprehensive debugging capabilities including:
- Configurable logging levels
- File and console output
- Performance monitoring
- Error tracking
- Debug decorators for method calls

Author: LW5HR
"""

import logging
import logging.handlers
import os
import sys
import time
import traceback
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, Optional

# Debug configuration constants
class DebugConfig:
    """Configuration class for debug settings"""
    
    # Logging levels
    TRACE = 5  # Custom trace level
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL
    
    # Default settings
    DEFAULT_LOG_LEVEL = DEBUG
    DEFAULT_CONSOLE_LEVEL = INFO
    DEFAULT_FILE_LEVEL = DEBUG
    
    # File settings
    LOG_DIR = Path("logs")
    LOG_FILE = "ubn_checker_debug.log"
    MAX_LOG_SIZE = 10 * 1024 * 1024  # 10MB
    BACKUP_COUNT = 5
    
    # Performance monitoring
    PERFORMANCE_THRESHOLD = 0.1  # seconds
    MEMORY_THRESHOLD = 100 * 1024 * 1024  # 100MB
    
    # Debug modes
    VERBOSE_MODE = False
    PERFORMANCE_MODE = False
    UI_DEBUG_MODE = False
    FILE_DEBUG_MODE = False

class DebugLogger:
    """Enhanced logger with debugging capabilities"""
    
    def __init__(self, name: str = "UBNChecker", config: DebugConfig = None):
        """
        Initialize the debug logger
        
        Args:
            name: Logger name
            config: Debug configuration (uses default if None)
        """
        self.config = config or DebugConfig()
        self.logger = logging.getLogger(name)
        self.logger.setLevel(self.config.DEFAULT_LOG_LEVEL)
        
        # Add custom TRACE level
        logging.addLevelName(DebugConfig.TRACE, "TRACE")
        
        # Performance tracking
        self.performance_data = {}
        self.method_calls = {}
        
        # Setup logging handlers
        self._setup_handlers()
        
    def _setup_handlers(self):
        """Setup logging handlers for console and file output"""
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.config.DEFAULT_CONSOLE_LEVEL)
        console_handler.setFormatter(simple_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (rotating)
        self.config.LOG_DIR.mkdir(exist_ok=True)
        log_file_path = self.config.LOG_DIR / self.config.LOG_FILE
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=self.config.MAX_LOG_SIZE,
            backupCount=self.config.BACKUP_COUNT
        )
        file_handler.setLevel(self.config.DEFAULT_FILE_LEVEL)
        file_handler.setFormatter(detailed_formatter)
        self.logger.addHandler(file_handler)
        
        # Error file handler (separate file for errors)
        error_log_path = self.config.LOG_DIR / "ubn_checker_errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_path,
            maxBytes=self.config.MAX_LOG_SIZE,
            backupCount=self.config.BACKUP_COUNT
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        self.logger.addHandler(error_handler)
    
    def trace(self, message: str, *args, **kwargs):
        """Log trace level message"""
        self.logger.log(DebugConfig.TRACE, message, *args, **kwargs)
    
    def debug(self, message: str, *args, **kwargs):
        """Log debug level message"""
        self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """Log info level message"""
        self.logger.info(message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """Log warning level message"""
        self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """Log error level message"""
        self.logger.error(message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """Log critical level message"""
        self.logger.critical(message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """Log exception with traceback"""
        self.logger.exception(message, *args, **kwargs)
    
    def log_exception(self, exc: Exception, context: str = ""):
        """Log exception with context"""
        exc_info = traceback.format_exception(type(exc), exc, exc.__traceback__)
        self.error(f"Exception in {context}: {exc}")
        self.debug(f"Full traceback:\n{''.join(exc_info)}")
    
    def log_performance(self, operation: str, duration: float, details: Dict[str, Any] = None):
        """Log performance metrics"""
        if self.config.PERFORMANCE_MODE:
            details_str = f" - Details: {details}" if details else ""
            if duration > self.config.PERFORMANCE_THRESHOLD:
                self.warning(f"PERFORMANCE: {operation} took {duration:.3f}s{details_str}")
            else:
                self.debug(f"PERFORMANCE: {operation} took {duration:.3f}s{details_str}")
            
            # Store performance data
            if operation not in self.performance_data:
                self.performance_data[operation] = []
            self.performance_data[operation].append({
                'duration': duration,
                'timestamp': datetime.now(),
                'details': details
            })
    
    def log_method_call(self, method_name: str, args: tuple = None, kwargs: dict = None):
        """Log method calls for debugging"""
        if self.config.VERBOSE_MODE:
            args_str = f"args={args}" if args else ""
            kwargs_str = f"kwargs={kwargs}" if kwargs else ""
            params = ", ".join(filter(None, [args_str, kwargs_str]))
            self.trace(f"METHOD CALL: {method_name}({params})")
            
            # Track method call frequency
            self.method_calls[method_name] = self.method_calls.get(method_name, 0) + 1
    
    def log_ui_event(self, event_type: str, widget: str, details: Dict[str, Any] = None):
        """Log UI events for debugging"""
        if self.config.UI_DEBUG_MODE:
            details_str = f" - {details}" if details else ""
            self.debug(f"UI EVENT: {event_type} on {widget}{details_str}")
    
    def log_file_operation(self, operation: str, file_path: str, success: bool = True, details: str = ""):
        """Log file operations"""
        if self.config.FILE_DEBUG_MODE:
            status = "SUCCESS" if success else "FAILED"
            self.debug(f"FILE OP: {operation} on {file_path} - {status} {details}")
    
    def get_performance_report(self) -> str:
        """Generate performance report"""
        if not self.performance_data:
            return "No performance data collected"
        
        report = ["=== PERFORMANCE REPORT ==="]
        for operation, data in self.performance_data.items():
            durations = [d['duration'] for d in data]
            avg_duration = sum(durations) / len(durations)
            max_duration = max(durations)
            min_duration = min(durations)
            count = len(durations)
            
            report.append(f"{operation}:")
            report.append(f"  Calls: {count}")
            report.append(f"  Average: {avg_duration:.3f}s")
            report.append(f"  Min: {min_duration:.3f}s")
            report.append(f"  Max: {max_duration:.3f}s")
        
        return "\n".join(report)
    
    def get_method_call_report(self) -> str:
        """Generate method call frequency report"""
        if not self.method_calls:
            return "No method call data collected"
        
        report = ["=== METHOD CALL REPORT ==="]
        sorted_methods = sorted(self.method_calls.items(), key=lambda x: x[1], reverse=True)
        
        for method, count in sorted_methods:
            report.append(f"{method}: {count} calls")
        
        return "\n".join(report)

def debug_method(logger: DebugLogger = None):
    """
    Decorator to debug method calls with timing and exception handling
    
    Args:
        logger: DebugLogger instance (creates default if None)
    """
    if logger is None:
        logger = get_debug_logger()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            method_name = f"{func.__module__}.{func.__qualname__}"
            
            # Log method call
            logger.log_method_call(method_name, args[1:] if args else None, kwargs)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.log_performance(method_name, duration)
                return result
            
            except Exception as e:
                duration = time.time() - start_time
                logger.log_performance(method_name, duration, {"error": str(e)})
                logger.log_exception(e, method_name)
                raise
        
        return wrapper
    return decorator

def debug_ui_method(logger: DebugLogger = None):
    """
    Decorator specifically for UI methods
    
    Args:
        logger: DebugLogger instance (creates default if None)
    """
    if logger is None:
        logger = get_debug_logger()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            method_name = f"{func.__module__}.{func.__qualname__}"
            
            # Log UI method call
            if hasattr(args[0], '__class__'):
                widget_name = args[0].__class__.__name__
                logger.log_ui_event("method_call", widget_name, {"method": method_name})
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                if duration > 0.05:  # Log slow UI operations
                    logger.warning(f"SLOW UI: {method_name} took {duration:.3f}s")
                
                return result
            
            except Exception as e:
                logger.log_exception(e, f"UI method {method_name}")
                raise
        
        return wrapper
    return decorator

# Global debug logger instance
_debug_logger = None

def get_debug_logger() -> DebugLogger:
    """Get the global debug logger instance"""
    global _debug_logger
    if _debug_logger is None:
        _debug_logger = DebugLogger()
    return _debug_logger

def configure_debug(
    log_level: int = DebugConfig.DEFAULT_LOG_LEVEL,
    console_level: int = DebugConfig.DEFAULT_CONSOLE_LEVEL,
    file_level: int = DebugConfig.DEFAULT_FILE_LEVEL,
    verbose_mode: bool = False,
    performance_mode: bool = False,
    ui_debug_mode: bool = False,
    file_debug_mode: bool = False
):
    """
    Configure global debug settings
    
    Args:
        log_level: Overall logging level
        console_level: Console output level
        file_level: File output level
        verbose_mode: Enable verbose method call logging
        performance_mode: Enable performance monitoring
        ui_debug_mode: Enable UI event debugging
        file_debug_mode: Enable file operation debugging
    """
    global _debug_logger
    
    config = DebugConfig()
    config.DEFAULT_LOG_LEVEL = log_level
    config.DEFAULT_CONSOLE_LEVEL = console_level
    config.DEFAULT_FILE_LEVEL = file_level
    config.VERBOSE_MODE = verbose_mode
    config.PERFORMANCE_MODE = performance_mode
    config.UI_DEBUG_MODE = ui_debug_mode
    config.FILE_DEBUG_MODE = file_debug_mode
    
    _debug_logger = DebugLogger("UBNChecker", config)
    
    # Log configuration
    _debug_logger.info("Debug configuration updated:")
    _debug_logger.info(f"  Log Level: {logging.getLevelName(log_level)}")
    _debug_logger.info(f"  Console Level: {logging.getLevelName(console_level)}")
    _debug_logger.info(f"  File Level: {logging.getLevelName(file_level)}")
    _debug_logger.info(f"  Verbose Mode: {verbose_mode}")
    _debug_logger.info(f"  Performance Mode: {performance_mode}")
    _debug_logger.info(f"  UI Debug Mode: {ui_debug_mode}")
    _debug_logger.info(f"  File Debug Mode: {file_debug_mode}")

def enable_full_debug():
    """Enable all debug features for maximum debugging"""
    configure_debug(
        log_level=DebugConfig.TRACE,
        console_level=DebugConfig.DEBUG,
        file_level=DebugConfig.TRACE,
        verbose_mode=True,
        performance_mode=True,
        ui_debug_mode=True,
        file_debug_mode=True
    )

def enable_production_debug():
    """Enable production-appropriate debug settings"""
    configure_debug(
        log_level=DebugConfig.INFO,
        console_level=DebugConfig.WARNING,
        file_level=DebugConfig.INFO,
        verbose_mode=False,
        performance_mode=False,
        ui_debug_mode=False,
        file_debug_mode=False
    )

# Context managers for temporary debug settings
class DebugContext:
    """Context manager for temporary debug configuration"""
    
    def __init__(self, **kwargs):
        self.new_config = kwargs
        self.old_logger = None
    
    def __enter__(self):
        self.old_logger = _debug_logger
        configure_debug(**self.new_config)
        return get_debug_logger()
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        global _debug_logger
        _debug_logger = self.old_logger

# Example usage and setup
if __name__ == "__main__":
    # Example of how to use the debug system
    
    # Configure for development
    enable_full_debug()
    
    logger = get_debug_logger()
    
    # Test logging
    logger.info("Debug system initialized")
    logger.debug("This is a debug message")
    logger.trace("This is a trace message")
    
    # Test performance logging
    @debug_method(logger)
    def test_function():
        time.sleep(0.1)
        return "test result"
    
    result = test_function()
    
    # Generate reports
    print(logger.get_performance_report())
    print(logger.get_method_call_report())
