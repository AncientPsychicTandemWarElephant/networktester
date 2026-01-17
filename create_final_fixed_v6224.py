#!/usr/bin/env python3
"""
Create Final Fixed WinTestLab V6.2.24 
Fix JSON serialization error in get_status handler
"""

import os
import shutil
import zipfile

def create_final_fixed():
    version = "6.2.24"
    base_name = f"WinTestLab V{version}"
    work_dir = "/home/nicktrevean/temp_final_build"
    target_dir = os.path.join(work_dir, base_name)
    
    try:
        # Clean up
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        os.makedirs(target_dir, exist_ok=True)
        
        # Copy from V6.2.23 structure (extract existing ZIP)
        import tempfile
        with tempfile.TemporaryDirectory() as temp_extract:
            with zipfile.ZipFile("/home/nicktrevean/WinTestLab V6.2.23.zip", 'r') as zipf:
                zipf.extractall(temp_extract)
            
            # Copy everything
            source_extracted = os.path.join(temp_extract, "WinTestLab V6.2.23")
            for item in os.listdir(source_extracted):
                source_item = os.path.join(source_extracted, item)
                target_item = os.path.join(target_dir, item)
                if os.path.isdir(source_item):
                    shutil.copytree(source_item, target_item)
                else:
                    shutil.copy2(source_item, target_item)
        
        # Update the fixed SimpleWebSocketServer
        shutil.copy2("/home/nicktrevean/PROJECTS/WINTESTLAB/core/simple_websocket_server.py", 
                     os.path.join(target_dir, "core", "simple_websocket_server.py"))
        
        # Update batch files for V6.2.24
        install_bat = '''@echo off
REM WinTestLab V6.2.24 FINAL FIXED Installer
cd /d "%~dp0"

echo ==========================================
echo  WinTestLab V6.2.24 FINAL FIXED
echo ==========================================
echo [FIX] JSON serialization error fixed
echo [FIX] All E2E tests should now pass
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Install Python 3.8+
    pause
    exit /b 1
)

echo [STEP 1] Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo [STEP 2] Configuring firewall...
netsh advfirewall firewall add rule name="WinTestLab WebSocket" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1

echo.
echo ==========================================
echo  Installation Complete!
echo ==========================================
echo [SUCCESS] WinTestLab V6.2.24 FINAL FIXED ready
echo [TEST] All 4 E2E tests should now pass
pause
'''
        
        run_bat = '''@echo off
REM WinTestLab V6.2.24 FINAL FIXED Runner
cd /d "%~dp0"

echo ==========================================
echo  WinTestLab V6.2.24 FINAL FIXED
echo ==========================================
echo [FIX] All E2E tests should now pass!
echo.

python main.py
pause
'''
        
        with open(os.path.join(target_dir, "install.bat"), 'w') as f:
            f.write(install_bat)
        with open(os.path.join(target_dir, "run.bat"), 'w') as f:
            f.write(run_bat)
        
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
        print("🔧 Fixed: JSON serialization error in get_status")
        print("🧪 Ready: All 4 E2E tests should pass")
        
        return zip_path
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        return None

if __name__ == "__main__":
    result = create_final_fixed()
    if result:
        # Deploy to share
        shutil.copy2(result, "/srv/sambashare/WinTestLab/Installer/")
        print(f"✅ Deployed: {result}")
        print("📍 Location: \\\\10.0.0.24\\SharedFolder\\WinTestLab\\Installer\\WinTestLab V6.2.24.zip")
    else:
        print("❌ Failed")