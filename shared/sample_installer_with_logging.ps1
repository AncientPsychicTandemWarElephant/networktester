# WinTestLab Sample PowerShell Installer with Shared Logging
# This template shows how to implement the logging requirements

$version = "7.0.0"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$serverIP = "10.0.0.24"  # Update with actual server IP if different

# Configure logging paths
$sharePath = "\\$serverIP\shared"
$logDir = "$sharePath\wintestlab_logs\installation"

# Ensure log directory is accessible
try {
    if (-not (Test-Path $logDir)) {
        Write-Host "Creating log directory: $logDir"
        New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    }
    
    # Log file paths
    $mainLog = "$logDir\install_$timestamp.log"
    $errorLog = "$logDir\install_${timestamp}_error.log"
    $debugLog = "$logDir\install_${timestamp}_debug.log"
    
    Write-Host "Logs will be saved to: $logDir" -ForegroundColor Green
}
catch {
    Write-Host "ERROR: Cannot access shared logging directory: $logDir" -ForegroundColor Red
    Write-Host "Falling back to local logging..." -ForegroundColor Yellow
    
    # Fallback to local logging
    $localLogDir = "$env:TEMP\WinTestLab_Logs"
    New-Item -ItemType Directory -Path $localLogDir -Force | Out-Null
    
    $mainLog = "$localLogDir\install_$timestamp.log"
    $errorLog = "$localLogDir\install_${timestamp}_error.log"
    $debugLog = "$localLogDir\install_${timestamp}_debug.log"
    
    Write-Host "Local logs location: $localLogDir" -ForegroundColor Yellow
}

# Logging function
function Write-InstallLog {
    param(
        [string]$Message,
        [string]$Level = "INFO"
    )
    
    $logEntry = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Message"
    
    try {
        # Write to main log
        Add-Content -Path $mainLog -Value $logEntry -ErrorAction Stop
        
        # Write to error log if error
        if ($Level -eq "ERROR") {
            Add-Content -Path $errorLog -Value $logEntry -ErrorAction Stop
        }
        
        # Write to debug log for all entries in verbose mode
        if ($VerbosePreference -eq "Continue") {
            Add-Content -Path $debugLog -Value $logEntry -ErrorAction Stop
        }
    }
    catch {
        Write-Host "Warning: Could not write to log file: $_" -ForegroundColor Yellow
    }
    
    # Always display in console with color coding
    $color = switch ($Level) {
        "ERROR" { "Red" }
        "WARNING" { "Yellow" }
        "SUCCESS" { "Green" }
        "INFO" { "White" }
        default { "Gray" }
    }
    Write-Host $logEntry -ForegroundColor $color
}

# Start installation logging
Write-InstallLog "=========================================" "INFO"
Write-InstallLog "WinTestLab v$version Installation Started" "INFO"
Write-InstallLog "=========================================" "INFO"
Write-InstallLog "Machine: $env:COMPUTERNAME" "INFO"
Write-InstallLog "User: $env:USERNAME" "INFO"
Write-InstallLog "OS: $((Get-WmiObject Win32_OperatingSystem).Caption)" "INFO"
Write-InstallLog "PowerShell: $($PSVersionTable.PSVersion)" "INFO"
Write-InstallLog "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" "INFO"
Write-InstallLog "Server IP: $serverIP" "INFO"
Write-InstallLog "Log Directory: $logDir" "INFO"
Write-InstallLog "=========================================" "INFO"

try {
    # Simulate installation steps
    Write-InstallLog "Checking system requirements..." "INFO"
    Start-Sleep -Seconds 2
    Write-InstallLog "System requirements check completed" "SUCCESS"
    
    Write-InstallLog "Checking network connectivity to shared folder..." "INFO"
    if (Test-Path $sharePath) {
        Write-InstallLog "Shared folder accessible: $sharePath" "SUCCESS"
    } else {
        Write-InstallLog "Cannot access shared folder: $sharePath" "WARNING"
    }
    
    Write-InstallLog "Starting component installation..." "INFO"
    
    # Simulate Python dependency installation
    Write-InstallLog "Installing Python dependencies..." "INFO"
    Start-Sleep -Seconds 3
    Write-InstallLog "Python dependencies installed successfully" "SUCCESS"
    
    # Simulate Node.js dependency installation
    Write-InstallLog "Installing Node.js dependencies..." "INFO"
    Start-Sleep -Seconds 2
    Write-InstallLog "Node.js dependencies installed successfully" "SUCCESS"
    
    # Simulate configuration
    Write-InstallLog "Configuring application environment..." "INFO"
    Start-Sleep -Seconds 1
    Write-InstallLog "Environment configuration completed" "SUCCESS"
    
    # Simulate final setup
    Write-InstallLog "Finalizing installation..." "INFO"
    Start-Sleep -Seconds 1
    Write-InstallLog "Installation completed successfully!" "SUCCESS"
    
    Write-InstallLog "=========================================" "INFO"
    Write-InstallLog "WinTestLab v$version Installation Complete" "SUCCESS"
    Write-InstallLog "=========================================" "INFO"
    Write-InstallLog "Installation logs saved to: $logDir" "INFO"
    Write-InstallLog "Main log: $(Split-Path $mainLog -Leaf)" "INFO"
    if (Test-Path $errorLog) {
        Write-InstallLog "Error log: $(Split-Path $errorLog -Leaf)" "INFO"
    }
    if (Test-Path $debugLog) {
        Write-InstallLog "Debug log: $(Split-Path $debugLog -Leaf)" "INFO"
    }
    Write-InstallLog "=========================================" "INFO"
    
}
catch {
    Write-InstallLog "Installation failed with error: $($_.Exception.Message)" "ERROR"
    Write-InstallLog "Stack trace: $($_.ScriptStackTrace)" "ERROR"
    
    Write-Host "`nInstallation failed. Check error log: $errorLog" -ForegroundColor Red
    exit 1
}

Write-Host "`nInstallation completed successfully!" -ForegroundColor Green
Write-Host "Logs available at: $logDir" -ForegroundColor Cyan
Write-Host "Press any key to exit..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")