@echo off
REM UBN Checker Debug Launcher for Windows
REM This script provides easy access to different debug modes

setlocal enabledelayedexpansion

echo.
echo ========================================
echo UBN Checker Debug Launcher
echo ========================================
echo.

if "%1"=="" goto :show_menu
if "%1"=="help" goto :show_help
if "%1"=="--help" goto :show_help
if "%1"=="-h" goto :show_help

REM Direct mode selection
if "%1"=="normal" goto :run_normal
if "%1"=="debug" goto :run_debug
if "%1"=="dev" goto :run_development
if "%1"=="development" goto :run_development
if "%1"=="test" goto :run_testing
if "%1"=="testing" goto :run_testing
if "%1"=="prod" goto :run_production
if "%1"=="production" goto :run_production
if "%1"=="perf" goto :run_performance
if "%1"=="performance" goto :run_performance
if "%1"=="trouble" goto :run_troubleshooting
if "%1"=="troubleshooting" goto :run_troubleshooting
if "%1"=="full" goto :run_full_debug

echo Invalid option: %1
goto :show_help

:show_menu
echo Select debug mode:
echo.
echo 1. Normal mode (minimal logging)
echo 2. Debug mode (standard debugging)
echo 3. Development mode (full debugging)
echo 4. Testing mode (moderate debugging)
echo 5. Production mode (production settings)
echo 6. Performance mode (performance focus)
echo 7. Troubleshooting mode (maximum debugging)
echo 8. Full debug with enhanced main
echo.
echo 9. Show debug profiles help
echo 0. Exit
echo.
set /p choice="Enter your choice (0-9): "

if "%choice%"=="1" goto :run_normal
if "%choice%"=="2" goto :run_debug
if "%choice%"=="3" goto :run_development
if "%choice%"=="4" goto :run_testing
if "%choice%"=="5" goto :run_production
if "%choice%"=="6" goto :run_performance
if "%choice%"=="7" goto :run_troubleshooting
if "%choice%"=="8" goto :run_full_debug
if "%choice%"=="9" goto :show_profiles_help
if "%choice%"=="0" goto :exit

echo Invalid choice. Please select 0-9.
pause
goto :show_menu

:run_normal
echo.
echo Starting UBN Checker in normal mode...
echo.
python app\main.py
goto :end

:run_debug
echo.
echo Starting UBN Checker in debug mode...
echo.
python app\main.py --debug
goto :end

:run_development
echo.
echo Starting UBN Checker in development mode...
echo.
python app\main.py --debug-profile development
goto :end

:run_testing
echo.
echo Starting UBN Checker in testing mode...
echo.
python app\main.py --debug-profile testing
goto :end

:run_production
echo.
echo Starting UBN Checker in production mode...
echo.
python app\main.py --debug-profile production
goto :end

:run_performance
echo.
echo Starting UBN Checker in performance mode...
echo.
python app\main.py --debug-profile performance
goto :end

:run_troubleshooting
echo.
echo Starting UBN Checker in troubleshooting mode...
echo.
python app\main.py --debug-profile troubleshooting
goto :end

:run_full_debug
echo.
echo Starting UBN Checker with enhanced debug main...
echo.
python debug_main.py --debug --verbose
goto :end

:show_profiles_help
echo.
echo ========================================
echo Debug Profiles Help
echo ========================================
echo.
python debug_profiles.py help
echo.
pause
goto :show_menu

:show_help
echo.
echo Usage: %0 [mode]
echo.
echo Available modes:
echo   normal          - Normal mode (minimal logging)
echo   debug           - Debug mode (standard debugging)
echo   dev             - Development mode (full debugging)
echo   test            - Testing mode (moderate debugging)
echo   prod            - Production mode (production settings)
echo   perf            - Performance mode (performance focus)
echo   trouble         - Troubleshooting mode (maximum debugging)
echo   full            - Full debug with enhanced main
echo.
echo   help            - Show this help
echo.
echo Examples:
echo   %0                    - Show interactive menu
echo   %0 debug              - Run in debug mode
echo   %0 dev                - Run in development mode
echo   %0 trouble            - Run in troubleshooting mode
echo.
goto :end

:exit
echo.
echo Goodbye!
goto :end

:end
echo.
if not "%1"=="" goto :no_pause
echo Press any key to continue...
pause >nul

:no_pause
endlocal
