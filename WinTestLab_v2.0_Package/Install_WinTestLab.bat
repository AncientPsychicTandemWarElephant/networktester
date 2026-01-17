@echo off
echo ============================================
echo     WinTestLab v2.0 Installation
echo     (Remote Control Edition)
echo ============================================
echo.
echo NEW FEATURES:
echo - Fixed asyncio subprocess errors
echo - Automatic log syncing to Samba share
echo - Live configuration updates from Linux
echo - Remote control capabilities
echo.
pause

echo.
echo [1/4] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.9+ from python.org
    pause
    exit /b 1
)
python --version

echo.
echo [2/4] Installing Python dependencies...
cd WinTestLab
pip install -r requirements_simple_improved.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install Python dependencies
    pause
    exit /b 1
)

echo.
echo [3/4] Installing Playwright browsers...
python -m playwright install chromium
if %errorlevel% neq 0 (
    echo ERROR: Failed to install Playwright browsers
    echo Try running: python -m playwright install
    pause
    exit /b 1
)

echo.
echo [4/4] Creating required directories...
mkdir screenshots 2>nul
echo Screenshots directory created

echo.
echo ============================================
echo     Installation Complete!
echo ============================================
echo.
echo To run WinTestLab v2.0, use: Run_WinTestLab.bat
echo.
echo IMPORTANT v2.0 Changes:
echo - Uses ProactorEventLoop (fixes asyncio errors)
echo - Logs auto-sync to \\10.0.0.26\SharedFolder\WinTestLab\Logs\
echo - Remote control from Linux available
echo.
pause