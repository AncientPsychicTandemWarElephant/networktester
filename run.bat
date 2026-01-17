@echo off
setlocal enabledelayedexpansion
title WinTestLab v6.2.19

echo ==================================================
echo Starting WinTestLab v6.2.19
echo ==================================================
echo.

:: Set working directory and verify location
cd /d "%~dp0"
echo Working directory: %CD%
echo.

:: Verify batch file integrity
if not exist "%~f0" (
    echo ERROR: Cannot locate this batch file
    pause
    exit /b 1
)

:: Check if virtual environment exists
if not exist venv (
    echo ERROR: Virtual environment not found!
    echo    Please run setup.bat first
    pause
    exit /b 1
)

:: Activate virtual environment
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

:: Check which main file to run (fix nested IF syntax and correct paths)
if exist "main.py" (
    echo Starting WinTestLab with main.py...
    python main.py
    goto :check_result
)

if exist "simple_main_fixed.py" (
    echo Starting WinTestLab with simple_main_fixed.py...
    python simple_main_fixed.py
    goto :check_result
)

if exist "simple_main.py" (
    echo Starting WinTestLab with simple_main.py...
    python simple_main.py
    goto :check_result
)

echo ERROR: No main application file found!
echo    Expected: main.py, simple_main_fixed.py, or simple_main.py
echo    Current directory: %CD%
dir *.py | findstr "main"
pause
exit /b 1

:check_result
if errorlevel 1 (
    echo.
    echo ERROR: WinTestLab exited with an error (code %errorlevel%)
    echo Check the output above for error details.
    pause
    exit /b %errorlevel%
)

:: If we get here, the application has exited
echo.
echo WinTestLab has stopped.
pause
