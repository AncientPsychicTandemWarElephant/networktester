#!/usr/bin/env python3
"""
Path Resolver for WinTestLab v4.3
Cross-platform path utilities for eliminating hardcoded paths
"""

import os
import sys
import platform
from pathlib import Path
from typing import Optional, Union, List
import logging

logger = logging.getLogger(__name__)

class PathResolver:
    """Cross-platform path resolution utilities"""
    
    def __init__(self):
        self.system = platform.system()
        self.is_windows = self.system == "Windows"
        self.is_linux = self.system == "Linux"
        self.is_macos = self.system == "Darwin"
    
    def resolve_user_data_dir(self, app_name: str = "WinTestLab") -> Path:
        """Get user data directory following platform conventions"""
        if self.is_windows:
            base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
            return base / app_name
        elif self.is_linux:
            base = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
            return base / app_name.lower()
        elif self.is_macos:
            return Path.home() / 'Library' / 'Application Support' / app_name
        else:
            return Path.home() / f'.{app_name.lower()}'
    
    def resolve_user_config_dir(self, app_name: str = "WinTestLab") -> Path:
        """Get user configuration directory following platform conventions"""
        if self.is_windows:
            base = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
            return base / app_name
        elif self.is_linux:
            base = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
            return base / app_name.lower()
        elif self.is_macos:
            return Path.home() / 'Library' / 'Preferences' / app_name
        else:
            return Path.home() / f'.{app_name.lower()}'
    
    def resolve_user_cache_dir(self, app_name: str = "WinTestLab") -> Path:
        """Get user cache directory following platform conventions"""
        if self.is_windows:
            base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
            return base / app_name / 'Cache'
        elif self.is_linux:
            base = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
            return base / app_name.lower()
        elif self.is_macos:
            return Path.home() / 'Library' / 'Caches' / app_name
        else:
            return Path.home() / f'.{app_name.lower()}' / 'cache'
    
    def resolve_user_log_dir(self, app_name: str = "WinTestLab") -> Path:
        """Get user log directory following platform conventions"""
        if self.is_windows:
            base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
            return base / app_name / 'Logs'
        elif self.is_linux:
            # Use data directory for logs on Linux
            base = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
            return base / app_name.lower() / 'logs'
        elif self.is_macos:
            return Path.home() / 'Library' / 'Logs' / app_name
        else:
            return Path.home() / f'.{app_name.lower()}' / 'logs'
    
    def resolve_system_data_dir(self, app_name: str = "WinTestLab") -> List[Path]:
        """Get system-wide data directories"""
        dirs = []
        
        if self.is_windows:
            programdata = Path(os.environ.get('PROGRAMDATA', 'C:/ProgramData'))
            dirs.extend([
                programdata / app_name,
                Path('C:/Program Files') / app_name,
                Path('C:/Program Files (x86)') / app_name
            ])
        elif self.is_linux:
            dirs.extend([
                Path('/usr/share') / app_name.lower(),
                Path('/usr/local/share') / app_name.lower(),
                Path('/opt') / app_name.lower()
            ])
        elif self.is_macos:
            dirs.extend([
                Path('/Library/Application Support') / app_name,
                Path('/Applications') / f'{app_name}.app' / 'Contents' / 'Resources'
            ])
        
        return dirs
    
    def resolve_system_config_dir(self, app_name: str = "WinTestLab") -> List[Path]:
        """Get system-wide configuration directories"""
        dirs = []
        
        if self.is_windows:
            programdata = Path(os.environ.get('PROGRAMDATA', 'C:/ProgramData'))
            dirs.append(programdata / app_name)
        elif self.is_linux:
            dirs.extend([
                Path('/etc') / app_name.lower(),
                Path('/usr/local/etc') / app_name.lower()
            ])
        elif self.is_macos:
            dirs.append(Path('/Library/Preferences') / app_name)
        
        return dirs
    
    def resolve_temp_dir(self, app_name: str = "WinTestLab", user_specific: bool = True) -> Path:
        """Get temporary directory"""
        if self.is_windows:
            base_temp = Path(os.environ.get('TEMP', Path.home() / 'AppData' / 'Local' / 'Temp'))
        else:
            base_temp = Path('/tmp')
        
        if user_specific and not self.is_windows:
            # Add user to path for multi-user systems
            username = os.getlogin() if hasattr(os, 'getlogin') else str(os.getuid())
            return base_temp / app_name.lower() / username
        else:
            return base_temp / app_name.lower()
    
    def find_executable(self, exe_name: str, search_paths: Optional[List[Path]] = None) -> Optional[Path]:
        """Find executable in system PATH and additional search paths"""
        
        # Add extension for Windows
        if self.is_windows and not exe_name.endswith('.exe'):
            exe_name += '.exe'
        
        # Search in PATH first
        for path_str in os.environ.get('PATH', '').split(os.pathsep):
            if not path_str:
                continue
            path = Path(path_str) / exe_name
            if path.is_file():
                return path.resolve()
        
        # Search in additional paths
        if search_paths:
            for search_path in search_paths:
                path = Path(search_path) / exe_name
                if path.is_file():
                    return path.resolve()
        
        return None
    
    def find_browser_executable(self, browser_name: str) -> Optional[Path]:
        """Find browser executable using platform-specific search"""
        
        if browser_name.lower() == 'chrome':
            return self._find_chrome()
        elif browser_name.lower() in ['edge', 'msedge']:
            return self._find_edge()
        elif browser_name.lower() == 'firefox':
            return self._find_firefox()
        else:
            return self.find_executable(browser_name)
    
    def _find_chrome(self) -> Optional[Path]:
        """Find Google Chrome executable"""
        if self.is_windows:
            search_paths = [
                Path('C:/Program Files/Google/Chrome/Application'),
                Path('C:/Program Files (x86)/Google/Chrome/Application'),
                Path(os.path.expandvars('%LOCALAPPDATA%/Google/Chrome/Application')),
            ]
            return self.find_executable('chrome.exe', search_paths)
        elif self.is_linux:
            return self.find_executable('google-chrome') or self.find_executable('chrome')
        elif self.is_macos:
            app_path = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
            return app_path if app_path.exists() else None
        
        return None
    
    def _find_edge(self) -> Optional[Path]:
        """Find Microsoft Edge executable"""
        if self.is_windows:
            search_paths = [
                Path('C:/Program Files (x86)/Microsoft/Edge/Application'),
                Path('C:/Program Files/Microsoft/Edge/Application'),
            ]
            return self.find_executable('msedge.exe', search_paths)
        elif self.is_linux:
            return self.find_executable('microsoft-edge') or self.find_executable('edge')
        elif self.is_macos:
            app_path = Path('/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge')
            return app_path if app_path.exists() else None
        
        return None
    
    def _find_firefox(self) -> Optional[Path]:
        """Find Mozilla Firefox executable"""
        if self.is_windows:
            search_paths = [
                Path('C:/Program Files/Mozilla Firefox'),
                Path('C:/Program Files (x86)/Mozilla Firefox'),
            ]
            return self.find_executable('firefox.exe', search_paths)
        elif self.is_linux:
            return self.find_executable('firefox')
        elif self.is_macos:
            app_path = Path('/Applications/Firefox.app/Contents/MacOS/firefox')
            return app_path if app_path.exists() else None
        
        return None
    
    def find_resource_file(self, filename: str, search_dirs: Optional[List[Path]] = None) -> Optional[Path]:
        """Find a resource file in various standard locations"""
        
        if search_dirs is None:
            search_dirs = []
        
        # Default search directories
        default_search_dirs = [
            Path.cwd(),
            Path.cwd() / 'resources',
            Path.cwd() / 'static',
            Path.cwd() / 'assets',
            Path(__file__).parent,
            Path(__file__).parent / 'resources',
        ]
        
        # Add system directories
        default_search_dirs.extend(self.resolve_system_data_dir())
        
        # Add user data directory
        default_search_dirs.append(self.resolve_user_data_dir() / 'resources')
        
        # Search all directories
        all_search_dirs = search_dirs + default_search_dirs
        
        for search_dir in all_search_dirs:
            if not search_dir.exists():
                continue
            
            file_path = search_dir / filename
            if file_path.is_file():
                logger.debug(f"Found resource file: {file_path}")
                return file_path.resolve()
        
        logger.warning(f"Resource file not found: {filename}")
        return None
    
    def ensure_dir_exists(self, path: Union[str, Path], mode: int = 0o755) -> Path:
        """Ensure directory exists with proper permissions"""
        dir_path = Path(path).resolve()
        
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            
            # Set permissions on Unix-like systems
            if not self.is_windows:
                dir_path.chmod(mode)
            
            logger.debug(f"Directory ensured: {dir_path}")
            return dir_path
            
        except Exception as e:
            logger.error(f"Cannot create directory {dir_path}: {e}")
            raise
    
    def get_safe_filename(self, filename: str) -> str:
        """Get a safe filename for the current platform"""
        # Remove/replace forbidden characters
        if self.is_windows:
            forbidden_chars = '<>:"|?*'
            for char in forbidden_chars:
                filename = filename.replace(char, '_')
            
            # Remove trailing dots and spaces (Windows limitation)
            filename = filename.rstrip('. ')
            
            # Check for reserved names
            reserved_names = {
                'CON', 'PRN', 'AUX', 'NUL',
                'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
                'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
            }
            name_without_ext = filename.split('.')[0].upper()
            if name_without_ext in reserved_names:
                filename = f"_{filename}"
        
        else:
            # Unix-like systems - mainly avoid null character and forward slash
            filename = filename.replace('\x00', '').replace('/', '_')
        
        # Ensure filename is not empty
        if not filename:
            filename = 'unnamed'
        
        return filename
    
    def get_safe_path(self, *path_parts: str) -> Path:
        """Build a safe path from parts"""
        safe_parts = [self.get_safe_filename(part) for part in path_parts]
        return Path(*safe_parts)
    
    def migrate_hardcoded_path(self, hardcoded_path: str, 
                              app_name: str = "WinTestLab") -> Optional[Path]:
        """Migrate a hardcoded path to a proper configuration-based path"""
        
        hardcoded = Path(hardcoded_path)
        
        # Try to determine what kind of path this was
        path_str = str(hardcoded).lower()
        
        # Screenshot directories
        if 'screenshot' in path_str:
            return self.resolve_user_data_dir(app_name) / 'screenshots'
        
        # Log directories  
        elif 'log' in path_str:
            return self.resolve_user_log_dir(app_name)
        
        # Config directories
        elif 'config' in path_str:
            return self.resolve_user_config_dir(app_name)
        
        # Temp directories
        elif 'temp' in path_str or 'tmp' in path_str:
            return self.resolve_temp_dir(app_name)
        
        # Resource files (JS, CSS, etc.)
        elif hardcoded.suffix in ['.js', '.css', '.html', '.json']:
            resource_file = self.find_resource_file(hardcoded.name)
            return resource_file
        
        # Data directories (fallback)
        else:
            logger.warning(f"Unknown hardcoded path type: {hardcoded_path}")
            return self.resolve_user_data_dir(app_name) / hardcoded.name
    
    def validate_path_permissions(self, path: Path, need_write: bool = True) -> bool:
        """Validate path exists and has required permissions"""
        try:
            if not path.exists():
                logger.warning(f"Path does not exist: {path}")
                return False
            
            if need_write:
                # Test write access
                if path.is_dir():
                    test_file = path / f'.test_{os.getpid()}'
                    try:
                        test_file.write_text('test')
                        test_file.unlink()
                    except Exception as e:
                        logger.error(f"No write access to {path}: {e}")
                        return False
                else:
                    if not os.access(path.parent, os.W_OK):
                        logger.error(f"No write access to parent directory of {path}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating path {path}: {e}")
            return False

# Global instance
_path_resolver: Optional[PathResolver] = None

def get_path_resolver() -> PathResolver:
    """Get global PathResolver instance"""
    global _path_resolver
    if _path_resolver is None:
        _path_resolver = PathResolver()
    return _path_resolver

# Convenience functions
def resolve_data_dir(app_name: str = "WinTestLab") -> Path:
    """Resolve user data directory"""
    return get_path_resolver().resolve_user_data_dir(app_name)

def resolve_config_dir(app_name: str = "WinTestLab") -> Path:
    """Resolve user config directory"""
    return get_path_resolver().resolve_user_config_dir(app_name)

def resolve_log_dir(app_name: str = "WinTestLab") -> Path:
    """Resolve log directory"""
    return get_path_resolver().resolve_user_log_dir(app_name)

def resolve_temp_dir(app_name: str = "WinTestLab") -> Path:
    """Resolve temporary directory"""
    return get_path_resolver().resolve_temp_dir(app_name)

def find_resource(filename: str) -> Optional[Path]:
    """Find a resource file"""
    return get_path_resolver().find_resource_file(filename)

def migrate_path(hardcoded_path: str) -> Optional[Path]:
    """Migrate a hardcoded path"""
    return get_path_resolver().migrate_hardcoded_path(hardcoded_path)

if __name__ == "__main__":
    # CLI for path resolution testing
    import argparse
    
    parser = argparse.ArgumentParser(description="WinTestLab Path Resolver")
    parser.add_argument("--show-dirs", action="store_true", 
                       help="Show all resolved directories")
    parser.add_argument("--find-resource", metavar="FILENAME",
                       help="Find a resource file")
    parser.add_argument("--find-browser", metavar="BROWSER",
                       help="Find browser executable")
    parser.add_argument("--migrate", metavar="PATH",
                       help="Migrate hardcoded path")
    
    args = parser.parse_args()
    
    resolver = PathResolver()
    
    if args.show_dirs:
        print("Platform:", resolver.system)
        print("User Data Dir:", resolver.resolve_user_data_dir())
        print("User Config Dir:", resolver.resolve_user_config_dir())
        print("User Cache Dir:", resolver.resolve_user_cache_dir())
        print("User Log Dir:", resolver.resolve_user_log_dir())
        print("Temp Dir:", resolver.resolve_temp_dir())
        print("System Data Dirs:", resolver.resolve_system_data_dir())
        print("System Config Dirs:", resolver.resolve_system_config_dir())
    
    if args.find_resource:
        result = resolver.find_resource_file(args.find_resource)
        print(f"Resource '{args.find_resource}': {result or 'Not found'}")
    
    if args.find_browser:
        result = resolver.find_browser_executable(args.find_browser)
        print(f"Browser '{args.find_browser}': {result or 'Not found'}")
    
    if args.migrate:
        result = resolver.migrate_hardcoded_path(args.migrate)
        print(f"Migrate '{args.migrate}' -> {result or 'Unable to migrate'}")