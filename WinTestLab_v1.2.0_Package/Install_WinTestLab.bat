@echo off
echo ============================================
echo     WinTestLab v1.2.0 Installation
echo     (Viewport Fix Release)
echo ============================================
echo.
echo This will install WinTestLab and its dependencies.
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
echo [4/4] Verifying installation...
python setup_helper.py
if %errorlevel% neq 0 (
    echo WARNING: Setup verification reported issues
    echo You may need to fix them before running WinTestLab
)

echo.
echo ============================================
echo     Installation Complete!
echo ============================================
echo.
echo To run WinTestLab, use: Run_WinTestLab.bat
echo.
echo IMPORTANT: v1.2.0 fixes the viewport issue
echo - Browser now shows full 1920x1080 resolution
echo - No more "element outside viewport" errors
echo.
pause