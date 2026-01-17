#!/usr/bin/env python3
"""
Windows Configuration Module for WinTestLab v4.2
Provides Windows-specific configurations and system integration
"""

import os
import sys
import json
import logging
import winreg
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class BrowserInfo:
    """Information about an installed browser"""
    name: str
    path: str
    version: str = ""
    is_available: bool = True

@dataclass
class SystemInfo:
    """Windows system information"""
    os_version: str
    is_64bit: bool
    user_has_admin: bool
    temp_dir: str
    long_path_support: bool

class WindowsConfig:
    """Windows-specific configuration and system detection"""
    
    def __init__(self):
        self.system_info = self._get_system_info()
        self.browsers = self._detect_browsers()
        self.firewall_rules = []
        
    def _get_system_info(self) -> SystemInfo:
        """Get Windows system information"""
        try:
            import platform
            import ctypes
            
            os_version = platform.platform()
            is_64bit = platform.machine().endswith('64')
            
            # Check if user has admin privileges
            try:
                user_has_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            except:
                user_has_admin = False
            
            # Get temp directory
            temp_dir = os.environ.get('TEMP', os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Temp'))
            
            # Check for long path support (Windows 10 1607+)
            long_path_support = self._check_long_path_support()
            
            return SystemInfo(
                os_version=os_version,
                is_64bit=is_64bit,
                user_has_admin=user_has_admin,
                temp_dir=temp_dir,
                long_path_support=long_path_support
            )
            
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return SystemInfo(
                os_version="Unknown",
                is_64bit=True,
                user_has_admin=False,
                temp_dir=os.path.expanduser('~'),
                long_path_support=False
            )
    
    def _check_long_path_support(self) -> bool:
        """Check if Windows long path support is enabled"""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\FileSystem"
            )
            value, _ = winreg.QueryValueEx(key, "LongPathsEnabled")
            winreg.CloseKey(key)
            return bool(value)
        except:
            return False
    
    def _detect_browsers(self) -> Dict[str, BrowserInfo]:
        """Detect installed browsers on Windows"""
        browsers = {}
        
        # Chrome detection
        chrome_info = self._detect_chrome()
        if chrome_info:
            browsers['chrome'] = chrome_info
        
        # Edge detection
        edge_info = self._detect_edge()
        if edge_info:
            browsers['edge'] = edge_info
        
        # Firefox detection
        firefox_info = self._detect_firefox()
        if firefox_info:
            browsers['firefox'] = firefox_info
        
        return browsers
    
    def _detect_chrome(self) -> Optional[BrowserInfo]:
        """Detect Google Chrome installation"""
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe")
        ]
        
        for path in chrome_paths:
            if os.path.exists(path):
                version = self._get_chrome_version(path)
                return BrowserInfo(
                    name="Google Chrome",
                    path=path,
                    version=version,
                    is_available=True
                )
        
        # Try registry detection
        try:
            chrome_path = self._get_browser_from_registry("chrome")
            if chrome_path and os.path.exists(chrome_path):
                version = self._get_chrome_version(chrome_path)
                return BrowserInfo(
                    name="Google Chrome",
                    path=chrome_path,
                    version=version,
                    is_available=True
                )
        except Exception as e:
            logger.debug(f"Chrome registry detection failed: {e}")
        
        return None
    
    def _detect_edge(self) -> Optional[BrowserInfo]:
        """Detect Microsoft Edge installation"""
        edge_paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            os.path.expandvars(r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe")
        ]
        
        for path in edge_paths:
            if os.path.exists(path):
                version = self._get_edge_version(path)
                return BrowserInfo(
                    name="Microsoft Edge",
                    path=path,
                    version=version,
                    is_available=True
                )
        
        return None
    
    def _detect_firefox(self) -> Optional[BrowserInfo]:
        """Detect Mozilla Firefox installation"""
        firefox_paths = [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
            os.path.expandvars(r"%PROGRAMFILES%\Mozilla Firefox\firefox.exe"),
            os.path.expandvars(r"%PROGRAMFILES(X86)%\Mozilla Firefox\firefox.exe")
        ]
        
        for path in firefox_paths:
            if os.path.exists(path):
                return BrowserInfo(
                    name="Mozilla Firefox",
                    path=path,
                    version="",
                    is_available=True
                )
        
        return None
    
    def _get_browser_from_registry(self, browser_name: str) -> Optional[str]:
        """Get browser path from Windows registry"""
        registry_paths = {
            "chrome": [
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
                r"SOFTWARE\Google\Chrome\BLBeacon"
            ],
            "edge": [
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe",
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe"
            ]
        }
        
        if browser_name not in registry_paths:
            return None
        
        for reg_path in registry_paths[browser_name]:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path)
                if "App Paths" in reg_path:
                    path, _ = winreg.QueryValueEx(key, "")
                else:
                    path, _ = winreg.QueryValueEx(key, "version")
                    # Extract path from version string
                    if path and os.path.exists(path):
                        path = os.path.dirname(path) + "\\chrome.exe"
                winreg.CloseKey(key)
                
                if path and os.path.exists(path):
                    return path
            except Exception:
                continue
        
        return None
    
    def _get_chrome_version(self, chrome_path: str) -> str:
        """Get Chrome version from executable"""
        try:
            import win32api
            info = win32api.GetFileVersionInfo(chrome_path, "\\")
            ms = info['FileVersionMS']
            ls = info['FileVersionLS']
            version = f"{win32api.HIWORD(ms)}.{win32api.LOWORD(ms)}.{win32api.HIWORD(ls)}.{win32api.LOWORD(ls)}"
            return version
        except:
            # Fallback method
            try:
                result = subprocess.run([chrome_path, "--version"], 
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    return result.stdout.strip().split()[-1]
            except:
                pass
        return "Unknown"
    
    def _get_edge_version(self, edge_path: str) -> str:
        """Get Edge version from executable"""
        try:
            import win32api
            info = win32api.GetFileVersionInfo(edge_path, "\\")
            ms = info['FileVersionMS']
            ls = info['FileVersionLS']
            version = f"{win32api.HIWORD(ms)}.{win32api.LOWORD(ms)}.{win32api.HIWORD(ls)}.{win32api.LOWORD(ls)}"
            return version
        except:
            return "Unknown"
    
    def get_preferred_browser(self) -> Optional[BrowserInfo]:
        """Get the preferred browser for testing"""
        # Priority: Chrome > Edge > Firefox
        for browser_name in ['chrome', 'edge', 'firefox']:
            if browser_name in self.browsers:
                return self.browsers[browser_name]
        return None
    
    def get_browser_args(self, browser_name: str, fullscreen: bool = False) -> List[str]:
        """Get Windows-specific browser arguments"""
        base_args = [
            '--disable-blink-features=AutomationControlled',
            '--disable-extensions',
            '--disable-plugins',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-gpu-sandbox',
            '--disable-software-rasterizer',
            '--disable-background-timer-throttling',
            '--disable-backgrounding-occluded-windows',
            '--disable-renderer-backgrounding',
            '--disable-features=TranslateUI',
            '--disable-ipc-flooding-protection'
        ]
        
        if fullscreen:
            base_args.extend([
                '--start-fullscreen',
                '--kiosk'
            ])
        
        # Browser-specific arguments
        if browser_name == 'edge':
            base_args.extend([
                '--edge-kiosk-type=fullscreen' if fullscreen else '--edge-kiosk-type=normal'
            ])
        
        return base_args
    
    def check_requirements(self) -> Dict[str, bool]:
        """Check Windows-specific requirements"""
        requirements = {
            'browsers_available': len(self.browsers) > 0,
            'preferred_browser': self.get_preferred_browser() is not None,
            'python_version': sys.version_info >= (3, 8),
            'long_path_support': self.system_info.long_path_support,
            'temp_dir_writable': os.access(self.system_info.temp_dir, os.W_OK),
            'admin_privileges': self.system_info.user_has_admin
        }
        
        return requirements
    
    def get_recommended_settings(self) -> Dict[str, any]:
        """Get recommended settings for Windows"""
        settings = {
            'max_browsers': 3 if self.system_info.is_64bit else 2,
            'max_age_seconds': 300,
            'max_idle_seconds': 60,
            'cleanup_interval': 30,
            'timeout_multiplier': 1.5,  # Windows can be slower
            'use_long_paths': self.system_info.long_path_support,
            'preferred_browser': self.get_preferred_browser().name if self.get_preferred_browser() else 'chrome',
            'temp_directory': self.system_info.temp_dir
        }
        
        return settings
    
    def setup_environment(self) -> bool:
        """Setup Windows environment for optimal performance"""
        try:
            # Set environment variables for better performance
            os.environ['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(
                self.system_info.temp_dir, 'playwright_browsers'
            )
            
            # Disable Windows Error Reporting for crashed browsers
            os.environ['WER_RUNTIME_EXCEPTION_DEBUGGER_DISABLED'] = '1'
            
            # Set process priority
            try:
                import psutil
                current_process = psutil.Process()
                current_process.nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
            except:
                pass
            
            return True
            
        except Exception as e:
            logger.error(f"Error setting up Windows environment: {e}")
            return False
    
    def get_safe_temp_path(self, filename: str) -> str:
        """Get a safe temporary file path that handles Windows limitations"""
        # Remove forbidden characters
        forbidden_chars = '<>:"|?*'
        safe_filename = filename
        for char in forbidden_chars:
            safe_filename = safe_filename.replace(char, '_')
        
        # Ensure path length is reasonable
        temp_path = os.path.join(self.system_info.temp_dir, 'wintestlab', safe_filename)
        
        if len(temp_path) > 250 and not self.system_info.long_path_support:
            # Use short path
            import hashlib
            hash_suffix = hashlib.md5(safe_filename.encode()).hexdigest()[:8]
            safe_filename = f"wtl_{hash_suffix}.tmp"
            temp_path = os.path.join(self.system_info.temp_dir, safe_filename)
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(temp_path), exist_ok=True)
        
        return temp_path
    
    def save_config(self, config_path: str = None) -> bool:
        """Save configuration to file"""
        if not config_path:
            config_path = os.path.join(
                os.path.dirname(__file__), 
                'wintestlab_windows_config.json'
            )
        
        try:
            config_data = {
                'system_info': {
                    'os_version': self.system_info.os_version,
                    'is_64bit': self.system_info.is_64bit,
                    'user_has_admin': self.system_info.user_has_admin,
                    'temp_dir': self.system_info.temp_dir,
                    'long_path_support': self.system_info.long_path_support
                },
                'browsers': {
                    name: {
                        'name': info.name,
                        'path': info.path,
                        'version': info.version,
                        'is_available': info.is_available
                    }
                    for name, info in self.browsers.items()
                },
                'recommended_settings': self.get_recommended_settings(),
                'requirements_check': self.check_requirements()
            }
            
            with open(config_path, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info(f"Windows configuration saved to {config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False

# Global instance
_windows_config: Optional[WindowsConfig] = None

def get_windows_config() -> WindowsConfig:
    """Get global Windows configuration instance"""
    global _windows_config
    if _windows_config is None:
        _windows_config = WindowsConfig()
    return _windows_config

def is_windows() -> bool:
    """Check if running on Windows"""
    return sys.platform == 'win32'

def require_windows():
    """Decorator to ensure function only runs on Windows"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if not is_windows():
                raise RuntimeError("This function requires Windows")
            return func(*args, **kwargs)
        return wrapper
    return decorator