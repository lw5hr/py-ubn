# UBN Checker

A tool for analyzing UBN (Unique, Bad, NIL) files from amateur radio contests and cross-referencing them with ADIF log files.

![UBN Checker](https://img.shields.io/badge/UBN%20Checker-v0.0.1-blue)
![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

## What is UBN?

In amateur radio contesting, UBN stands for:
- **U**nique: Contacts with callsigns that appear to be unique or miscopied
- **B**ad: Contacts with incorrect exchange information
- **N**IL: Contacts that were claimed but not found in the other station's log

Contest organizers provide UBN reports to help operators improve their accuracy. This tool helps analyze these reports and cross-reference them with your ADIF log files.

## Features

- **UBN Analysis**: Load and analyze UBN files containing error reports
- **ADIF Integration**: Load and analyze ADIF files containing QSO data
- **Cross-Checking**: Cross-check QSO data with error reports
- **Operator Statistics**: Display statistics and visualizations of errors by operator
- **QSO Distribution**: Display QSO distribution by operator
- **Error Analysis**: Breakdown of different error types (NIL, Bad Exchange, Unique)
- **Visualization**: Charts and graphs to visualize error patterns
- **🆕 AI Error Analysis**: Intelligent error pattern recognition with actionable recommendations
  - Operator performance assessment with severity levels
  - Personalized improvement recommendations
  - Error pattern identification and risk factor analysis
  - Visual analytics dashboard

## Requirements

- Python 3.8 or higher
- PyQt6 (for the GUI)
- Additional dependencies listed in `requirements.txt`

## Installation

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/py-ubn.git
   cd py-ubn
   ```

2. Create a virtual environment (recommended):
   ```
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Application

The UBN Checker application must be run from the `ubn_checker` directory using the module notation:

```
# Navigate to the ubn_checker directory
cd ubn_checker

# Run the application
python -m app.main
```

**Important:** Do not run the application directly from the `app` directory, as this will result in import errors.

### Command-line Options

- `--debug`: Enables debug mode with detailed logging
- `--performance`: Enables performance monitoring (must be used with `--debug`)

### Alternative: Using the Test Scripts

You can also run the application using the test scripts provided:

```
# Navigate to the ubn_checker directory
cd ubn_checker

# Run the test UI script
python test_ui.py
```

Or to load sample files automatically:

```
# Navigate to the ubn_checker directory
cd ubn_checker

# Run the test files script
python test_files.py
```

## Usage Guide

1. **Start the application** using one of the methods described above
2. **Load an ADIF file** using the "Open ADIF File" menu option (File → Open ADIF File)
3. **Load a UBN file** using the "Open UBN File" menu option (File → Open UBN File)
4. **View the results** in the various tabs:
   - **Summary** tab shows overall statistics from the UBN file
   - **Operator Stats** tab shows error breakdown by operator
   - **QSOs** tab shows individual QSO details from your log
   - **Visualization** tab shows charts and graphs
   - **🆕 AI Error Analysis** tab shows intelligent error analysis with recommendations

### AI Error Analysis Tab

The AI Error Analysis feature provides intelligent insights into operator performance:

- **Summary Dashboard**: Quick overview showing total operators, errors, and average error rate
- **Operator Analysis Table**: Detailed breakdown with:
  - Error counts and rates (color-coded by severity)
  - Dominant error type identification
  - Severity levels (Excellent, Good, Moderate, High, Critical)
  - Personalized recommendations for improvement
- **Error Distribution Chart**: Visual representation of error types across all operators

**Quick Start**: See [AI Quick Start Guide](docs/AI_QUICK_START.md) for details.
**Full Documentation**: See [AI Error Analysis Guide](docs/ai_error_analysis_guide.md) for comprehensive information.

## Troubleshooting

### ModuleNotFoundError: No module named 'app'

If you encounter this error, it means you're trying to run the application from the wrong directory. Make sure you're in the `ubn_checker` directory and using the module notation (`python -m app.main`).

### ImportError: attempted relative import beyond top-level package

This error occurs when trying to run a script directly that uses relative imports. The solution is to run the application as a module from the correct directory, as described above.

## Building an Executable

You can build a standalone executable using PyInstaller:

```
# From the project root directory
pyinstaller main.spec
```

The executable will be created in the `dist` directory.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

© 2025 LW5HR

## Acknowledgments

- Thanks to all amateur radio contest organizers who provide UBN reports
- PyQt6 for the GUI framework
- All the open-source libraries that made this project possible
