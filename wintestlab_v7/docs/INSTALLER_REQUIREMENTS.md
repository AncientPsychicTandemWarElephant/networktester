# WinTestLab v7 - Windows Installer Requirements

## 🎯 Critical Requirement: Shared Folder Logging

### Overview
The Windows installer MUST save installation logs directly to the shared network folder for easy access and troubleshooting from the development environment.

## 📁 Shared Folder Configuration

### Current Setup
- **Linux Share Path**: `/home/nicktrevean/shared/`
- **Windows Access**: `\\[SERVER_IP]\shared\` (when Samba is configured)
- **Permissions**: Read/Write for installer process

### Required Log Location
```
/home/nicktrevean/shared/wintestlab_logs/
├── installation/
│   ├── install_[TIMESTAMP].log      # Main installation log
│   ├── install_[TIMESTAMP]_error.log # Error-specific log
│   └── install_[TIMESTAMP]_debug.log # Verbose debug log
├── runtime/
│   └── [Runtime logs when app is running]
└── updates/
    └── [Update/patch logs]
```

## 📝 Installer Logging Implementation

### Windows Installer Script Template
```batch
@echo off
REM WinTestLab v7 Windows Installer
REM Logs directly to shared folder for easy access

SET VERSION=7.0.0
SET TIMESTAMP=%DATE:~-4%%DATE:~3,2%%DATE:~0,2%_%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%
SET TIMESTAMP=%TIMESTAMP: =0%

REM Network share configuration (update with actual server IP)
SET SERVER_IP=192.168.1.XXX
SET SHARE_PATH=\\%SERVER_IP%\shared
SET LOG_DIR=%SHARE_PATH%\wintestlab_logs\installation

REM Create log directory if it doesn't exist
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

REM Set log file paths
SET MAIN_LOG=%LOG_DIR%\install_%TIMESTAMP%.log
SET ERROR_LOG=%LOG_DIR%\install_%TIMESTAMP%_error.log
SET DEBUG_LOG=%LOG_DIR%\install_%TIMESTAMP%_debug.log

REM Start logging
echo ========================================= >> "%MAIN_LOG%"
echo WinTestLab v%VERSION% Installation Log >> "%MAIN_LOG%"
echo Started: %DATE% %TIME% >> "%MAIN_LOG%"
echo Machine: %COMPUTERNAME% >> "%MAIN_LOG%"
echo User: %USERNAME% >> "%MAIN_LOG%"
echo ========================================= >> "%MAIN_LOG%"

REM Installation steps with logging
:INSTALL_PREREQUISITES
echo [%TIME%] Installing prerequisites... >> "%MAIN_LOG%"
REM ... installation commands ...
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Prerequisites installation failed >> "%ERROR_LOG%"
    goto :ERROR_HANDLER
)

:INSTALL_MAIN
echo [%TIME%] Installing WinTestLab v7... >> "%MAIN_LOG%"
REM ... main installation ...

:COMPLETE
echo [%TIME%] Installation completed successfully >> "%MAIN_LOG%"
echo ========================================= >> "%MAIN_LOG%"
goto :END

:ERROR_HANDLER
echo [%TIME%] Installation failed with error code %ERRORLEVEL% >> "%ERROR_LOG%"
echo Check error log at: %ERROR_LOG%
goto :END

:END
echo Log files saved to: %LOG_DIR%
pause
```

### PowerShell Installer Alternative
```powershell
# WinTestLab v7 PowerShell Installer
# Logs to shared folder with better error handling

$version = "7.0.0"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$serverIP = "192.168.1.XXX"  # Update with actual server IP

# Configure logging
$sharePath = "\\$serverIP\shared"
$logDir = "$sharePath\wintestlab_logs\installation"

# Create log directory
New-Item -ItemType Directory -Path $logDir -Force | Out-Null

# Log file paths
$mainLog = "$logDir\install_$timestamp.log"
$errorLog = "$logDir\install_$timestamp_error.log"
$debugLog = "$logDir\install_$timestamp_debug.log"

# Logging function
function Write-InstallLog {
    param(
        [string]$Message,
        [string]$Level = "INFO"
    )
    
    $logEntry = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Message"
    
    # Write to main log
    Add-Content -Path $mainLog -Value $logEntry
    
    # Write to error log if error
    if ($Level -eq "ERROR") {
        Add-Content -Path $errorLog -Value $logEntry
    }
    
    # Write to debug log if debug mode
    if ($DebugPreference -eq "Continue") {
        Add-Content -Path $debugLog -Value $logEntry
    }
    
    # Also display in console
    Write-Host $logEntry -ForegroundColor $(
        switch ($Level) {
            "ERROR" { "Red" }
            "WARNING" { "Yellow" }
            "SUCCESS" { "Green" }
            default { "White" }
        }
    )
}

# Start installation
Write-InstallLog "Starting WinTestLab v$version installation" "INFO"
Write-InstallLog "Machine: $env:COMPUTERNAME" "INFO"
Write-InstallLog "User: $env:USERNAME" "INFO"

try {
    # Installation steps
    Write-InstallLog "Installing prerequisites..." "INFO"
    # ... installation code ...
    
    Write-InstallLog "Installation completed successfully" "SUCCESS"
}
catch {
    Write-InstallLog "Installation failed: $_" "ERROR"
    Write-InstallLog "Stack trace: $($_.ScriptStackTrace)" "ERROR"
    exit 1
}
```

## 🔧 Samba Configuration for Share Access

### Linux Server Setup (Ubuntu/Debian)
```bash
# Install Samba
sudo apt-get update
sudo apt-get install samba samba-common-bin

# Configure share in /etc/samba/smb.conf
cat << EOF | sudo tee -a /etc/samba/smb.conf

[shared]
   path = /home/nicktrevean/shared
   browseable = yes
   read only = no
   guest ok = yes
   create mask = 0755
   directory mask = 0755
   force user = nicktrevean
   comment = WinTestLab Shared Folder for Logs

[wintestlab_logs]
   path = /home/nicktrevean/shared/wintestlab_logs
   browseable = yes
   read only = no
   guest ok = yes
   create mask = 0755
   directory mask = 0755
   force user = nicktrevean
   comment = WinTestLab Installation and Runtime Logs
EOF

# Create directories
mkdir -p /home/nicktrevean/shared/wintestlab_logs/{installation,runtime,updates}
chmod -R 755 /home/nicktrevean/shared

# Restart Samba
sudo systemctl restart smbd
sudo systemctl enable smbd

# Check Samba status
sudo systemctl status smbd
```

### Windows Client Access Test
```batch
REM Test access to shared folder from Windows
net use Z: \\192.168.1.XXX\shared /persistent:yes

REM Test write access
echo Test > Z:\test.txt
if exist Z:\test.txt (
    echo Share is accessible and writable
    del Z:\test.txt
) else (
    echo ERROR: Cannot write to share
)
```

## 📊 Log File Format Standards

### Main Installation Log Structure
```
=====================================
WinTestLab v7.0.0 Installation Log
=====================================
Timestamp: 2025-09-14 10:30:00
Machine: DESKTOP-ABC123
User: Administrator
OS: Windows 11 Pro (Build 22621)
=====================================

[10:30:01] [INFO] Checking system requirements...
[10:30:02] [INFO] - Python 3.11+: Found (3.11.5)
[10:30:03] [INFO] - Node.js 18+: Found (18.17.1)
[10:30:04] [INFO] - Disk space: 5.2 GB available (OK)
[10:30:05] [INFO] - Network connectivity: OK

[10:30:10] [INFO] Installing Python dependencies...
[10:30:15] [SUCCESS] Python dependencies installed

[10:30:20] [INFO] Installing Node.js dependencies...
[10:30:45] [SUCCESS] Node.js dependencies installed

[10:30:50] [INFO] Configuring environment...
[10:30:55] [SUCCESS] Environment configured

[10:31:00] [SUCCESS] Installation completed successfully
=====================================
Total time: 60 seconds
Log saved to: \\192.168.1.XXX\shared\wintestlab_logs\installation\
=====================================
```

### Error Log Structure
```
[2025-09-14 10:30:35] [ERROR] Failed to install package 'playwright'
Error Code: 1
Error Message: Network timeout during download
Stack Trace:
  at InstallPackage (line 245)
  at InstallDependencies (line 180)
  at Main (line 50)
Attempted Recovery: Retry 1 of 3
```

## 🚀 Real-time Log Monitoring

### From Linux Development Environment
```bash
# Watch installation logs in real-time
tail -f /home/nicktrevean/shared/wintestlab_logs/installation/install_*.log

# Monitor for errors
watch 'grep ERROR /home/nicktrevean/shared/wintestlab_logs/installation/*.log | tail -20'

# Get installation summary
grep -E "SUCCESS|ERROR|WARNING" /home/nicktrevean/shared/wintestlab_logs/installation/install_*.log
```

### Log Analysis Script
```python
#!/usr/bin/env python3
"""
analyze_install_logs.py - Analyze WinTestLab installation logs
"""

import os
import glob
from datetime import datetime
from pathlib import Path

LOG_DIR = "/home/nicktrevean/shared/wintestlab_logs/installation"

def analyze_latest_log():
    """Analyze the most recent installation log."""
    log_files = glob.glob(f"{LOG_DIR}/install_*.log")
    if not log_files:
        print("No installation logs found")
        return
    
    latest_log = max(log_files, key=os.path.getctime)
    print(f"Analyzing: {latest_log}")
    
    errors = []
    warnings = []
    successes = []
    
    with open(latest_log, 'r') as f:
        for line in f:
            if '[ERROR]' in line:
                errors.append(line.strip())
            elif '[WARNING]' in line:
                warnings.append(line.strip())
            elif '[SUCCESS]' in line:
                successes.append(line.strip())
    
    print(f"\n📊 Installation Summary:")
    print(f"✅ Successes: {len(successes)}")
    print(f"⚠️  Warnings: {len(warnings)}")
    print(f"❌ Errors: {len(errors)}")
    
    if errors:
        print("\n❌ Errors found:")
        for error in errors:
            print(f"  - {error}")
    
    if warnings:
        print("\n⚠️  Warnings:")
        for warning in warnings:
            print(f"  - {warning}")

if __name__ == "__main__":
    analyze_latest_log()
```

## 📋 Requirements Summary

### Must Have
- ✅ All installation logs MUST save to `/home/nicktrevean/shared/wintestlab_logs/`
- ✅ Logs MUST be accessible from Linux development environment immediately
- ✅ Include timestamp in all log filenames
- ✅ Separate error logs for quick troubleshooting
- ✅ Log both to console AND shared folder

### Nice to Have
- 📊 Real-time log streaming to web dashboard
- 📧 Email notification on installation failure
- 📈 Installation analytics dashboard
- 🔄 Automatic log rotation (keep last 30 days)

## 🔒 Security Considerations

While this is a local development environment:
- Ensure shared folder is only accessible on local network
- Consider using credentials for production deployments
- Sanitize any sensitive information in logs
- Implement log retention policies

---

**Created**: September 14, 2025  
**Priority**: HIGH - Critical for troubleshooting Windows installations  
**Status**: Requirement Documented - Ready for Implementation