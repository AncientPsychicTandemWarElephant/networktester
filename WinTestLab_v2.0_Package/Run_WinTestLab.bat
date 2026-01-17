@echo off
echo ============================================
echo     Starting WinTestLab v2.0
echo     (Remote Control Edition)
echo ============================================
echo.
echo Features:
echo - ProactorEventLoop for Windows asyncio support
echo - Automatic log syncing to Samba share
echo - Live configuration updates
echo - Browser viewport: 1920x1080
echo.
echo Starting application...
echo.

cd WinTestLab
python wintestlab_v2.py

if %errorlevel% neq 0 (
    echo.
    echo ERROR: WinTestLab exited with an error
    echo.
    echo Check the logs at:
    echo - Local: WinTestLab\wintestlab.log
    echo - Samba: \\10.0.0.26\SharedFolder\WinTestLab\Logs\
    echo.
    echo Common fixes:
    echo 1. Run Install_WinTestLab.bat first
    echo 2. Check Python version: python --version
    echo 3. Reinstall Playwright: python -m playwright install
    echo.
    pause
)