#!/usr/bin/env python3
"""
Create FULLY FUNCTIONAL WinTestLab V6.2.25
With REAL Playwright browser automation - no more half measures
"""

import os
import shutil
import zipfile
import tempfile

def create_functional_package():
    """Create fully functional WinTestLab V6.2.25"""
    print("🚀 WinTestLab V6.2.25 FULLY FUNCTIONAL Package Creator")
    print("=" * 60)
    print("REAL browser automation - no more simulation!")
    print("  ✅ Real Playwright browser automation")
    print("  ✅ Headed AND headless browser support")
    print("  ✅ Full action support: click, type, screenshot, etc.")
    print("  ✅ All browser types: Chromium, Firefox, WebKit")
    print("=" * 60)
    print()
    
    version = "6.2.25"
    base_name = f"WinTestLab V{version}"
    work_dir = "/home/nicktrevean/temp_functional_build"
    target_dir = os.path.join(work_dir, base_name)
    
    try:
        # Clean up
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        os.makedirs(target_dir, exist_ok=True)
        
        # Start from V6.2.24 structure
        with tempfile.TemporaryDirectory() as temp_extract:
            with zipfile.ZipFile("/home/nicktrevean/WinTestLab V6.2.24.zip", 'r') as zipf:
                zipf.extractall(temp_extract)
            
            # Copy everything
            source_extracted = os.path.join(temp_extract, "WinTestLab V6.2.24")
            for item in os.listdir(source_extracted):
                source_item = os.path.join(source_extracted, item)
                target_item = os.path.join(target_dir, item)
                if os.path.isdir(source_item):
                    shutil.copytree(source_item, target_item)
                else:
                    shutil.copy2(source_item, target_item)
        
        print("📋 Step 1: Updated core with REAL browser automation...")
        # Update the SimpleWebSocketServer with real browser automation
        shutil.copy2("/home/nicktrevean/PROJECTS/WINTESTLAB/core/simple_websocket_server.py", 
                     os.path.join(target_dir, "core", "simple_websocket_server.py"))
        
        print("📋 Step 2: Creating FULL requirements with Playwright...")
        # Create comprehensive requirements.txt
        req_content = '''# WinTestLab V6.2.25 FULLY FUNCTIONAL Requirements
# Real browser automation with Playwright

# Core WebSocket and async
websockets>=12.0
PyYAML>=6.0.1

# REAL Browser Automation - FULLY FUNCTIONAL
playwright>=1.40.0

# Optional PyQt6 for GUI mode (can be installed separately)
# PyQt6>=6.5.0

# Utilities
python-dateutil>=2.8.2
'''
        
        with open(os.path.join(target_dir, "requirements.txt"), 'w') as f:
            f.write(req_content)
        
        print("📋 Step 3: Updating config for browser testing...")
        # Update config.yaml with browser settings
        config_content = '''# WinTestLab V6.2.25 FULLY FUNCTIONAL Configuration
# Real browser automation enabled

server:
  host: "0.0.0.0"
  port: 8765
  timeout: 60  # Increased for real browser tests

authentication:
  enabled: false
  jwt_secret: "auto-generated-secret"

logging:
  level: "INFO"
  file: "wintestlab.log"

# REAL BROWSER TESTING CONFIGURATION
browser_testing:
  default_browser: "chromium"  # chromium, firefox, webkit
  default_headless: false      # false = HEADED (visible), true = headless
  default_timeout: 30
  viewport:
    width: 1280
    height: 720
  browsers:
    chromium:
      enabled: true
      args: ["--no-sandbox", "--disable-web-security"]
    firefox: 
      enabled: true
      args: []
    webkit:
      enabled: true
      args: []

# Screenshots and artifacts
artifacts:
  screenshots_dir: "screenshots"
  save_screenshots: true
  save_har: false
'''
        
        with open(os.path.join(target_dir, "config.yaml"), 'w') as f:
            f.write(config_content)
        
        print("📋 Step 4: Creating installation batch files...")
        # Updated install.bat with Playwright browser installation
        install_content = '''@echo off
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
set DESKTOP=%USERPROFILE%\\Desktop
set SHORTCUT=%DESKTOP%\\WinTestLab V6.2.25.lnk
powershell "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%SHORTCUT%'); $Shortcut.TargetPath = '%CD%\\run.bat'; $Shortcut.WorkingDirectory = '%CD%'; $Shortcut.Save()" >nul 2>&1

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
'''
        
        # Updated run.bat
        run_content = '''@echo off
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
'''
        
        # Write batch files
        with open(os.path.join(target_dir, "install.bat"), 'w') as f:
            f.write(install_content)
        with open(os.path.join(target_dir, "run.bat"), 'w') as f:
            f.write(run_content)
        
        print("📋 Step 5: Creating comprehensive README...")
        # Updated README with full browser automation info
        readme_content = '''# WinTestLab V6.2.25 FULLY FUNCTIONAL

## 🚀 REAL Browser Automation

**NO MORE SIMULATION** - This version includes **REAL Playwright browser automation**:

✅ **Headed Browser Testing** (visible browsers)  
✅ **Headless Browser Testing** (invisible browsers)  
✅ **Multi-Browser Support** (Chromium, Firefox, WebKit)  
✅ **Full Action Support** (click, type, screenshot, navigation, etc.)

## 🌐 Browser Testing Capabilities

### Supported Browsers:
- **Chromium** (default)
- **Firefox** 
- **WebKit** (Safari engine)

### Supported Actions:
- `navigate` - Navigate to URL
- `click` - Click elements by selector
- `type` - Type text into input fields
- `wait` - Wait for specified duration
- `wait_for_element` - Wait for element to appear
- `get_title` - Get page title
- `screenshot` - Take page screenshot

### Headed vs Headless:
- **Headed** (default): Browser window visible
- **Headless**: Browser runs in background

## 📋 Installation

1. **Extract** ZIP to desired location
2. **Run** `install.bat` **as Administrator** 
3. **Start** with `run.bat`

## 🧪 Browser Test Example

```json
{
  "type": "execute_test",
  "test_id": "real_browser_test",
  "config": {
    "url": "https://example.com",
    "browser": "chromium",
    "headless": false,
    "actions": [
      {"type": "navigate", "url": "https://example.com"},
      {"type": "wait", "duration": 2},
      {"type": "get_title"},
      {"type": "screenshot"},
      {"type": "click", "selector": "button#submit"},
      {"type": "wait_for_element", "selector": ".result"}
    ]
  },
  "timeout": 60
}
```

## ⚙️ Configuration

Edit `config.yaml` to customize:

```yaml
browser_testing:
  default_browser: "chromium"     # chromium, firefox, webkit
  default_headless: false        # false = headed, true = headless
  default_timeout: 30
```

## 🎯 What's Different

### V6.2.25 vs Previous Versions:
- **V6.2.24**: Simulated browser testing
- **V6.2.25**: **REAL Playwright browser automation**

### Real Browser Features:
- Actually launches browser windows
- Real DOM interaction and JavaScript execution
- Actual screenshots and page captures
- True browser behavior testing

---

**WinTestLab V6.2.25 FULLY FUNCTIONAL** - No more half measures!
'''
        
        with open(os.path.join(target_dir, "README.md"), 'w') as f:
            f.write(readme_content)
        
        print("📦 Step 6: Creating ZIP package...")
        # Create ZIP
        zip_path = f"/home/nicktrevean/WinTestLab V{version}.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(target_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    archive_path = os.path.relpath(file_path, os.path.dirname(target_dir))
                    zipf.write(file_path, archive_path)
        
        # Clean up
        shutil.rmtree(work_dir)
        
        print(f"✅ Created: WinTestLab V{version}.zip")
        print("🎯 FULLY FUNCTIONAL with REAL browser automation")
        print("🌐 Headed browsers enabled by default")
        print("📸 Screenshots, clicks, typing - all REAL")
        
        return zip_path
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        return None

if __name__ == "__main__":
    result = create_functional_package()
    if result:
        # Deploy to share
        shutil.copy2(result, "/srv/sambashare/WinTestLab/Installer/")
        print(f"✅ Deployed: {result}")
        print("📍 Location: \\\\10.0.0.24\\SharedFolder\\WinTestLab\\Installer\\WinTestLab V6.2.25.zip")
        print()
        print("🎉 FULLY FUNCTIONAL VERSION READY!")
        print("🌐 Real Playwright browser automation")
        print("👁️  Headed browsers by default (visible)")
        print("🤖 All browser actions fully implemented")
    else:
        print("❌ Failed to create functional package")