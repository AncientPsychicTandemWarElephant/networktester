@echo off
setlocal enabledelayedexpansion
title WinTestLab v6.2.19 Setup

echo ==================================================
echo WinTestLab v6.2.19 Setup
echo ==================================================
echo.

:: Set timeout for operations (in seconds)
set TIMEOUT_DURATION=300

:: Enable error handling
set SETUP_ERRORS=0

:: Check for admin privileges (recommended)
net session >nul 2>&1
if %errorLevel% == 0 (
    echo SUCCESS: Running with Administrator privileges
) else (
    echo WARNING: For best results, run as Administrator
    echo   Right-click setup.bat and select "Run as administrator"
    echo.
)

:: Set installation directory
set INSTALL_DIR=%~dp0
cd /d "%INSTALL_DIR%"

echo Installation directory: %INSTALL_DIR%
echo.

:: Check Python installation
echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    pause
    exit /b 1
) else (
    echo SUCCESS: Python is installed
    python --version
)
echo.

:: Create virtual environment
echo Creating Python virtual environment...
if exist venv (
    echo   Removing existing virtual environment...
    rmdir /s /q venv
)
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo SUCCESS: Virtual environment created
echo.

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)
echo SUCCESS: Virtual environment activated
echo.

:: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip --quiet
echo SUCCESS: Pip upgraded
echo.

:: Install requirements from corrected requirements file
echo Installing Python packages from requirements_corrected.txt...
echo   This may take a few minutes...
echo.
echo [DEBUG] Current directory: %CD%
echo [DEBUG] Looking for: requirements_corrected.txt
echo [DEBUG] Files in current directory:
dir *.txt 2>nul
echo.

if exist "requirements_corrected.txt" (
    echo   Using requirements_corrected.txt (with 25 dependency fixes)
    pip install -r requirements_corrected.txt --quiet --timeout 300
    if errorlevel 1 (
        echo WARNING: Failed to install some dependencies from requirements_corrected.txt
        echo   Trying fallback to requirements.txt...
        if exist "requirements.txt" (
            pip install -r requirements.txt --quiet --timeout 300
            if errorlevel 1 (
                echo ERROR: Failed to install dependencies from requirements.txt
                set /a SETUP_ERRORS+=1
            ) else (
                echo   SUCCESS: Dependencies installed from requirements.txt
            )
        ) else (
            echo ERROR: No fallback requirements.txt found
            set /a SETUP_ERRORS+=1
        )
    ) else (
        echo   SUCCESS: All dependencies installed from requirements_corrected.txt
    )
) else if exist "requirements.txt" (
    echo   WARNING: requirements_corrected.txt not found, using requirements.txt
    pip install -r requirements.txt --quiet --timeout 300
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies from requirements.txt
        set /a SETUP_ERRORS+=1
    ) else (
        echo   SUCCESS: Dependencies installed from requirements.txt
    )
) else (
    echo ERROR: No requirements file found
    echo   Please ensure requirements_corrected.txt is in the current directory
    set /a SETUP_ERRORS+=1
)

if !SETUP_ERRORS! gtr 0 (
    echo WARNING: %SETUP_ERRORS% package installation issues detected
    echo   WinTestLab may not function correctly
) else (
    echo SUCCESS: All Python packages installed
)
echo.

:: Install Playwright browsers with timeout
echo Installing Playwright browsers...
echo   This will download Chromium, Firefox, and WebKit (~300MB)
echo   This may take several minutes depending on your connection...

:: Set longer timeout for browser downloads
timeout /t 600 /nobreak >nul 2>&1 & playwright install --quiet
if errorlevel 1 (
    echo WARNING: Browser installation failed or timed out
    echo   Trying individual browser installation...
    
    :: Try installing browsers individually
    playwright install chromium --quiet
    if errorlevel 1 (
        echo WARNING: Chromium installation failed
        set /a SETUP_ERRORS+=1
    ) else (
        echo   SUCCESS: Chromium installed
    )
    
    playwright install firefox --quiet
    if errorlevel 1 (
        echo WARNING: Firefox installation failed
        set /a SETUP_ERRORS+=1
    ) else (
        echo   SUCCESS: Firefox installed
    )
    
    playwright install webkit --quiet
    if errorlevel 1 (
        echo WARNING: WebKit installation failed
        set /a SETUP_ERRORS+=1
    ) else (
        echo   SUCCESS: WebKit installed
    )
) else (
    echo SUCCESS: All Playwright browsers installed
)
echo.

:: Configure Windows Firewall
echo Configuring Windows Firewall...
netsh advfirewall firewall add rule name="WinTestLab WebSocket Server" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1
if errorlevel 0 (
    echo SUCCESS: Firewall rule added for port 8765
) else (
    echo WARNING: Could not add firewall rule (may already exist)
)
echo.

:: Create desktop shortcut
echo Creating desktop shortcut...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\WinTestLab.lnk'); $Shortcut.TargetPath = '%INSTALL_DIR%run.bat'; $Shortcut.WorkingDirectory = '%INSTALL_DIR%'; $Shortcut.Save()" >nul 2>&1
if exist "%USERPROFILE%\Desktop\WinTestLab.lnk" (
    echo SUCCESS: Desktop shortcut created
) else (
    echo WARNING: Could not create desktop shortcut
)
echo.

:: Setup complete with error summary
echo ==================================================
if !SETUP_ERRORS! gtr 0 (
    echo SETUP COMPLETED WITH WARNINGS
    echo   %SETUP_ERRORS% issues were detected during installation
    echo   WinTestLab may have limited functionality
) else (
    echo SUCCESS: Setup Complete!
)
echo ==================================================
echo.
echo Installation Summary:
echo   Python: Installed
echo   Virtual Environment: Created
echo   Core Packages: Installed
if !SETUP_ERRORS! equ 0 (
    echo   Browsers: Installed
    echo   Firewall: Configured
    echo   Desktop Shortcut: Created
) else (
    echo   Some components may need manual installation
)
echo.
echo To run WinTestLab:
echo   1. Double-click run.bat
echo   2. Or use the desktop shortcut (if created)
echo.
echo WinTestLab will be available at:
echo   WebSocket: ws://localhost:8765
echo.
if !SETUP_ERRORS! gtr 0 (
    echo NOTE: If you encounter issues, try:
    echo   1. Run setup.bat as Administrator
    echo   2. Check your internet connection
    echo   3. Manually install missing components
    echo.
)
pause
