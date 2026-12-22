# UBN Checker

A tool for analyzing UBN (Unique, Bad, NIL) files from amateur radio contests and cross-referencing them with ADIF log files.

![UBN Checker](https://img.shields.io/badge/UBN%20Checker-v0.2.0-blue)
![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

![UBN Checker summary: score, error rate, errors by type, key findings and error rate per operator](docs/images/summary.png)

## What is UBN?

In amateur radio contesting, UBN stands for:
- **U**nique: Contacts with callsigns that appear to be unique or miscopied
- **B**ad: Contacts with incorrect exchange information
- **N**IL: Contacts that were claimed but not found in the other station's log

Contest organizers provide UBN reports to help operators improve their accuracy. This tool helps analyze these reports and cross-reference them with your ADIF log files.

## Features

- **Cross-checking**: every error in the UBN report (Not in Log, Bad Call, Bad Exchange) is matched to the QSO in your ADIF log by call, band and time, so it is credited to the operator who made it
- **Accurate rates**: each operator's error rate is their errors ÷ their own QSOs, with dupes excluded, so the team rate matches the sponsor's summary
- **Operators**: ranked table with errors by type and the difference from the team rate
- **Bands**: heatmap of the error rate by operator and band, plus the detailed numbers
- **Errors**: every error with its operator, band and time, with filters and search
- **Lost multipliers**: which errors cost multipliers, and who made them
- **Timeline**: error rate in 3-hour blocks over the contest
- **Run vs Inband**: QSOs by station, for multi-op logs that record it
- **Insights**: key findings and suggestions per operator (main error type, weakest band, how calls were busted). They come from fixed rules that compare each operator with the team, not from AI
- **Exports**: PDF report, Excel workbook and CSV
- **Light and dark theme**: follows Windows, or choose one in View → Theme

## Screenshots

The screenshots and the sample report use made-up data: station N0CALL, operators ALFA to FOXTROT and generated calls.

**Bands**: error rate by operator and band, here in the dark theme.

![Bands tab in the dark theme: heatmap of the error rate by operator and band](docs/images/bands-dark.png)

**Insights**: key findings and suggestions per operator.

![Insights tab: key findings and per-operator suggestions](docs/images/insights.png)

**PDF report**: first page of the [sample report](docs/sample-report.pdf).

<img src="docs/images/pdf-report.png" alt="First page of the PDF report: score, error rate, key findings and errors by type" width="600">

## Download

Windows users can download `UBN-Checker-<version>-windows.zip` from the [Releases](https://github.com/lw5hr/py-ubn/releases) page. Extract the zip and run `UBN-Checker.exe` inside the `UBN-Checker` folder; keep the `_internal` folder next to it. It runs without installing Python.

## Requirements

- Python 3.8 or higher
- PyQt6 (for the GUI)
- Additional dependencies listed in `requirements.txt`

## Installation

1. Clone the repository:
   ```
   git clone https://github.com/lw5hr/py-ubn.git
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

# Run the test files script (sample files, or your own)
python test_files.py
python test_files.py path/to/log.adi path/to/ubn-report.txt
```

## Usage Guide

1. **Start the application** (the exe, or one of the methods above).
2. **Load your ADIF log**: File → Open ADIF… (Ctrl+O), or drop the file on the window.
3. **Load the UBN report**: File → Open UBN… (Ctrl+U), or drop the `.txt` file on the window.
4. **Review the results** in the tabs:
   - **Summary**: score, error rate, errors by type, key findings and the error rate per operator
   - **Operators**: ranked operator table
   - **Bands**: error rate heatmap by operator and band
   - **Errors**: every error, with filters by operator, type and band
   - **Lost Mults**: multipliers lost because of errors
   - **Run vs Inband**: shown only when the log records the station
   - **Timeline**: error rate over the contest
   - **Insights**: findings and per-operator suggestions
5. **Export** a PDF report (Ctrl+P), or an Excel or CSV file from "More exports".

## Troubleshooting

### ModuleNotFoundError: No module named 'app'

If you encounter this error, it means you're trying to run the application from the wrong directory. Make sure you're in the `ubn_checker` directory and using the module notation (`python -m app.main`).

### ImportError: attempted relative import beyond top-level package

This error occurs when trying to run a script directly that uses relative imports. The solution is to run the application as a module from the correct directory, as described above.

## Building an Executable

Build the app with PyInstaller from a clean virtual environment that has only the app's dependencies. If PySide6 or PyQt5 are installed in the same environment, PyInstaller can bundle their Qt DLLs instead of PyQt6's and the exe fails to start.

PyInstaller is installed from source so that its bootloader is compiled on your machine. The stock bootloader is the same in every PyInstaller app, malware included, and antivirus programs (McAfee among them) quarantined the exe built with it. This needs a C compiler: Visual Studio Build Tools with the "Desktop development with C++" workload.

```
# From the project root directory (Windows, PowerShell)
python -m venv .venv-build
$env:PYINSTALLER_COMPILE_BOOTLOADER = "1"
.venv-build\Scripts\pip install -r requirements-build.txt
.venv-build\Scripts\python -m PyInstaller --noconfirm main.spec
```

The app is created as a folder, `dist/UBN-Checker/`, with `UBN-Checker.exe` and an `_internal` folder. Zip that folder to publish it. A single-file exe is not used: it unpacks itself to a temp folder at every start, which antivirus programs also flag. The version shown in its file properties comes from `version_info.txt`; keep it in step with `ubn_checker/app/version.py`.

### Updating the screenshots

`python tools/make_readme_images.py` regenerates the images in `docs/images/` and `docs/sample-report.pdf` from made-up data (fixed random seed). The PDF preview image needs PyMuPDF (`pip install pymupdf`).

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
