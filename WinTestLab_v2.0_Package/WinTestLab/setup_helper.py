#!/usr/bin/env python3
"""
WinTestLab Setup Helper
Validates environment and helps with first-time setup
"""

import sys
import os
import subprocess
import json
import socket
from pathlib import Path

# Ensure console prints won't crash on Windows due to emoji/unicode
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="ignore")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="ignore")
except Exception:
    pass

def check_python_version():
    """Check Python version and architecture"""
    print("🐍 Checking Python environment...")
    version = sys.version_info
    print(f"   Python version: {version.major}.{version.minor}.{version.micro}")
    print(f"   Python executable: {sys.executable}")
    print(f"   Architecture: {sys.maxsize > 2**32 and '64-bit' or '32-bit'}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9 or higher is required")
        return False
    
    print("✅ Python version is compatible")
    return True

def check_dependencies():
    """Check if required packages are installed"""
    print("\n📦 Checking dependencies...")
    
    dependencies = {
        'PyQt6': 'PyQt6',
        'websockets': 'websockets',
        'playwright': 'playwright'
    }
    
    missing = []
    for module, package in dependencies.items():
        try:
            __import__(module)
            print(f"✅ {package} is installed")
        except ImportError:
            print(f"❌ {package} is NOT installed")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print("To install, run:")
        print(f"   pip install {' '.join(missing)}")
        return False
    
    return True

def check_playwright_browsers():
    """Check if Playwright browsers are installed"""
    print("\n🌐 Checking Playwright browsers...")
    
    try:
        result = subprocess.run(
            ['python', '-m', 'playwright', 'install', '--dry-run'],
            capture_output=True,
            text=True
        )
        
        if "chromium" in result.stdout.lower():
            print("❌ Playwright browsers NOT installed")
            print("To install browsers, run:")
            print("   python -m playwright install")
            return False
        else:
            print("✅ Playwright browsers are installed")
            return True
            
    except Exception as e:
        print(f"⚠️  Could not check Playwright browsers: {e}")
        return False

def check_network_ports():
    """Check if required ports are available"""
    print("\n🔌 Checking network ports...")
    
    port = 8765
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        result = sock.bind(('0.0.0.0', port))
        sock.close()
        print(f"✅ Port {port} is available")
        return True
    except OSError:
        print(f"❌ Port {port} is already in use")
        print("   Either close the application using this port or change the port in the code")
        return False

def check_firewall():
    """Check Windows Firewall status"""
    print("\n🔥 Checking Windows Firewall...")
    
    if sys.platform != 'win32':
        print("⚠️  Not running on Windows, firewall check skipped")
        return True
    
    try:
        result = subprocess.run(
            ['netsh', 'advfirewall', 'firewall', 'show', 'rule', 'name=WinTestLab'],
            capture_output=True,
            text=True
        )
        
        if "No rules match the specified criteria" in result.stdout:
            print("⚠️  WinTestLab firewall rule NOT configured")
            print("   To add firewall rule (requires Administrator):")
            print('   netsh advfirewall firewall add rule name="WinTestLab" dir=in action=allow protocol=TCP localport=8765')
        else:
            print("✅ WinTestLab firewall rule exists")
            
    except Exception as e:
        print(f"⚠️  Could not check firewall: {e}")
    
    return True

def create_config():
    """Create default configuration file"""
    print("\n⚙️  Creating default configuration...")
    
    config = {
        "server": {
            "port": 8765,
            "host": "0.0.0.0"
        },
        "testing": {
            "default_browser": "chromium",
            "screenshot_dir": "screenshots",
            "timeout": 30000
        },
        "logging": {
            "level": "INFO",
            "file": "wintestlab.log"
        }
    }
    
    config_path = Path("config.json")
    if not config_path.exists():
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=4)
        print("✅ Created config.json")
    else:
        print("ℹ️  config.json already exists")
    
    return True

def get_local_ips():
    """Get local IP addresses"""
    print("\n🌐 Local IP addresses:")
    
    hostname = socket.gethostname()
    try:
        # Get all IPs
        ips = socket.gethostbyname_ex(hostname)[2]
        for ip in ips:
            if not ip.startswith("127."):
                print(f"   {ip}")
                
        # Also try alternative method
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        
        if local_ip not in ips:
            print(f"   {local_ip} (primary)")
            
    except Exception as e:
        print(f"   Could not determine local IP: {e}")

def create_directories():
    """Create required directories"""
    print("\n📁 Creating directories...")
    
    dirs = ["screenshots", "logs", "config"]
    for dir_name in dirs:
        path = Path(dir_name)
        path.mkdir(exist_ok=True)
        print(f"✅ Directory '{dir_name}' ready")
    
    return True

def main():
    """Run all setup checks"""
    print("=" * 60)
    print("🚀 WinTestLab Setup Helper")
    print("=" * 60)
    
    all_ok = True
    
    # Run checks
    all_ok &= check_python_version()
    all_ok &= check_dependencies()
    
    if 'playwright' in sys.modules or check_dependencies():
        all_ok &= check_playwright_browsers()
    
    all_ok &= check_network_ports()
    check_firewall()  # Don't fail on firewall
    all_ok &= create_directories()
    all_ok &= create_config()
    
    print("\n" + "=" * 60)
    
    if all_ok:
        print("✅ Setup validation PASSED!")
        print("\nNext steps:")
        print("1. Run: python simple_main_fixed.py")
        print("2. Connect from CLAUDETECHMAP using one of these IPs:")
        get_local_ips()
    else:
        print("❌ Setup validation FAILED")
        print("\nPlease fix the issues above and run this script again.")
        sys.exit(1)

if __name__ == "__main__":
    main()
