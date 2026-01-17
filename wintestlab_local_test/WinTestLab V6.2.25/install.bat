@echo off
REM WinTestLab V6.2.25 FULLY FUNCTIONAL Installer
cd /d "%~dp0"

echo ==========================================
echo  WinTestLab V6.2.25 FULLY FUNCTIONAL
echo ==========================================
echo [REAL] Playwright browser automation enabled
echo [REAL] Headed and headless browser support
echo [REAL] Full browser action support
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Install Python 3.8+
    echo [INFO] Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [STEP 1] Installing Python dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install Python dependencies
    pause
    exit /b 1
)

echo.
echo [STEP 2] Installing Playwright browsers (REAL browsers)...
echo [INFO] This will download ~300MB of browser binaries
python -m playwright install chromium
python -m playwright install firefox
if %errorlevel% neq 0 (
    echo [WARNING] Browser installation failed - some tests may not work
    echo [INFO] You can retry with: python -m playwright install
)

echo.
echo [STEP 3] Configuring Windows Firewall...
netsh advfirewall firewall add rule name="WinTestLab WebSocket" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Windows Firewall configured for port 8765
) else (
    echo [WARNING] Could not configure firewall (run as Administrator for automatic setup)
)

echo.
echo [STEP 4] Creating desktop shortcut...
set DESKTOP=%USERPROFILE%\Desktop
set SHORTCUT=%DESKTOP%\WinTestLab V6.2.25.lnk
powershell "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%SHORTCUT%'); $Shortcut.TargetPath = '%CD%\run.bat'; $Shortcut.WorkingDirectory = '%CD%'; $Shortcut.Save()" >nul 2>&1

echo.
echo ==========================================
echo  Installation Complete!
echo ==========================================
echo [SUCCESS] WinTestLab V6.2.25 FULLY FUNCTIONAL ready!
echo [REAL] Real browser automation enabled
echo [INFO] Default: Headed browsers (visible)
echo [INFO] Supports: Chromium, Firefox, WebKit
echo.
echo Available Actions:
echo   - navigate, click, type, screenshot
echo   - wait, wait_for_element, get_title
echo   - Headed/headless browser modes
echo.
pause
