@echo off
REM WinTestLab V6.2.25 FULLY FUNCTIONAL Runner
cd /d "%~dp0"

echo ==========================================
echo  WinTestLab V6.2.25 FULLY FUNCTIONAL
echo ==========================================
echo [REAL] Browser automation with Playwright
echo [INFO] Headed browsers enabled by default
echo [INFO] All browser actions fully supported
echo.

python -c "import websockets, playwright" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Dependencies not installed. Run install.bat first.
    pause
    exit /b 1
)

echo [START] Launching FULLY FUNCTIONAL WinTestLab...
echo.
python main.py
echo.
echo [STOP] WinTestLab stopped
pause
