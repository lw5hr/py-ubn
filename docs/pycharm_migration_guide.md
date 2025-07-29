# PyCharm Migration Guide for UBN Checker

This guide provides step-by-step instructions for migrating the UBN Checker application from Java to Python using PyCharm as your IDE.

## 1. Setting Up a New Python Project in PyCharm

### Install PyCharm

1. Download and install PyCharm from [JetBrains website](https://www.jetbrains.com/pycharm/download/)
   - Professional Edition is recommended for full UI designer support
   - Community Edition can be used but has limited UI design capabilities

### Create a New Project

1. Open PyCharm
2. Select "New Project"
3. Configure the project:
   - Location: Choose a directory for your new Python project
   - Python Interpreter: Create a new virtual environment (recommended)
   - Python version: Select Python 3.10+ 
4. Click "Create"

### Import Migration Strategy

1. Copy the `python_migration_strategy.md` file to your new project directory
2. In PyCharm, right-click on the project root and select "Refresh" to see the file

## 2. Setting Up Project Structure

Create the following directory structure in PyCharm:

1. Right-click on the project root → New → Directory
2. Create these directories:
   ```
   ubn_checker/
   ├── app/
   │   ├── controllers/
   │   ├── models/
   │   ├── utils/
   │   └── views/
   ├── resources/
   └── tests/
   ```

3. Create `__init__.py` files in each directory to make them proper Python packages:
   - Right-click on each directory → New → Python File
   - Name each file `__init__.py`

4. Create a main entry point:
   - Right-click on the `app` directory → New → Python File
   - Name it `main.py`

## 3. Installing Required Dependencies

### Using PyCharm's Package Manager

1. Go to File → Settings → Project → Python Interpreter
2. Click the "+" button to add new packages
3. Search for and install these essential packages:
   - `PyQt6` or `PySide6` (for UI)
   - `pandas` (for data processing)
   - `matplotlib` (for charts)
   - `sqlalchemy` (if database functionality is needed)
   - `pytest` (for testing)
   - `pyinstaller` (for packaging)

### Creating requirements.txt

1. Right-click on the project root → New → File
2. Name it `requirements.txt`
3. Add the following content:

```
PyQt6==6.5.0
pandas==2.0.0
matplotlib==3.7.1
sqlalchemy==2.0.0
pytest==7.3.1
pyinstaller==5.10.0
```

4. Install from requirements file:
   - Right-click on `requirements.txt` → "Install All Packages"

## 4. Implementing Core Data Models

### Create Model Classes

1. Navigate to the `app/models` directory
2. Create new Python files for each model:
   - `qso.py`
   - `ubn_result.py`
   - `operator_error_stats.py`

3. Example implementation for `qso.py`:

```python
# app/models/qso.py
from dataclasses import dataclass, field
from datetime import date, time
from typing import List, Dict, Optional

@dataclass
class Qso:
    call: str
    date: date
    time: time
    band: str
    mode: str
    operator: str
    exchange_tx: Optional[str] = None
    exchange_rx: Optional[str] = None
    frequency: Optional[str] = None
    rst_received: Optional[str] = None
    rst_sent: Optional[str] = None
    cq_zone: Optional[str] = None
    itu_zone: Optional[str] = None
    state: Optional[str] = None
    qth_locator: Optional[str] = None
    contest_id: Optional[str] = None
    worked_also: List["Qso"] = field(default_factory=list)
    
    def add_worked_also(self, qso: "Qso") -> None:
        self.worked_also.append(qso)
        
    def __str__(self) -> str:
        return f"{self.frequency},{self.mode},{self.date},{self.time},{self.call},{self.operator}"
```

## 5. Implementing File Parsers

### Create Parser Utilities

1. Navigate to the `app/utils` directory
2. Create new Python files:
   - `adif_reader.py`
   - `ubn_reader.py`
   - `adif_parser.py`

3. Example implementation for `adif_reader.py`:

```python
# app/utils/adif_reader.py
from typing import List
import os
from app.models.qso import Qso
from app.utils.adif_parser import AdifParser

class AdifReader:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.list = []
        
    def read(self) -> List[Qso]:
        parser = AdifParser()
        
        with open(self.file_path, 'r') as file:
            read_flag = False
            got_record = False
            record = ""
            
            for line in file:
                line = line.strip()
                
                if "<EOH>" in line.upper():
                    read_flag = True
                elif read_flag:
                    record += line
                    if "<EOR>" in line.upper():
                        got_record = True
                
                if got_record:
                    try:
                        qso = parser.parse_line(record.replace("\n", "\\n").upper())
                        if qso:
                            self.list.append(qso)
                            self._set_other_bands_if_exist(qso)
                    except Exception as e:
                        print(f"Error parsing record: {record}")
                        print(e)
                    finally:
                        record = ""
                        got_record = False
                        
        return self.list
    
    def _set_other_bands_if_exist(self, qso: Qso) -> None:
        for existing_qso in self.list:
            if existing_qso.band and qso.call.upper() == existing_qso.call.upper() and qso.band != existing_qso.band:
                existing_qso.add_worked_also(qso)
                qso.add_worked_also(existing_qso)
```

## 6. Implementing UI with PyQt6

### Using Qt Designer in PyCharm

1. Install Qt Designer (if not included with PyQt6):
   - On Windows: `pip install pyqt6-tools`
   - On macOS/Linux: Install via system package manager

2. Configure External Tools in PyCharm:
   - Go to File → Settings → Tools → External Tools
   - Click "+" to add a new tool
   - Name: "Qt Designer"
   - Program: Path to Qt Designer executable
     - Windows: `C:\path\to\venv\Lib\site-packages\qt6_applications\Qt\bin\designer.exe`
     - macOS: `/path/to/venv/lib/python3.x/site-packages/qt6_applications/Qt/bin/Designer.app`
   - Working Directory: `$ProjectFileDir$`
   - Click "OK"

3. Create UI Files:
   - Right-click on the `resources` directory → External Tools → Qt Designer
   - Design your UI similar to the existing JavaFX layout
   - Save as `main.ui` in the resources directory

4. Convert UI to Python:
   - Add another External Tool:
     - Name: "PyUIC"
     - Program: Path to Python interpreter
     - Arguments: `-m PyQt6.uic.pyuic $FileDir$/$FileName$ -o $ProjectFileDir$/app/views/$FileNameWithoutExtension$.py`
     - Working Directory: `$ProjectFileDir$`
   - Right-click on your `.ui` file → External Tools → PyUIC

### Implementing Main Window

Create `main_window.py` in the `app/controllers` directory:

```python
# app/controllers/main_window.py
import os
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QMessageBox
from PyQt6.QtCore import Qt
from app.views.main import Ui_MainWindow
from app.utils.adif_reader import AdifReader
from app.utils.ubn_reader import UbnReader

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Connect signals to slots
        self.ui.adiButton.clicked.connect(self.handle_browse_adi)
        self.ui.ubnButton.clicked.connect(self.handle_browse_ubn)
        self.ui.run.clicked.connect(self.handle_run)
        
        self.adif_file = None
        self.ubn_file = None
        
    def handle_browse_adi(self):
        current_path = os.getcwd()
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Open ADIF File", 
            current_path, 
            "ADIF Files (*.adi *.adif)"
        )
        
        if file_path:
            self.adif_file = file_path
            self.ui.adiField.setText(file_path)
            
    def handle_browse_ubn(self):
        current_path = os.getcwd()
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Open UBN File", 
            current_path, 
            "Text Files (*.txt)"
        )
        
        if file_path:
            self.ubn_file = file_path
            self.ui.ubnPathField.setText(file_path)
            
    def handle_run(self):
        try:
            # Validate files
            if not self.adif_file:
                self.show_error_alert("Missing ADIF File", "Please select an ADIF file before running.")
                return
                
            if not self.ubn_file:
                self.show_error_alert("Missing UBN File", "Please select a UBN file before running.")
                return
                
            # Check if files exist and are readable
            if not os.path.exists(self.adif_file) or not os.access(self.adif_file, os.R_OK):
                self.show_error_alert("Invalid ADIF File", "The selected ADIF file does not exist or cannot be read.")
                return
                
            if not os.path.exists(self.ubn_file) or not os.access(self.ubn_file, os.R_OK):
                self.show_error_alert("Invalid UBN File", "The selected UBN file does not exist or cannot be read.")
                return
                
            # Process files
            reader = AdifReader(self.adif_file)
            ubn_reader = UbnReader()
            ubn_result = ubn_reader.read_ubn_file(self.ubn_file, reader.read())
            
            # Update UI with results
            self.populate_error_percentage_by_op(ubn_result)
            self.populate_nil_bar_chart(ubn_result)
            self.populate_bad_exchange_bar_chart(ubn_result)
            self.populate_invalid_calls(ubn_result)
            self.populate_total_by_op_bar_chart(ubn_result)
            
        except Exception as e:
            self.show_error_alert("Error Processing Files", f"An error occurred while processing the files: {str(e)}")
            
    def show_error_alert(self, title, message):
        QMessageBox.critical(self, title, message)
        
    # Chart population methods would go here...
```

## 7. Implementing Charts with Matplotlib

### Creating Chart Widgets

1. Create a new file `chart_widgets.py` in the `app/views` directory:

```python
# app/views/chart_widgets.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure

class BarChartWidget(FigureCanvasQTAgg):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
    def update_chart(self, data, title):
        self.axes.clear()
        self.axes.bar(list(data.keys()), list(data.values()))
        self.axes.set_title(title)
        self.fig.tight_layout()
        self.draw()

class PieChartWidget(FigureCanvasQTAgg):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
    def update_chart(self, labels, values, title):
        self.axes.clear()
        self.axes.pie(values, labels=labels, autopct='%1.1f%%')
        self.axes.set_title(title)
        self.fig.tight_layout()
        self.draw()
```

2. Update the main window to use these chart widgets

## 8. Creating the Application Entry Point

Create the main entry point in `app/main.py`:

```python
# app/main.py
import sys
from PyQt6.QtWidgets import QApplication
from app.controllers.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```

## 9. Testing in PyCharm

### Setting Up Tests

1. Navigate to the `tests` directory
2. Create test files:
   - `test_adif_reader.py`
   - `test_ubn_reader.py`

3. Example test implementation:

```python
# tests/test_ubn_reader.py
import pytest
import os
from app.utils.ubn_reader import UbnReader
from app.utils.adif_reader import AdifReader
from app.models.qso import Qso
from datetime import date, time

class TestUbnReader:
    def test_read_ubn_file(self, tmp_path):
        # Create test files and data
        # Run tests
        pass
```

### Running Tests in PyCharm

1. Configure a pytest run configuration:
   - Go to Run → Edit Configurations
   - Click "+" and select "Python tests → pytest"
   - Name: "All Tests"
   - Target: "Script path" and select the `tests` directory
   - Click "OK"

2. Run tests:
   - Click the green "Run" button or press Shift+F10

## 10. Packaging the Application

### Using PyInstaller with PyCharm

1. Configure a PyInstaller run configuration:
   - Go to Run → Edit Configurations
   - Click "+" and select "Python"
   - Name: "PyInstaller"
   - Script path: Path to PyInstaller executable in your virtual environment
   - Parameters: `--onefile --windowed --add-data "resources/*:resources" app/main.py`
   - Working directory: Your project root
   - Click "OK"

2. Run the configuration to build the executable

## 11. PyCharm-Specific Features for Migration

### Code Inspection and Refactoring

- Use PyCharm's "Inspect Code" feature to identify potential issues
- Use "Find Usages" to track dependencies between components
- Use "Refactor" tools for renaming and restructuring

### Debugging

- Set breakpoints in your Python code
- Use the debugger to step through code execution
- Inspect variables and state during runtime

### Version Control Integration

- Use PyCharm's Git integration to track changes
- Compare your Python implementation with the original Java code

### Database Tools

- If using SQLAlchemy, use PyCharm's database tools to visualize and query the database
- Create database diagrams to help with migration

## 12. Incremental Migration Strategy

1. Start with core models and utilities
2. Implement file parsers next
3. Create basic UI without charts
4. Add chart functionality
5. Implement database functionality (if needed)
6. Add remaining features

## Conclusion

This guide provides a comprehensive approach to migrating the UBN Checker application from Java to Python using PyCharm. By following these steps, you can leverage PyCharm's powerful features to streamline the migration process and create a well-structured, maintainable Python application.

Remember that migration is an iterative process. Start with the core functionality and gradually add features, testing thoroughly at each step.