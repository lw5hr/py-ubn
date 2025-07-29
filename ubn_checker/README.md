# UBN Checker

A tool for analyzing UBN (Unique, Bad, NIL) files from amateur radio contests.

## Installation

1. Clone the repository
2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Application

The UBN Checker application must be run from the `ubn_checker` directory using the module notation:

```
cd C:\Users\lw5hr\proyects\Ubn\migration\ubn_checker
python -m app.main
```

**Important:** Do not run the application directly from the `app` directory, as this will result in import errors.

### Alternative: Using the Test Scripts

You can also run the application using the test scripts provided:

```
cd C:\Users\lw5hr\proyects\Ubn\migration\ubn_checker
python test_ui.py
```

Or to load sample files automatically:

```
cd C:\Users\lw5hr\proyects\Ubn\migration\ubn_checker
python test_files.py
```

## Troubleshooting

### ModuleNotFoundError: No module named 'app'

If you encounter this error, it means you're trying to run the application from the wrong directory. Make sure you're in the `ubn_checker` directory and using the module notation (`python -m app.main`).

### ImportError: attempted relative import beyond top-level package

This error occurs when trying to run a script directly that uses relative imports. The solution is to run the application as a module from the correct directory, as described above.

## Features

- Load and analyze ADIF files containing QSO data
- Load and analyze UBN files containing error reports
- Cross-check QSO data with error reports
- Display statistics and visualizations of errors by operator
- Display QSO distribution by operator

## License

© 2025 LW5HR
