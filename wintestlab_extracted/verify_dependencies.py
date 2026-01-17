#!/usr/bin/env python3
"""
WinTestLab v6.2.19 - Dependency Verification Script
Verifies that all required dependencies can be imported successfully.

This script addresses the 25 missing dependencies identified by the validation agent.
Run this after installing requirements_corrected.txt to verify all imports work.
"""

import sys
import importlib
import traceback
from typing import List, Tuple, Dict
import platform

# Color output for better visibility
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

def check_python_version() -> bool:
    """Check if Python version meets requirements"""
    version = sys.version_info
    print(f"{BLUE}Python Version: {version.major}.{version.minor}.{version.micro}{RESET}")
    
    if version < (3, 8):
        print(f"{RED}❌ Python 3.8+ required, found {version.major}.{version.minor}.{version.micro}{RESET}")
        return False
    elif version < (3, 10):
        print(f"{YELLOW}⚠️  Python 3.10+ recommended for best compatibility{RESET}")
    else:
        print(f"{GREEN}✅ Python version is compatible{RESET}")
    
    return True

def check_platform_dependencies() -> List[Tuple[str, bool, str]]:
    """Check platform-specific dependencies"""
    results = []
    current_platform = platform.system()
    
    print(f"\n{BLUE}Platform: {current_platform}{RESET}")
    
    # Windows-specific checks
    if current_platform == "Windows":
        try:
            import win32api
            results.append(("pywin32", True, "Windows API access"))
        except ImportError as e:
            results.append(("pywin32", False, f"Windows API access - {str(e)}"))
    else:
        results.append(("pywin32", True, "Not required on non-Windows platforms"))
    
    return results

def check_core_dependencies() -> List[Tuple[str, bool, str]]:
    """Check core application dependencies that were missing"""
    dependencies = [
        # Core GUI Framework
        ("PyQt6.QtWidgets", "GUI framework - widgets"),
        ("PyQt6.QtCore", "GUI framework - core"),
        ("PyQt6.QtGui", "GUI framework - GUI components"),
        ("qasync", "Async Qt integration"),
        
        # Web Technologies & Communication
        ("websockets", "WebSocket communication"),
        ("playwright", "Browser automation"),
        ("aiohttp", "Async HTTP client/server"),
        ("flask", "Web framework"),
        ("flask_cors", "CORS support for Flask"),
        
        # Authentication & Security
        ("jwt", "JWT token handling (PyJWT package)"),
        ("cryptography", "Cryptographic functions"),
        
        # System Integration
        ("psutil", "System and process utilities"),
        
        # File & Data Processing
        ("aiofiles", "Async file operations"),
        ("dotenv", "Environment variable loading"),
        ("yaml", "YAML parsing"),
        ("jsonschema", "JSON schema validation"),
        
        # Network & HTTP
        ("requests", "HTTP library"),
        ("urllib3", "HTTP client"),
        
        # Image Processing
        ("PIL", "Python Imaging Library (Pillow)"),
        ("numpy", "Numerical computing"),
        ("cv2", "OpenCV computer vision"),
        
        # Utilities
        ("colorama", "Cross-platform colored terminal text"),
        ("colorlog", "Colored logging"),
    ]
    
    results = []
    
    for module, description in dependencies:
        try:
            importlib.import_module(module)
            results.append((module, True, description))
        except ImportError as e:
            results.append((module, False, f"{description} - {str(e)}"))
    
    return results

def check_standard_library() -> List[Tuple[str, bool, str]]:
    """Verify standard library modules are available"""
    std_modules = [
        ("dataclasses", "Data classes (Python 3.7+)"),
        ("ctypes", "Foreign function library"),
        ("typing", "Type hints"),
        ("asyncio", "Asynchronous I/O"),
        ("json", "JSON encoder/decoder"),
        ("os", "Operating system interface"),
        ("sys", "System-specific parameters"),
        ("pathlib", "Object-oriented filesystem paths"),
        ("datetime", "Date and time handling"),
        ("uuid", "UUID objects"),
        ("logging", "Logging facility"),
        ("subprocess", "Subprocess management"),
        ("traceback", "Stack trace utilities"),
    ]
    
    results = []
    
    for module, description in std_modules:
        try:
            importlib.import_module(module)
            results.append((module, True, description))
        except ImportError as e:
            results.append((module, False, f"{description} - {str(e)}"))
    
    return results

def check_optional_dependencies() -> List[Tuple[str, bool, str]]:
    """Check optional dependencies that enhance functionality"""
    optional_deps = [
        ("typing_extensions", "Extended type hints"),
        ("pytest", "Testing framework"),
        ("coverage", "Code coverage measurement"),
    ]
    
    results = []
    
    for module, description in optional_deps:
        try:
            importlib.import_module(module)
            results.append((module, True, description))
        except ImportError as e:
            results.append((module, False, f"{description} - {str(e)} (OPTIONAL)"))
    
    return results

def print_results(title: str, results: List[Tuple[str, bool, str]]) -> Tuple[int, int]:
    """Print test results in a formatted way"""
    print(f"\n{BLUE}=== {title} ==={RESET}")
    
    passed = 0
    failed = 0
    
    for module, success, description in results:
        if success:
            print(f"{GREEN}✅ {module:<20} - {description}{RESET}")
            passed += 1
        else:
            print(f"{RED}❌ {module:<20} - {description}{RESET}")
            failed += 1
    
    return passed, failed

def main():
    """Main verification function"""
    print(f"{BLUE}WinTestLab v6.2.19 - Dependency Verification{RESET}")
    print(f"{BLUE}Fixes for 25 missing dependencies identified by validation agent{RESET}")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    total_passed = 0
    total_failed = 0
    
    # Check all dependency categories
    test_categories = [
        ("Standard Library Modules", check_standard_library()),
        ("Core Dependencies (Previously Missing)", check_core_dependencies()),
        ("Platform-Specific Dependencies", check_platform_dependencies()),
        ("Optional Dependencies", check_optional_dependencies()),
    ]
    
    for title, results in test_categories:
        passed, failed = print_results(title, results)
        if "Optional" not in title:  # Don't count optional deps in totals
            total_passed += passed
            total_failed += failed
    
    # Summary
    print(f"\n{BLUE}=== SUMMARY ==={RESET}")
    print(f"Total Dependencies Checked: {total_passed + total_failed}")
    print(f"{GREEN}✅ Passed: {total_passed}{RESET}")
    
    if total_failed > 0:
        print(f"{RED}❌ Failed: {total_failed}{RESET}")
        print(f"\n{YELLOW}To fix missing dependencies:{RESET}")
        print(f"pip install -r requirements_corrected.txt")
        print(f"\n{YELLOW}For Windows browser support:{RESET}")
        print(f"playwright install")
        return 1
    else:
        print(f"{GREEN}🎉 All required dependencies are available!{RESET}")
        print(f"{GREEN}WinTestLab should run without import errors.{RESET}")
        return 0

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Verification cancelled by user{RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}Unexpected error during verification: {e}{RESET}")
        traceback.print_exc()
        sys.exit(1)