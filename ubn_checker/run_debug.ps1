#!/usr/bin/env pwsh

<#
.SYNOPSIS
    UBN Checker Debug Launcher for PowerShell
    
.DESCRIPTION
    This script provides easy access to different debug modes for the UBN Checker application.
    
.PARAMETER Mode
    The debug mode to use. Valid options:
    - normal: Normal mode (minimal logging)
    - debug: Debug mode (standard debugging)
    - dev/development: Development mode (full debugging)
    - test/testing: Testing mode (moderate debugging)
    - prod/production: Production mode (production settings)
    - perf/performance: Performance mode (performance focus)
    - trouble/troubleshooting: Troubleshooting mode (maximum debugging)
    - full: Full debug with enhanced main
    
.PARAMETER Interactive
    Show interactive menu instead of direct mode selection
    
.EXAMPLE
    .\run_debug.ps1
    Shows interactive menu
    
.EXAMPLE
    .\run_debug.ps1 -Mode debug
    Runs in debug mode
    
.EXAMPLE
    .\run_debug.ps1 -Mode dev
    Runs in development mode
#>

param(
    [ValidateSet("normal", "debug", "dev", "development", "test", "testing", 
                 "prod", "production", "perf", "performance", "trouble", 
                 "troubleshooting", "full", "help")]
    [string]$Mode,
    
    [switch]$Interactive
)

function Show-Banner {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "UBN Checker Debug Launcher" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
}

function Show-Menu {
    Write-Host "Select debug mode:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "1. Normal mode (minimal logging)" -ForegroundColor White
    Write-Host "2. Debug mode (standard debugging)" -ForegroundColor White
    Write-Host "3. Development mode (full debugging)" -ForegroundColor Green
    Write-Host "4. Testing mode (moderate debugging)" -ForegroundColor White
    Write-Host "5. Production mode (production settings)" -ForegroundColor White
    Write-Host "6. Performance mode (performance focus)" -ForegroundColor Magenta
    Write-Host "7. Troubleshooting mode (maximum debugging)" -ForegroundColor Red
    Write-Host "8. Full debug with enhanced main" -ForegroundColor Green
    Write-Host ""
    Write-Host "9. Show debug profiles help" -ForegroundColor Cyan
    Write-Host "0. Exit" -ForegroundColor Gray
    Write-Host ""
}

function Show-Help {
    Write-Host ""
    Write-Host "Usage: .\run_debug.ps1 [-Mode <mode>] [-Interactive]" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Available modes:" -ForegroundColor Cyan
    Write-Host "  normal          - Normal mode (minimal logging)" -ForegroundColor White
    Write-Host "  debug           - Debug mode (standard debugging)" -ForegroundColor White
    Write-Host "  dev             - Development mode (full debugging)" -ForegroundColor Green
    Write-Host "  test            - Testing mode (moderate debugging)" -ForegroundColor White
    Write-Host "  prod            - Production mode (production settings)" -ForegroundColor White
    Write-Host "  perf            - Performance mode (performance focus)" -ForegroundColor Magenta
    Write-Host "  trouble         - Troubleshooting mode (maximum debugging)" -ForegroundColor Red
    Write-Host "  full            - Full debug with enhanced main" -ForegroundColor Green
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Cyan
    Write-Host "  .\run_debug.ps1                    - Show interactive menu" -ForegroundColor Gray
    Write-Host "  .\run_debug.ps1 -Mode debug        - Run in debug mode" -ForegroundColor Gray
    Write-Host "  .\run_debug.ps1 -Mode dev          - Run in development mode" -ForegroundColor Gray
    Write-Host "  .\run_debug.ps1 -Mode trouble      - Run in troubleshooting mode" -ForegroundColor Gray
    Write-Host ""
}

function Start-UbnChecker {
    param([string]$DebugMode)
    
    $pythonArgs = @()
    $description = ""
    
    switch ($DebugMode.ToLower()) {
        "normal" {
            $pythonArgs = @("app\main.py")
            $description = "normal mode"
        }
        "debug" {
            $pythonArgs = @("app\main.py", "--debug")
            $description = "debug mode"
        }
        { $_ -in "dev", "development" } {
            $pythonArgs = @("app\main.py", "--debug-profile", "development")
            $description = "development mode"
        }
        { $_ -in "test", "testing" } {
            $pythonArgs = @("app\main.py", "--debug-profile", "testing")
            $description = "testing mode"
        }
        { $_ -in "prod", "production" } {
            $pythonArgs = @("app\main.py", "--debug-profile", "production")
            $description = "production mode"
        }
        { $_ -in "perf", "performance" } {
            $pythonArgs = @("app\main.py", "--debug-profile", "performance")
            $description = "performance mode"
        }
        { $_ -in "trouble", "troubleshooting" } {
            $pythonArgs = @("app\main.py", "--debug-profile", "troubleshooting")
            $description = "troubleshooting mode"
        }
        "full" {
            $pythonArgs = @("debug_main.py", "--debug", "--verbose")
            $description = "full debug with enhanced main"
        }
        default {
            Write-Error "Invalid mode: $DebugMode"
            return
        }
    }
    
    Write-Host ""
    Write-Host "Starting UBN Checker in $description..." -ForegroundColor Green
    
    if ($description -like "*debug*" -or $description -like "*troubleshooting*") {
        Write-Host "Debug logs will be saved to: logs\" -ForegroundColor Cyan
    }
    
    Write-Host ""
    
    try {
        & python @pythonArgs
    }
    catch {
        Write-Error "Failed to start UBN Checker: $_"
        Write-Host "Make sure Python is installed and in your PATH" -ForegroundColor Yellow
        Write-Host "Make sure you're in the correct directory" -ForegroundColor Yellow
    }
}

function Show-ProfilesHelp {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Debug Profiles Help" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    try {
        & python debug_profiles.py help
    }
    catch {
        Write-Error "Failed to show profiles help: $_"
    }
    
    Write-Host ""
}

# Main script logic
Show-Banner

if ($Mode -eq "help") {
    Show-Help
    return
}

if ($Mode -and -not $Interactive) {
    # Direct mode selection
    Start-UbnChecker -DebugMode $Mode
}
else {
    # Interactive mode
    do {
        Show-Menu
        $choice = Read-Host "Enter your choice (0-9)"
        
        switch ($choice) {
            "1" { Start-UbnChecker -DebugMode "normal"; break }
            "2" { Start-UbnChecker -DebugMode "debug"; break }
            "3" { Start-UbnChecker -DebugMode "development"; break }
            "4" { Start-UbnChecker -DebugMode "testing"; break }
            "5" { Start-UbnChecker -DebugMode "production"; break }
            "6" { Start-UbnChecker -DebugMode "performance"; break }
            "7" { Start-UbnChecker -DebugMode "troubleshooting"; break }
            "8" { Start-UbnChecker -DebugMode "full"; break }
            "9" { 
                Show-ProfilesHelp
                Write-Host "Press any key to continue..." -ForegroundColor Gray
                $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
                continue
            }
            "0" { 
                Write-Host ""
                Write-Host "Goodbye!" -ForegroundColor Green
                break 
            }
            default {
                Write-Host "Invalid choice. Please select 0-9." -ForegroundColor Red
                Start-Sleep -Seconds 1
                continue
            }
        }
        break
    } while ($true)
}
