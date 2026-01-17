@echo off
echo ============================================
echo     Starting WinTestLab v1.2.0
echo     (Viewport Fix Release)
echo ============================================
echo.
echo Viewport Fix Applied:
echo - Browser will show full 1920x1080 resolution
echo - All UI elements will be accessible
echo.
echo Starting application...
echo.

cd WinTestLab
python simple_main_fixed.py

if %errorlevel% neq 0 (
    echo.
    echo ERROR: WinTestLab exited with an error
    echo.
    echo Common fixes:
    echo 1. Run Install_WinTestLab.bat first
    echo 2. Check Python is installed: python --version
    echo 3. Reinstall Playwright: python -m playwright install
    echo.
    pause
)