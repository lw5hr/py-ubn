# UBN Checker Debug System

A comprehensive debugging and logging system for the UBN Checker application that provides enhanced debugging capabilities, performance monitoring, and detailed logging.

## Quick Start

### 1. Basic Usage

Run the application with debug support:

```bash
# Normal mode (minimal logging)
python app/main.py

# Debug mode (enhanced logging)
python app/main.py --debug

# Full debug mode (maximum logging)
python app/main.py --debug --verbose

# Performance monitoring
python app/main.py --performance
```

### 2. Using Debug Profiles

Use pre-configured debug profiles for different scenarios:

```bash
# Development (full debugging)
python app/main.py --debug-profile development

# Testing (moderate debugging)
python app/main.py --debug-profile testing

# Production (minimal logging)
python app/main.py --debug-profile production

# Performance analysis
python app/main.py --debug-profile performance

# Troubleshooting issues
python app/main.py --debug-profile troubleshooting
```

### 3. Environment Variables

Set debug mode using environment variables:

```bash
# Windows
set UBN_DEBUG=1
set UBN_DEBUG_PROFILE=development
python app/main.py

# Linux/Mac
export UBN_DEBUG=1
export UBN_DEBUG_PROFILE=development
python app/main.py
```

## Files Overview

| File | Purpose |
|------|---------|
| `debug_config.py` | Core debug system implementation |
| `debug_profiles.py` | Pre-configured debug profiles |
| `debug_main.py` | Enhanced main entry point with full debug features |
| `debug_integration_guide.py` | Examples and integration guide |
| `README_debug.md` | This documentation |

## Features

### 🔍 Comprehensive Logging
- **Multiple log levels**: TRACE, DEBUG, INFO, WARNING, ERROR, CRITICAL
- **File rotation**: Automatic log file rotation with size limits
- **Separate error logs**: Dedicated error log file
- **Contextual logging**: Detailed context information in logs

### ⚡ Performance Monitoring
- **Method timing**: Automatic timing of decorated methods
- **Performance reports**: Detailed performance analysis
- **Memory monitoring**: Optional memory usage tracking
- **Threshold alerts**: Warnings for slow operations

### 🖥️ UI Debug Support
- **UI event logging**: Track user interactions
- **Widget state tracking**: Monitor UI component states
- **Slow UI detection**: Identify performance bottlenecks
- **Debug shortcuts**: Keyboard shortcuts for debug functions

### 📁 File Operation Tracking
- **File access logging**: Track all file operations
- **Error context**: Detailed error information for file issues
- **Operation success/failure**: Monitor file operation results

### 🎯 Flexible Configuration
- **Multiple profiles**: Pre-configured debug profiles
- **Environment-based**: Configure via environment variables
- **Runtime changes**: Modify debug settings at runtime
- **Granular control**: Fine-tune individual debug features

## Log Files

Debug logs are stored in the `logs/` directory:

```
logs/
├── ubn_checker_debug.log      # Main debug log (rotated)
├── ubn_checker_debug.log.1    # Previous log rotation
├── ubn_checker_errors.log     # Errors only (rotated)
└── ubn_checker_errors.log.1   # Previous error log
```

### Log Format

**Console format** (simple):
```
2025-07-29 10:30:15 - INFO - Application starting
```

**File format** (detailed):
```
2025-07-29 10:30:15,123 - UBNChecker - INFO - main.py:45 - main() - Application starting
```

## Debug Profiles

| Profile | Use Case | Features |
|---------|----------|----------|
| **development** | Active development | Full logging, all features enabled |
| **testing** | Testing phases | Moderate logging, performance monitoring |
| **production** | Production deployment | Minimal logging, errors/warnings only |
| **performance** | Performance analysis | Performance monitoring focus |
| **troubleshooting** | Issue investigation | Maximum debugging, trace level |

## Integration Guide

### Adding Debug to Existing Classes

1. **Import debug modules**:
```python
from debug_config import get_debug_logger, debug_method, debug_ui_method
```

2. **Initialize logger in class**:
```python
class MyClass:
    def __init__(self):
        self.logger = get_debug_logger()
        self.logger.info("MyClass initialized")
```

3. **Decorate methods**:
```python
@debug_method()
def my_method(self):
    self.logger.debug("Method called")
    # ... method implementation
```

4. **Add manual logging**:
```python
def process_file(self, file_path):
    self.logger.info(f"Processing file: {file_path}")
    
    try:
        # ... file processing
        self.logger.log_file_operation("read", file_path, True)
    except Exception as e:
        self.logger.log_exception(e, f"processing {file_path}")
        self.logger.log_file_operation("read", file_path, False, str(e))
        raise
```

### UI Method Debugging

For UI controllers, use the `@debug_ui_method()` decorator:

```python
@debug_ui_method()
def open_file_dialog(self):
    self.logger.log_ui_event("dialog_open", "file_dialog")
    
    try:
        # ... dialog logic
        self.logger.log_ui_event("file_selected", "file_dialog", {"path": file_path})
    except Exception as e:
        self.logger.log_ui_event("error", "file_dialog", {"error": str(e)})
        raise
```

## Debug Shortcuts

When running with full debug support (`debug_main.py`), these keyboard shortcuts are available:

| Shortcut | Action |
|----------|--------|
| `Ctrl+Shift+P` | Show performance report |
| `Ctrl+Shift+M` | Show method call report |
| `Ctrl+Shift+D` | Toggle debug level |

## Advanced Usage

### Custom Debug Configuration

```python
from debug_config import configure_debug, DebugConfig

# Custom configuration
configure_debug(
    log_level=DebugConfig.DEBUG,
    console_level=DebugConfig.INFO,
    file_level=DebugConfig.TRACE,
    verbose_mode=True,
    performance_mode=True,
    ui_debug_mode=False,
    file_debug_mode=True
)
```

### Temporary Debug Context

```python
from debug_config import DebugContext, DebugConfig

# Temporarily enable full debugging
with DebugContext(log_level=DebugConfig.TRACE, verbose_mode=True):
    # Code here runs with enhanced debugging
    some_complex_operation()
# Debug settings revert after the context
```

### Performance Analysis

```python
logger = get_debug_logger()

# Manual performance logging
start_time = time.time()
complex_operation()
duration = time.time() - start_time
logger.log_performance("complex_operation", duration, {"items": 1000})

# Get performance report
report = logger.get_performance_report()
print(report)
```

### Memory Monitoring

To enable memory monitoring, install `psutil`:

```bash
pip install psutil
```

Then memory usage will be logged periodically when using `debug_main.py`.

## Common Patterns

### Replace Print Statements

**Before**:
```python
print(f"Processing {len(items)} items")
print(f"Error: {e}")
```

**After**:
```python
logger.info(f"Processing {len(items)} items")
logger.error(f"Error: {e}")
```

### Enhanced Error Handling

**Before**:
```python
try:
    risky_operation()
except Exception as e:
    print(f"Error: {e}")
    raise
```

**After**:
```python
try:
    risky_operation()
except Exception as e:
    logger.log_exception(e, "risky operation")
    raise
```

### File Operations

**Before**:
```python
with open(file_path, 'r') as f:
    content = f.read()
```

**After**:
```python
try:
    logger.debug(f"Reading file: {file_path}")
    with open(file_path, 'r') as f:
        content = f.read()
    logger.log_file_operation("read", file_path, True, f"{len(content)} chars")
except Exception as e:
    logger.log_file_operation("read", file_path, False, str(e))
    logger.log_exception(e, f"reading {file_path}")
    raise
```

## Troubleshooting

### Debug System Not Working

1. **Check imports**: Ensure `debug_config.py` is in the correct location
2. **Check file permissions**: Ensure the `logs/` directory is writable
3. **Check Python path**: Verify the debug modules can be imported

### No Log Files Created

1. **Check directory permissions**: The application needs write access to create `logs/`
2. **Check disk space**: Ensure sufficient disk space for log files
3. **Check file paths**: Verify the working directory is correct

### Performance Issues

1. **Disable verbose mode**: Use production profile for better performance
2. **Reduce log level**: Use INFO or WARNING levels instead of DEBUG/TRACE
3. **Disable UI debugging**: Set `ui_debug_mode=False` for better UI performance

## Best Practices

1. **Use appropriate log levels**:
   - `TRACE`: Very detailed debugging information
   - `DEBUG`: Detailed debugging information
   - `INFO`: General information about program execution
   - `WARNING`: Warning messages for potential issues
   - `ERROR`: Error messages for failed operations
   - `CRITICAL`: Critical errors that may cause the program to abort

2. **Profile selection**:
   - Development: Use `development` profile for active coding
   - Testing: Use `testing` profile for QA testing
   - Production: Use `production` profile for live deployment
   - Issues: Use `troubleshooting` profile when investigating problems

3. **Performance considerations**:
   - Use `@debug_method()` sparingly on frequently called methods
   - Disable UI debugging in performance-critical applications
   - Use file-level debugging only when necessary

4. **Log message formatting**:
   - Be descriptive but concise
   - Include relevant context (file paths, user actions, data sizes)
   - Use consistent formatting across the application

## Examples

See `debug_integration_guide.py` for comprehensive examples of:
- Class integration patterns
- Method decoration examples
- File operation logging
- UI event logging
- Performance monitoring
- Error handling patterns

Run the examples:

```bash
python debug_integration_guide.py
```

This will demonstrate the debug system and show integration patterns for your specific use case.
