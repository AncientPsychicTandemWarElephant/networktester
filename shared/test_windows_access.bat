@echo off
REM Windows batch file to test Samba share access
REM Run this from a Windows machine to test the shared folder setup

SET SERVER_IP=10.0.0.24
SET TIMESTAMP=%DATE:~-4%%DATE:~3,2%%DATE:~0,2%_%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%
SET TIMESTAMP=%TIMESTAMP: =0%

echo ========================================
echo WinTestLab Samba Share Access Test
echo ========================================
echo Server IP: %SERVER_IP%
echo Timestamp: %TIMESTAMP%
echo Computer: %COMPUTERNAME%
echo User: %USERNAME%
echo ========================================

REM Test 1: Map network drive
echo.
echo [Test 1] Mapping network drive...
net use Z: \\%SERVER_IP%\shared /persistent:no
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Could not map network drive
    goto :END
) else (
    echo SUCCESS: Network drive mapped to Z:
)

REM Test 2: Test write access
echo.
echo [Test 2] Testing write access...
echo Test from %COMPUTERNAME% at %DATE% %TIME% > Z:\test_write_%TIMESTAMP%.txt
if exist Z:\test_write_%TIMESTAMP%.txt (
    echo SUCCESS: Write test successful
    type Z:\test_write_%TIMESTAMP%.txt
    del Z:\test_write_%TIMESTAMP%.txt
) else (
    echo ERROR: Write test failed
)

REM Test 3: Test log directory access
echo.
echo [Test 3] Testing log directory access...
if exist Z:\wintestlab_logs\installation (
    echo SUCCESS: Log directories accessible
    dir Z:\wintestlab_logs\
) else (
    echo ERROR: Log directories not accessible
)

REM Test 4: Create sample installation log
echo.
echo [Test 4] Creating sample installation log...
set LOG_FILE=Z:\wintestlab_logs\installation\test_install_%TIMESTAMP%.log
echo ========================================= > "%LOG_FILE%"
echo WinTestLab Test Installation Log >> "%LOG_FILE%"
echo Started: %DATE% %TIME% >> "%LOG_FILE%"
echo Machine: %COMPUTERNAME% >> "%LOG_FILE%"
echo User: %USERNAME% >> "%LOG_FILE%"
echo ========================================= >> "%LOG_FILE%"
echo [%TIME%] Test log entry from Windows machine >> "%LOG_FILE%"
echo [%TIME%] Testing installer log functionality >> "%LOG_FILE%"
echo [%TIME%] Log creation completed successfully >> "%LOG_FILE%"

if exist "%LOG_FILE%" (
    echo SUCCESS: Installation log created
    echo Log file: %LOG_FILE%
    echo Content:
    type "%LOG_FILE%"
) else (
    echo ERROR: Could not create installation log
)

REM Test 5: Test direct log share access
echo.
echo [Test 5] Testing direct log share access...
net use Y: \\%SERVER_IP%\wintestlab_logs /persistent:no
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Could not map wintestlab_logs share directly
    echo This is expected if the share hasn't been configured yet
) else (
    echo SUCCESS: Direct log share access works
    dir Y:\
    net use Y: /delete
)

:END
echo.
echo ========================================
echo Test completed. Check results above.
echo ========================================
echo.
echo Network share paths for installer use:
echo   Main share: \\%SERVER_IP%\shared
echo   Log path: \\%SERVER_IP%\shared\wintestlab_logs\installation\
echo.
echo Unmapping network drive...
net use Z: /delete
echo.
pause