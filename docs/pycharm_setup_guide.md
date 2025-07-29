# PyCharm Setup Guide for UBN Checker Migration

This guide explains how to set up PyCharm with the provided requirements.txt file to begin the migration of the UBN Checker application from Java to Python.

## Prerequisites

- [PyCharm](https://www.jetbrains.com/pycharm/download/) installed (Professional Edition recommended for full UI designer support)
- [Python 3.10+](https://www.python.org/downloads/) installed

## Setting Up a New Project in PyCharm

1. Open PyCharm
2. Select **File → New Project**
3. Configure the project:
   - **Location**: Choose a directory for your new Python project (e.g., `C:\Users\lw5hr\proyects\UbnPython`)
   - **Python Interpreter**: Select "New environment using Virtualenv"
   - **Base interpreter**: Choose Python 3.10+ from the dropdown
   - **Location**: Leave as default (within the project directory)
4. Click **Create**

## Installing Dependencies from requirements.txt

### Method 1: Using PyCharm's UI

1. Copy the `requirements.txt` file to your new project directory
2. In PyCharm, go to **File → Settings → Project → Python Interpreter**
3. Click the **+** button to add new packages
4. Click the **Requirements** tab at the top of the dialog
5. Click the folder icon and navigate to your `requirements.txt` file
6. Click **OK** to install all packages

### Method 2: Using Terminal in PyCharm

1. Copy the `requirements.txt` file to your new project directory
2. In PyCharm, open the Terminal tool (View → Tool Windows → Terminal)
3. Make sure your virtual environment is activated (you should see the environment name in parentheses)
4. Run the following command:
   ```
   pip install -r requirements.txt
   ```

## Verifying Installation

To verify that all packages were installed correctly:

1. Open the Terminal in PyCharm
2. Run the following command:
   ```
   pip list
   ```
3. Check that all packages from requirements.txt are listed with their specified versions

## Creating the Project Structure

Create the following directory structure in your new project:

```
ubn_checker/
├── app/
│   ├── __init__.py
│   ├── main.py            # Application entry point
│   ├── controllers/       # UI controllers
│   │   └── __init__.py
│   ├── models/            # Data models
│   │   └── __init__.py
│   ├── utils/             # Utility classes
│   │   ├── __init__.py
│   │   ├── adif_reader.py # ADIF file parser
│   │   └── ubn_reader.py  # UBN file parser
│   └── views/             # UI definitions
│       └── __init__.py
├── resources/             # Static resources
└── tests/                 # Unit tests
    └── __init__.py
```

You can create this structure by:
1. Right-clicking on the project root → New → Directory
2. Creating each directory
3. Right-clicking on each directory → New → Python File
4. Creating `__init__.py` files in each directory

## Setting Up Qt Designer in PyCharm

1. Go to **File → Settings → Tools → External Tools**
2. Click **+** to add a new tool
3. Configure as follows:
   - **Name**: Qt Designer
   - **Program**: Path to Qt Designer executable (typically found in your virtual environment)
     - Windows: `<venv_path>\Lib\site-packages\qt6_applications\Qt\bin\designer.exe`
     - macOS: `<venv_path>/lib/python3.x/site-packages/qt6_applications/Qt/bin/Designer.app`
   - **Working Directory**: `$ProjectFileDir$`
4. Click **OK**

Now you can right-click on any directory and select **External Tools → Qt Designer** to open the Qt Designer tool.

## Next Steps

1. Review the [Python Migration Strategy](python_migration_strategy.md) document
2. Begin implementing the core data models as outlined in the strategy
3. Create the UI layouts using Qt Designer
4. Implement the file parsers and business logic
5. Test your implementation

## Troubleshooting

If you encounter any issues with package installation:

1. Try installing packages one by one to identify problematic dependencies
2. Check for version conflicts and update the requirements.txt file if needed
3. Ensure your Python version is compatible with all packages (Python 3.10+ recommended)
4. For PyQt6 issues, you may need to install additional system dependencies depending on your OS

## Additional Resources

- [PyQt6 Documentation](https://www.riverbankcomputing.com/static/Docs/PyQt6/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Matplotlib Documentation](https://matplotlib.org/stable/contents.html)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [PyInstaller Documentation](https://pyinstaller.org/en/stable/)
