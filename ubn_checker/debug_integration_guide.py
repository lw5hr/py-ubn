#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Debug Integration Examples for UBN Checker

This file demonstrates how to integrate the debug system into existing UBN Checker files.
It provides examples and ready-to-use code snippets for adding debugging to controllers, utils, and models.
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from debug_config import get_debug_logger, debug_method, debug_ui_method

# Get the debug logger
logger = get_debug_logger()

# ================================================================================
# EXAMPLE 1: Enhanced UBN Reader with Debug Support
# ================================================================================

class DebugEnhancedUbnReader:
    """
    Example of how to add debugging to the UbnReader class
    
    This shows the pattern for adding debugging to utility classes.
    """
    
    def __init__(self):
        self.logger = get_debug_logger()
        self.logger.info("UbnReader initialized")
    
    @debug_method()
    def read_ubn_file(self, file_path: str, qsos: list):
        """Read and parse UBN file with debug logging"""
        self.logger.info(f"Starting to read UBN file: {file_path}")
        self.logger.debug(f"QSOs provided: {len(qsos)} entries")
        
        try:
            # Log file operation
            self.logger.log_file_operation("read", file_path, True, f"File size: {os.path.getsize(file_path)} bytes")
            
            # Original parsing logic would go here
            # For demonstration, we'll simulate the process
            
            with open(file_path, 'r', encoding='utf-8') as file:
                lines = file.readlines()
                self.logger.debug(f"Read {len(lines)} lines from UBN file")
                
                # Process each line
                for line_num, line in enumerate(lines, 1):
                    if line.strip():
                        self.logger.trace(f"Processing line {line_num}: {line.strip()}")
                        # Processing logic here
            
            self.logger.info("UBN file processing completed successfully")
            return self._create_mock_result()
            
        except FileNotFoundError:
            self.logger.error(f"UBN file not found: {file_path}")
            self.logger.log_file_operation("read", file_path, False, "File not found")
            raise
        except PermissionError:
            self.logger.error(f"Permission denied reading UBN file: {file_path}")
            self.logger.log_file_operation("read", file_path, False, "Permission denied")
            raise
        except Exception as e:
            self.logger.log_exception(e, f"reading UBN file {file_path}")
            self.logger.log_file_operation("read", file_path, False, f"Error: {str(e)}")
            raise
    
    def _create_mock_result(self):
        """Create a mock result for demonstration"""
        return {"status": "success", "errors": 0, "total": 100}

# ================================================================================
# EXAMPLE 2: Enhanced ADIF Reader with Debug Support
# ================================================================================

class DebugEnhancedAdifReader:
    """
    Example of how to add debugging to the AdifReader class
    """
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.logger = get_debug_logger()
        self.logger.info(f"AdifReader initialized for file: {file_path}")
        
        # Validate file exists
        if not os.path.exists(file_path):
            self.logger.error(f"ADIF file does not exist: {file_path}")
            raise FileNotFoundError(f"ADIF file not found: {file_path}")
    
    @debug_method()
    def read(self):
        """Read and parse ADIF file with comprehensive debugging"""
        self.logger.info(f"Starting to read ADIF file: {self.file_path}")
        
        try:
            file_size = os.path.getsize(self.file_path)
            self.logger.debug(f"ADIF file size: {file_size} bytes")
            self.logger.log_file_operation("read", self.file_path, True, f"Size: {file_size} bytes")
            
            qsos = []
            with open(self.file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                self.logger.debug(f"Read {len(content)} characters from ADIF file")
                
                # Parse ADIF records
                records = self._parse_adif_content(content)
                self.logger.info(f"Found {len(records)} ADIF records")
                
                for i, record in enumerate(records):
                    try:
                        qso = self._parse_qso_record(record, i + 1)
                        if qso:
                            qsos.append(qso)
                            if i < 5:  # Log first 5 QSOs for debugging
                                self.logger.trace(f"Parsed QSO {i+1}: {qso}")
                    
                    except Exception as e:
                        self.logger.warning(f"Error parsing QSO record {i+1}: {e}")
                        self.logger.debug(f"Problematic record: {record}")
                        continue
            
            self.logger.info(f"Successfully parsed {len(qsos)} QSOs from ADIF file")
            return qsos
            
        except Exception as e:
            self.logger.log_exception(e, f"reading ADIF file {self.file_path}")
            self.logger.log_file_operation("read", self.file_path, False, f"Error: {str(e)}")
            raise
    
    def _parse_adif_content(self, content: str):
        """Parse ADIF content into individual records"""
        # Mock parsing logic for demonstration
        self.logger.trace("Parsing ADIF content into records")
        records = content.split('<eor>')
        self.logger.debug(f"Split content into {len(records)} potential records")
        return [r.strip() for r in records if r.strip()]
    
    def _parse_qso_record(self, record: str, record_num: int):
        """Parse individual QSO record"""
        self.logger.trace(f"Parsing QSO record {record_num}")
        # Mock QSO object for demonstration
        return {"record_num": record_num, "call": "TEST", "band": "20M"}

# ================================================================================
# EXAMPLE 3: Enhanced Main Window Controller with Debug Support
# ================================================================================

class DebugEnhancedMainWindow:
    """
    Example of how to add debugging to the MainWindow controller
    
    This shows the pattern for adding debugging to UI controllers.
    """
    
    def __init__(self):
        self.logger = get_debug_logger()
        self.logger.info("MainWindow controller initializing")
        
        # Track UI state for debugging
        self.ui_state = {
            'ubn_file_loaded': False,
            'adif_file_loaded': False,
            'last_operation': None
        }
        
        self.logger.debug(f"Initial UI state: {self.ui_state}")
    
    @debug_ui_method()
    def open_ubn_file(self):
        """Open UBN file with comprehensive UI debugging"""
        self.logger.log_ui_event("button_click", "open_ubn_file")
        
        try:
            # Check prerequisites
            if not self.ui_state['adif_file_loaded']:
                self.logger.warning("User attempted to open UBN file without ADIF file loaded")
                self.logger.log_ui_event("validation_error", "open_ubn_file", 
                                       {"error": "no_adif_file"})
                # Show warning dialog
                return
            
            # Simulate file dialog
            self.logger.log_ui_event("dialog_open", "file_dialog", {"type": "ubn_file"})
            file_path = "/mock/path/test.txt"  # Mock file path
            
            if file_path:
                self.logger.info(f"User selected UBN file: {file_path}")
                
                # Process the file
                self._process_ubn_file(file_path)
                
                # Update UI state
                self.ui_state['ubn_file_loaded'] = True
                self.ui_state['last_operation'] = 'open_ubn_file'
                self.logger.debug(f"Updated UI state: {self.ui_state}")
                
                self.logger.log_ui_event("file_loaded", "ubn_file", 
                                       {"file_path": file_path, "success": True})
            else:
                self.logger.info("User cancelled UBN file selection")
                self.logger.log_ui_event("dialog_cancelled", "file_dialog")
                
        except Exception as e:
            self.logger.log_exception(e, "opening UBN file")
            self.logger.log_ui_event("error", "open_ubn_file", {"error": str(e)})
            # Show error dialog
    
    @debug_ui_method()
    def open_adif_file(self):
        """Open ADIF file with UI debugging"""
        self.logger.log_ui_event("button_click", "open_adif_file")
        
        try:
            # Simulate file dialog
            self.logger.log_ui_event("dialog_open", "file_dialog", {"type": "adif_file"})
            file_path = "/mock/path/test.adi"  # Mock file path
            
            if file_path:
                self.logger.info(f"User selected ADIF file: {file_path}")
                
                # Process the file
                self._process_adif_file(file_path)
                
                # Update UI state
                self.ui_state['adif_file_loaded'] = True
                self.ui_state['last_operation'] = 'open_adif_file'
                self.logger.debug(f"Updated UI state: {self.ui_state}")
                
                self.logger.log_ui_event("file_loaded", "adif_file", 
                                       {"file_path": file_path, "success": True})
            else:
                self.logger.info("User cancelled ADIF file selection")
                self.logger.log_ui_event("dialog_cancelled", "file_dialog")
                
        except Exception as e:
            self.logger.log_exception(e, "opening ADIF file")
            self.logger.log_ui_event("error", "open_adif_file", {"error": str(e)})
    
    def _process_ubn_file(self, file_path: str):
        """Process UBN file with debugging"""
        self.logger.debug(f"Processing UBN file: {file_path}")
        # Mock processing
        pass
    
    def _process_adif_file(self, file_path: str):
        """Process ADIF file with debugging"""
        self.logger.debug(f"Processing ADIF file: {file_path}")
        # Mock processing
        pass

# ================================================================================
# INTEGRATION GUIDE AND TEMPLATES
# ================================================================================

def print_integration_guide():
    """Print a guide on how to integrate debugging into existing files"""
    
    guide = """
================================================================================
UBN CHECKER DEBUG INTEGRATION GUIDE
================================================================================

To add debugging to existing UBN Checker files, follow these patterns:

1. IMPORT DEBUG MODULES (add to top of file):
   
   from debug_config import get_debug_logger, debug_method, debug_ui_method
   
   # Get logger instance
   logger = get_debug_logger()

2. ADD LOGGING TO CLASS CONSTRUCTORS:
   
   def __init__(self):
       self.logger = get_debug_logger()
       self.logger.info("ClassName initialized")

3. DECORATE METHODS WITH DEBUG DECORATORS:
   
   @debug_method()          # For general methods
   def some_method(self):
       pass
   
   @debug_ui_method()       # For UI-related methods
   def ui_method(self):
       pass

4. ADD MANUAL LOGGING WHERE NEEDED:
   
   # Information logging
   self.logger.info("Starting operation X")
   
   # Debug details
   self.logger.debug(f"Processing {len(items)} items")
   
   # Trace level (very detailed)
   self.logger.trace(f"Item details: {item}")
   
   # Warning for potential issues
   self.logger.warning("Potential issue detected")
   
   # Error logging
   self.logger.error("Operation failed")
   
   # Exception logging (with traceback)
   try:
       risky_operation()
   except Exception as e:
       self.logger.log_exception(e, "risky operation context")
       raise

5. LOG FILE OPERATIONS:
   
   self.logger.log_file_operation("read", file_path, success=True, 
                                 details="1000 lines processed")

6. LOG UI EVENTS:
   
   self.logger.log_ui_event("button_click", "open_file_button")
   self.logger.log_ui_event("dialog_open", "file_dialog", {"type": "adif"})

7. LOG PERFORMANCE:
   
   start_time = time.time()
   # ... operation ...
   duration = time.time() - start_time
   self.logger.log_performance("operation_name", duration, {"items": count})

================================================================================
QUICK START CHECKLIST:
================================================================================

For each existing file you want to debug:

□ Add debug imports at the top
□ Add logger to __init__ methods
□ Add @debug_method() to key methods
□ Add @debug_ui_method() to UI methods
□ Replace print() statements with logger calls
□ Add try/except blocks with proper logging
□ Add file operation logging
□ Add UI event logging where relevant

================================================================================
COMMAND LINE OPTIONS:
================================================================================

Run the application with debug options:

python debug_main.py                    # Normal mode
python debug_main.py --debug            # Debug mode
python debug_main.py --debug --verbose  # Full debug mode
python debug_main.py --performance      # Performance monitoring

Environment variables:
export UBN_DEBUG=1         # Enable debug mode
export UBN_VERBOSE=1       # Enable verbose mode
export UBN_PERFORMANCE=1   # Enable performance monitoring

================================================================================
DEBUG SHORTCUTS (when running debug_main.py):
================================================================================

Ctrl+Shift+P  - Show performance report
Ctrl+Shift+M  - Show method call report
Ctrl+Shift+D  - Toggle debug level

================================================================================
LOG FILES:
================================================================================

logs/ubn_checker_debug.log   - Main debug log (rotated)
logs/ubn_checker_errors.log  - Error-only log (rotated)

================================================================================
"""
    print(guide)

# ================================================================================
# TEMPLATE CODE SNIPPETS
# ================================================================================

def get_template_imports():
    """Return template import statements"""
    return '''# Debug imports (add to existing imports)
from debug_config import get_debug_logger, debug_method, debug_ui_method

# Initialize logger
logger = get_debug_logger()'''

def get_template_class_init():
    """Return template class initialization"""
    return '''def __init__(self):
    # ... existing initialization ...
    
    # Add debug logging
    self.logger = get_debug_logger()
    self.logger.info(f"{self.__class__.__name__} initialized")'''

def get_template_method_decorator():
    """Return template method with decorator"""
    return '''@debug_method()
def method_name(self, param1, param2):
    """Method with debug support"""
    self.logger.debug(f"Method called with: param1={param1}, param2={param2}")
    
    try:
        # ... existing method logic ...
        result = some_operation()
        
        self.logger.info("Operation completed successfully")
        return result
        
    except Exception as e:
        self.logger.log_exception(e, "method_name operation")
        raise'''

def get_template_file_operation():
    """Return template file operation with logging"""
    return '''def read_file(self, file_path):
    """Read file with debug logging"""
    self.logger.info(f"Reading file: {file_path}")
    
    try:
        # Check file exists
        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}")
            self.logger.log_file_operation("read", file_path, False, "File not found")
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Log file info
        file_size = os.path.getsize(file_path)
        self.logger.debug(f"File size: {file_size} bytes")
        
        # Read file
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        self.logger.log_file_operation("read", file_path, True, f"Read {len(content)} characters")
        self.logger.info("File read successfully")
        return content
        
    except Exception as e:
        self.logger.log_exception(e, f"reading file {file_path}")
        self.logger.log_file_operation("read", file_path, False, f"Error: {str(e)}")
        raise'''

if __name__ == "__main__":
    # Print the integration guide
    print_integration_guide()
    
    # Demonstrate the debug classes
    print("\n" + "="*60)
    print("DEMONSTRATION OF DEBUG INTEGRATION")
    print("="*60)
    
    # Configure debug for demonstration
    from debug_config import enable_full_debug
    enable_full_debug()
    
    # Create instances and run some operations
    logger.info("Starting debug integration demonstration")
    
    # Test UBN Reader
    ubn_reader = DebugEnhancedUbnReader()
    
    # Test ADIF Reader (will fail, but demonstrates error handling)
    try:
        adif_reader = DebugEnhancedAdifReader("/nonexistent/file.adi")
    except FileNotFoundError:
        logger.info("Demonstrated error handling for missing file")
    
    # Test Main Window
    main_window = DebugEnhancedMainWindow()
    main_window.open_adif_file()
    main_window.open_ubn_file()
    
    # Generate and display reports
    perf_report = logger.get_performance_report()
    method_report = logger.get_method_call_report()
    
    print("\n" + "="*60)
    print("PERFORMANCE REPORT")
    print("="*60)
    print(perf_report)
    
    print("\n" + "="*60)
    print("METHOD CALL REPORT")
    print("="*60)
    print(method_report)
    
    logger.info("Debug integration demonstration completed")
