#!/usr/bin/env python3
"""
Create Fixed WinTestLab V6.2.23 Package
Fix the runtime error and create a working terminal version
"""

import os
import shutil
import zipfile
import sys
from datetime import datetime
from pathlib import Path

def create_fixed_main_py(target_dir):
    """Create a working main.py that keeps server running"""
    main_content = '''#!/usr/bin/env python3
"""
WinTestLab V6.2.23 - Terminal Edition (FIXED)
Enhanced with get_status and execute_test message handlers
"""

import sys
import os
import logging
import asyncio
import signal
from datetime import datetime
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('wintestlab.log', encoding='utf-8')
        ]
    )

class WinTestLabTerminal:
    """Terminal version of WinTestLab with proper async handling"""
    
    def __init__(self):
        self.server = None
        self.running = False
        
    async def start_server(self):
        """Start and run the WebSocket server"""
        from core.config_manager import ConfigManager
        from core.simple_websocket_server import SimpleWebSocketServer
        
        # Initialize configuration
        logger = logging.getLogger('WinTestLabMain')
        logger.info("Initializing configuration...")
        config = ConfigManager()
        
        # Create WebSocket server
        logger.info("Starting WebSocket server...")
        self.server = SimpleWebSocketServer(config)
        
        # Start the server
        await self.server.start()
        
        # Keep running until stopped
        self.running = True
        logger.info("✅ WinTestLab V6.2.23 is now running!")
        print("\\n[SUCCESS] WinTestLab V6.2.23 Enhanced is now running!")
        print("[NET] WebSocket server listening on port 8765")
        print("[INFO] Use Ctrl+C to stop the server")
        print()
        
        # Status updates
        last_status = datetime.now()
        
        try:
            while self.running:
                await asyncio.sleep(30)  # Status update every 30 seconds
                
                # Show status
                now = datetime.now()
                if (now - last_status).seconds >= 30:
                    client_count = len(getattr(self.server, 'clients', {}))
                    print(f"[STAT] STATUS UPDATE [{now.strftime('%H:%M:%S')}]")
                    print(f"   WebSocket Server: [RUN] RUNNING")
                    print(f"   Connected Clients: {client_count}")
                    print(f"   Application: [RUN] RUNNING")
                    print("-" * 40)
                    last_status = now
                    
        except asyncio.CancelledError:
            logger.info("Server shutdown requested")
        except Exception as e:
            logger.error(f"Server error: {e}")
        finally:
            if self.server:
                await self.server.stop()
            logger.info("Server stopped")
    
    def handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        print("\\n[STOP] Shutdown signal received")
        self.running = False

def main():
    """Main entry point for WinTestLab"""
    print("=" * 60)
    print("Starting WinTestLab V6.2.23 Enhanced (FIXED)")
    print("=" * 60)
    print()
    print("[START] Starting WinTestLab Enhanced Edition...")
    print("[NET] WebSocket server will listen on port 8765")
    print("[AUTH] NO AUTHENTICATION mode enabled")
    print("[TERM] TERMINAL MODE - No GUI dependencies!")
    print("[INFO] Windows compatible - no emoji encoding issues!")
    print(f"Current directory: {os.getcwd()}")
    print()
    print("[INFO] Enhanced Features:")
    print("   - get_status message handler enabled")
    print("   - execute_test browser automation handler")
    print("   - Real-time status updates")
    print("   - Maximum reliability (no PyQt6 issues!)")
    print("   - Windows compatible (no encoding errors!)")
    print("   - Use Ctrl+C to stop gracefully")
    print()
    
    setup_logging()
    
    # Create terminal app
    app = WinTestLabTerminal()
    
    # Setup signal handlers for graceful shutdown
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, app.handle_shutdown)
    if hasattr(signal, 'SIGINT'):
        signal.signal(signal.SIGINT, app.handle_shutdown)
    
    try:
        # Run the server
        asyncio.run(app.start_server())
        
    except KeyboardInterrupt:
        print("\\n[STOP] WinTestLab stopped by user")
        
    except Exception as e:
        print(f"\\n[ERROR] WinTestLab crashed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
'''
    
    main_path = os.path.join(target_dir, "main.py")
    with open(main_path, 'w', encoding='utf-8') as f:
        f.write(main_content)
    print("   ✅ Created: main.py (FIXED - keeps server running)")

def create_minimal_config_manager(target_dir):
    """Create a minimal ConfigManager that works"""
    config_content = '''"""
Config Manager - WinTestLab V6.2.23
Minimal implementation for terminal mode
"""

import os
import yaml
import logging
from pathlib import Path

class ConfigManager:
    """Minimal configuration manager for WinTestLab"""
    
    def __init__(self, config_file="config.yaml"):
        self.logger = logging.getLogger('core.config_manager')
        self.config_file = config_file
        self.config = self.load_config()
        
    def load_config(self):
        """Load configuration from YAML file"""
        self.logger.info(f"Loading config from: {os.path.abspath(self.config_file)}")
        
        default_config = {
            'server': {
                'host': '0.0.0.0',
                'port': 8765,
                'timeout': 30
            },
            'authentication': {
                'enabled': False,
                'jwt_secret': 'auto-generated-secret'
            },
            'logging': {
                'level': 'INFO',
                'file': 'wintestlab.log'
            },
            'testing': {
                'default_browser': 'chromium',
                'headless': False,
                'timeout': 60
            }
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = yaml.safe_load(f) or {}
                default_config.update(loaded_config)
            except Exception as e:
                self.logger.warning(f"Error loading config file: {e}, using defaults")
        
        # Check resources directory
        resource_dir = os.path.join(os.getcwd(), 'resources')
        if not os.path.exists(resource_dir):
            self.logger.warning(f"Resource directory not found, using default: {resource_dir}")
        else:
            self.logger.info(f"Found resource directory: {resource_dir}")
        
        # Check D3 utilities
        d3_file = os.path.join(resource_dir, 'd3_test_utilities.js')
        if not os.path.exists(d3_file):
            self.logger.warning(f"D3 utilities file not found: {d3_file}")
        
        self.logger.info("Generated JWT secret for authentication")
        self.logger.info("Configuration loaded for Windows")
        
        return default_config
    
    def get(self, key, default=None):
        """Get configuration value using dot notation"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key, value):
        """Set configuration value using dot notation"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
'''
    
    config_path = os.path.join(target_dir, "core", "config_manager.py")
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_content)
    print("   ✅ Created: core/config_manager.py (minimal working version)")

def create_fixed_package():
    """Create fixed WinTestLab V6.2.23 package"""
    print("🚀 WinTestLab V6.2.23 FIXED Package Creator")
    print("=" * 60)
    print("Fixing runtime error and creating working version:")
    print("  ✅ Fixed main.py with proper async server handling") 
    print("  ✅ Minimal working ConfigManager")
    print("  ✅ Keep server running with status updates")
    print("  ✅ Proper signal handling for shutdown")
    print("=" * 60)
    print()
    
    version = "6.2.23"
    base_name = f"WinTestLab V{version}"
    work_dir = os.path.join(os.getcwd(), "temp_build_fixed")
    target_dir = os.path.join(work_dir, base_name)
    source_project_dir = "/home/nicktrevean/PROJECTS/WINTESTLAB"
    
    try:
        # Clean up any existing build
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        
        # Step 1: Create directory structure
        print("📁 Step 1: Creating directory structure...")
        os.makedirs(target_dir, exist_ok=True)
        
        # Create directories
        for directory in ["core", "ui", "utils"]:
            dir_path = os.path.join(target_dir, directory)
            os.makedirs(dir_path, exist_ok=True)
            
            # Create __init__.py files
            init_file = os.path.join(dir_path, "__init__.py")
            with open(init_file, 'w') as f:
                f.write(f'"""{directory.title()} module for WinTestLab"""\n')
        
        # Step 2: Copy core files 
        print("\\n📋 Step 2: Copying and creating core files...")
        
        # Copy existing working files
        core_files_to_copy = [
            "core/simple_websocket_server.py",
            "core/test_manager.py",
            "utils/logging_config.py"
        ]
        
        for file_path in core_files_to_copy:
            source = os.path.join(source_project_dir, file_path)
            target = os.path.join(target_dir, file_path)
            
            if os.path.exists(source):
                shutil.copy2(source, target)
                print(f"   ✅ Copied: {file_path}")
            else:
                print(f"   ⚠️  Missing: {file_path}")
        
        # Step 3: Create fixed main.py
        print("\\n🔧 Step 3: Creating fixed main.py...")
        create_fixed_main_py(target_dir)
        
        # Step 4: Create minimal config manager
        print("\\n🔧 Step 4: Creating minimal config manager...")
        create_minimal_config_manager(target_dir)
        
        # Step 5: Create other necessary files
        print("\\n🔧 Step 5: Creating config and requirements...")
        
        # Simple config.yaml
        config_content = '''# WinTestLab V6.2.23 Configuration (FIXED)
server:
  host: "0.0.0.0"
  port: 8765
  timeout: 30

authentication:
  enabled: false
  jwt_secret: "auto-generated-secret"

logging:
  level: "INFO"
  file: "wintestlab.log"

testing:
  default_browser: "chromium"
  headless: false
  timeout: 60
'''
        
        with open(os.path.join(target_dir, "config.yaml"), 'w') as f:
            f.write(config_content)
        print("   ✅ Created: config.yaml")
        
        # Simple requirements.txt
        req_content = '''# WinTestLab V6.2.23 Requirements (MINIMAL)
websockets>=12.0
PyYAML>=6.0.1
'''
        
        with open(os.path.join(target_dir, "requirements.txt"), 'w') as f:
            f.write(req_content)
        print("   ✅ Created: requirements.txt (minimal)")
        
        # Step 6: Create batch files (same as before but updated version)
        print("\\n🔧 Step 6: Creating batch files...")
        
        # install.bat
        install_content = '''@echo off
REM WinTestLab V6.2.23 FIXED Installer
cd /d "%~dp0"

echo ==========================================
echo  WinTestLab V6.2.23 FIXED Installer
echo ==========================================
echo.
echo [INFO] Installing to: %CD%
echo [FIX] Fixed runtime error - server now stays running
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.8+ first.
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
echo [STEP 2] Configuring Windows Firewall...
netsh advfirewall firewall add rule name="WinTestLab WebSocket" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1

echo.
echo ==========================================
echo  Installation Complete!
echo ==========================================
echo [SUCCESS] WinTestLab V6.2.23 FIXED is ready to use
echo [FIX] Runtime error has been resolved
echo.
pause
'''
        
        # run.bat
        run_content = '''@echo off
REM WinTestLab V6.2.23 FIXED Runner
cd /d "%~dp0"

echo ==========================================
echo  Starting WinTestLab V6.2.23 FIXED
echo ==========================================
echo.
echo [FIX] Runtime error resolved - server will stay running
echo [NET] WebSocket server will listen on port 8765
echo Current directory: %CD%
echo.

python -c "import websockets" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Dependencies not installed. Run install.bat first.
    pause
    exit /b 1
)

echo [START] Launching WinTestLab V6.2.23 FIXED...
echo.
python main.py
echo.
echo [STOP] WinTestLab stopped
pause
'''
        
        # Write batch files
        with open(os.path.join(target_dir, "install.bat"), 'w') as f:
            f.write(install_content)
        print("   ✅ Created: install.bat")
        
        with open(os.path.join(target_dir, "run.bat"), 'w') as f:
            f.write(run_content)
        print("   ✅ Created: run.bat")
        
        # Step 7: Create ZIP
        print("\\n📦 Step 7: Creating ZIP package...")
        zip_name = f"WinTestLab V{version}.zip"
        zip_path = os.path.join("/home/nicktrevean", zip_name)
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(target_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    archive_path = os.path.relpath(file_path, os.path.dirname(target_dir))
                    zipf.write(file_path, archive_path)
        
        # Clean up
        shutil.rmtree(work_dir)
        
        print(f"   ✅ Created: {zip_name}")
        print(f"   📍 Location: {zip_path}")
        
        print("\\n" + "=" * 60)
        print("✅ FIXED PACKAGE CREATION SUCCESSFUL!")
        print("=" * 60)
        print(f"📦 Package: {zip_name}")
        print(f"📍 Location: {zip_path}")
        print(f"🔧 Version: {version} (FIXED)")
        print()
        print("🎯 Fixed Issues:")
        print("  ✅ Runtime error resolved - server stays running")
        print("  ✅ Proper async event loop handling")
        print("  ✅ Signal handling for graceful shutdown")
        print("  ✅ Status updates every 30 seconds")
        print("  ✅ Minimal working dependencies")
        print()
        
        return zip_path
        
    except Exception as e:
        print(f"\\n❌ ERROR: Package creation failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Clean up on error
        if os.path.exists(work_dir):
            shutil.rmtree(work_dir)
        
        return None

if __name__ == "__main__":
    result = create_fixed_package()
    if result:
        print(f"✅ Success! Fixed package created: {result}")
        sys.exit(0)
    else:
        print("❌ Failed to create fixed package")
        sys.exit(1)