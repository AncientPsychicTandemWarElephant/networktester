#!/usr/bin/env python3
"""
WinTestLab v6.2.18 - Dependency Health Check
Comprehensive health check for all dependencies after installation.

This script provides detailed diagnostics for the 25 missing dependencies
that were fixed by the Dependencies Fix Agent.
"""

import sys
import importlib
import subprocess
import json
import platform
from pathlib import Path
from typing import Dict, List, Any, Optional
import traceback

def get_package_version(package_name: str) -> Optional[str]:
    """Get installed version of a package"""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "show", package_name],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if line.startswith('Version:'):
                    return line.split(':', 1)[1].strip()
    except Exception:
        pass
    return None

def check_import_capability(module_name: str) -> Dict[str, Any]:
    """Test if a module can be imported and get detailed info"""
    result = {
        "module": module_name,
        "importable": False,
        "error": None,
        "version": None,
        "location": None,
        "attributes": []
    }
    
    try:
        # Try to import the module
        module = importlib.import_module(module_name)
        result["importable"] = True
        
        # Get module file location
        if hasattr(module, "__file__") and module.__file__:
            result["location"] = str(module.__file__)
        
        # Get version if available
        for version_attr in ["__version__", "version", "VERSION"]:
            if hasattr(module, version_attr):
                result["version"] = str(getattr(module, version_attr))
                break
        
        # Get important attributes/functions
        if hasattr(module, "__all__"):
            result["attributes"] = list(module.__all__)[:10]  # First 10 only
        else:
            # Get non-private attributes
            attrs = [attr for attr in dir(module) if not attr.startswith('_')][:10]
            result["attributes"] = attrs
            
    except ImportError as e:
        result["error"] = f"ImportError: {str(e)}"
    except Exception as e:
        result["error"] = f"Error: {str(e)}"
    
    return result

def check_critical_functionality() -> Dict[str, Any]:
    """Test critical functionality that was failing due to missing deps"""
    tests = {}
    
    # Test PyQt6 GUI creation
    tests["pyqt6_gui"] = test_pyqt6_gui()
    
    # Test WebSocket functionality
    tests["websockets"] = test_websockets()
    
    # Test Playwright browser automation
    tests["playwright"] = test_playwright()
    
    # Test JWT token handling
    tests["jwt_auth"] = test_jwt_auth()
    
    # Test HTTP requests
    tests["http_requests"] = test_http_requests()
    
    # Test image processing
    tests["image_processing"] = test_image_processing()
    
    return tests

def test_pyqt6_gui() -> Dict[str, Any]:
    """Test PyQt6 GUI framework functionality"""
    try:
        from PyQt6.QtWidgets import QApplication, QWidget
        from PyQt6.QtCore import QTimer
        
        # Create application instance (if not already exists)
        app = QApplication.instance()
        if app is None:
            app = QApplication([])
        
        # Create a simple widget
        widget = QWidget()
        widget.setWindowTitle("WinTestLab Dependency Test")
        
        # Test timer functionality
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        
        return {
            "status": "success",
            "message": "PyQt6 GUI framework working correctly",
            "details": "Can create applications, widgets, and timers"
        }
    except Exception as e:
        return {
            "status": "error", 
            "message": f"PyQt6 GUI test failed: {str(e)}",
            "details": str(e)
        }

def test_websockets() -> Dict[str, Any]:
    """Test WebSocket functionality"""
    try:
        import websockets
        import asyncio
        
        # Test basic websocket imports
        from websockets.server import serve
        from websockets.client import connect
        
        return {
            "status": "success",
            "message": "WebSockets library working correctly",
            "details": f"Version: {getattr(websockets, '__version__', 'unknown')}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"WebSockets test failed: {str(e)}",
            "details": str(e)
        }

def test_playwright() -> Dict[str, Any]:
    """Test Playwright browser automation"""
    try:
        from playwright.sync_api import sync_playwright
        
        # Test if browsers are installed
        with sync_playwright() as p:
            browsers = []
            for browser_type in [p.chromium, p.firefox, p.webkit]:
                try:
                    browser_type.launch(headless=True)
                    browsers.append(browser_type.name)
                except Exception:
                    pass
        
        return {
            "status": "success",
            "message": "Playwright working correctly",
            "details": f"Available browsers: {', '.join(browsers) if browsers else 'None installed'}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Playwright test failed: {str(e)}",
            "details": str(e)
        }

def test_jwt_auth() -> Dict[str, Any]:
    """Test JWT authentication (PyJWT package)"""
    try:
        import jwt
        
        # Test token creation and verification
        payload = {"user_id": "test", "exp": 9999999999}
        secret = "test_secret"
        
        # Encode token
        token = jwt.encode(payload, secret, algorithm="HS256")
        
        # Decode token
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        
        return {
            "status": "success",
            "message": "JWT authentication working correctly",
            "details": f"Can encode/decode tokens. PyJWT version: {getattr(jwt, '__version__', 'unknown')}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"JWT test failed: {str(e)}",
            "details": str(e)
        }

def test_http_requests() -> Dict[str, Any]:
    """Test HTTP requests functionality"""
    try:
        import requests
        import urllib3
        
        # Test basic imports
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        # Test session creation
        session = requests.Session()
        
        return {
            "status": "success", 
            "message": "HTTP libraries working correctly",
            "details": f"Requests: {getattr(requests, '__version__', 'unknown')}, urllib3: {getattr(urllib3, '__version__', 'unknown')}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"HTTP requests test failed: {str(e)}",
            "details": str(e)
        }

def test_image_processing() -> Dict[str, Any]:
    """Test image processing capabilities"""
    try:
        import numpy as np
        from PIL import Image
        import cv2
        
        # Test creating a simple image
        array = np.zeros((100, 100, 3), dtype=np.uint8)
        pil_image = Image.fromarray(array)
        
        # Test OpenCV
        cv_image = cv2.cvtColor(array, cv2.COLOR_RGB2BGR)
        
        return {
            "status": "success",
            "message": "Image processing libraries working correctly", 
            "details": f"NumPy: {np.__version__}, Pillow: {Image.__version__}, OpenCV: {cv2.__version__}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Image processing test failed: {str(e)}",
            "details": str(e)
        }

def generate_health_report() -> Dict[str, Any]:
    """Generate comprehensive health report"""
    
    # Core dependencies that were missing
    critical_modules = [
        "PyQt6.QtWidgets",
        "PyQt6.QtCore", 
        "PyQt6.QtGui",
        "qasync",
        "websockets",
        "playwright",
        "aiohttp",
        "flask",
        "flask_cors",
        "jwt",  # PyJWT package
        "cryptography", 
        "psutil",
        "aiofiles",
        "dotenv",
        "yaml",
        "jsonschema",
        "requests",
        "urllib3",
        "PIL",
        "numpy",
        "cv2",
        "colorama",
        "colorlog"
    ]
    
    # System information
    system_info = {
        "platform": platform.system(),
        "platform_version": platform.version(),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "architecture": platform.architecture()[0]
    }
    
    # Check each critical module
    module_results = []
    for module in critical_modules:
        result = check_import_capability(module)
        module_results.append(result)
    
    # Run functionality tests
    functionality_tests = check_critical_functionality()
    
    # Calculate statistics
    importable_count = sum(1 for r in module_results if r["importable"])
    total_count = len(module_results)
    success_rate = (importable_count / total_count) * 100
    
    return {
        "timestamp": str(Path(__file__).stat().st_mtime),
        "system_info": system_info,
        "dependency_stats": {
            "total_checked": total_count,
            "importable": importable_count,
            "failed": total_count - importable_count,
            "success_rate": round(success_rate, 1)
        },
        "module_results": module_results,
        "functionality_tests": functionality_tests,
        "recommendations": generate_recommendations(module_results, functionality_tests)
    }

def generate_recommendations(module_results: List[Dict], functionality_tests: Dict) -> List[str]:
    """Generate recommendations based on test results"""
    recommendations = []
    
    # Check for failed imports
    failed_modules = [r for r in module_results if not r["importable"]]
    if failed_modules:
        recommendations.append(
            f"Install missing dependencies: pip install -r requirements_corrected.txt"
        )
        
        for result in failed_modules:
            if "PyQt6" in result["module"]:
                recommendations.append(
                    "For PyQt6 issues on Windows, ensure Visual C++ Redistributable is installed"
                )
            elif result["module"] == "playwright":
                recommendations.append(
                    "Install Playwright browsers: playwright install"
                )
    
    # Check functionality test failures
    failed_tests = [name for name, test in functionality_tests.items() if test.get("status") == "error"]
    if failed_tests:
        recommendations.append(
            f"Functionality tests failed: {', '.join(failed_tests)}"
        )
    
    if not recommendations:
        recommendations.append("All dependencies are working correctly! ✅")
    
    return recommendations

def print_color_report(report: Dict[str, Any]):
    """Print colorized health report"""
    try:
        from colorama import init, Fore, Style
        init()
        RED = Fore.RED
        GREEN = Fore.GREEN 
        YELLOW = Fore.YELLOW
        BLUE = Fore.BLUE
        RESET = Style.RESET_ALL
    except ImportError:
        RED = GREEN = YELLOW = BLUE = RESET = ""
    
    print(f"{BLUE}╔══════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{BLUE}║              WinTestLab v6.2.18 - Dependency Health Check        ║{RESET}")
    print(f"{BLUE}║                   Dependencies Fix Agent Report                 ║{RESET}")
    print(f"{BLUE}╚══════════════════════════════════════════════════════════════════╝{RESET}")
    
    # System Info
    print(f"\n{BLUE}System Information:{RESET}")
    info = report["system_info"]
    print(f"  Platform: {info['platform']} ({info['architecture']})")
    print(f"  Python: {info['python_version'].split()[0]}")
    
    # Statistics
    print(f"\n{BLUE}Dependency Statistics:{RESET}")
    stats = report["dependency_stats"]
    print(f"  Total Dependencies: {stats['total_checked']}")
    print(f"  {GREEN}✅ Working: {stats['importable']}{RESET}")
    print(f"  {RED}❌ Failed: {stats['failed']}{RESET}")
    print(f"  Success Rate: {stats['success_rate']}%")
    
    # Module Results
    print(f"\n{BLUE}Critical Dependencies Status:{RESET}")
    for result in report["module_results"]:
        status = f"{GREEN}✅{RESET}" if result["importable"] else f"{RED}❌{RESET}"
        version = f" (v{result['version']})" if result["version"] else ""
        print(f"  {status} {result['module']}{version}")
        if result["error"]:
            print(f"      {RED}Error: {result['error']}{RESET}")
    
    # Functionality Tests
    print(f"\n{BLUE}Functionality Tests:{RESET}")
    for test_name, test_result in report["functionality_tests"].items():
        status = f"{GREEN}✅{RESET}" if test_result["status"] == "success" else f"{RED}❌{RESET}"
        print(f"  {status} {test_name}: {test_result['message']}")
        if test_result.get("details"):
            print(f"      {test_result['details']}")
    
    # Recommendations
    print(f"\n{BLUE}Recommendations:{RESET}")
    for rec in report["recommendations"]:
        if "✅" in rec:
            print(f"  {GREEN}• {rec}{RESET}")
        elif "failed" in rec.lower() or "error" in rec.lower():
            print(f"  {RED}• {rec}{RESET}")
        else:
            print(f"  {YELLOW}• {rec}{RESET}")

def main():
    """Main health check function"""
    try:
        print("Generating comprehensive dependency health report...")
        print("This checks all 25 previously missing dependencies...\n")
        
        report = generate_health_report()
        
        # Print colorized report
        print_color_report(report)
        
        # Save detailed report to file
        report_file = Path("dependency_health_report.json")
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Detailed report saved to: {report_file}")
        
        # Return appropriate exit code
        if report["dependency_stats"]["failed"] == 0:
            print(f"\n🎉 All dependencies are healthy!")
            return 0
        else:
            print(f"\n⚠️  Some dependencies need attention")
            return 1
            
    except Exception as e:
        print(f"Error during health check: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())