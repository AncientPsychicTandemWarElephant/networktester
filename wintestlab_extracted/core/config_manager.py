#!/usr/bin/env python3
"""
Configuration Manager for WinTestLab v4.3
Comprehensive configuration management system with zero hardcoded paths
"""

import os
import sys
import yaml
import json
import logging
import platform
import secrets
import asyncio
from pathlib import Path
from typing import Any, Dict, Optional, Union, List
from dataclasses import dataclass, field
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

@dataclass
class WinTestLabConfig:
    """Configuration schema with platform-agnostic defaults"""
    
    # Server settings
    server_host: str = "0.0.0.0"
    server_port: int = 8765
    
    # Paths (platform-agnostic)
    data_dir: Optional[Path] = None
    log_dir: Optional[Path] = None
    screenshot_dir: Optional[Path] = None
    config_dir: Optional[Path] = None
    resource_dir: Optional[Path] = None
    temp_dir: Optional[Path] = None
    
    # Browser settings
    browser_timeout: int = 30000
    browser_headless: bool = False
    max_browsers: int = 5
    browser_viewport_width: int = 1920
    browser_viewport_height: int = 1080
    
    # Security settings
    jwt_secret: Optional[str] = None
    enable_auth: bool = True
    max_request_size: int = 10485760  # 10MB
    
    # D3.js resources
    d3_utilities_path: Optional[Path] = None
    interaction_scripts_dir: Optional[Path] = None
    
    # Database
    database_path: Optional[Path] = None
    database_backup_dir: Optional[Path] = None
    
    # Testing
    test_timeout: int = 60
    max_queue_size: int = 100
    test_retry_count: int = 3
    
    # Windows specific
    windows_browser_paths: Dict[str, str] = field(default_factory=dict)
    windows_temp_prefix: str = "WinTestLab"
    
    # Environment
    environment: str = "development"
    debug: bool = False
    
    # Performance settings
    process_timeout: int = 300
    cleanup_interval: int = 30
    max_memory_mb: int = 2048
    
    # Logging
    log_level: str = "INFO"
    log_max_size: int = 10485760  # 10MB
    log_backup_count: int = 5

class ConfigManager:
    """Manages configuration from multiple sources with zero hardcoded paths"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config = WinTestLabConfig()
        self.system_type = platform.system()
        self._config_search_paths = []
        self._setup_platform_paths()
        self._load_configuration(config_file)
        self._resolve_paths()
        self._validate_configuration()
        
        logger.info(f"Configuration loaded for {self.system_type}")
        logger.debug(f"Config paths searched: {[str(p) for p in self._config_search_paths]}")
    
    def _setup_platform_paths(self):
        """Setup platform-specific search paths and defaults"""
        
        # Common paths (all platforms)
        self._config_search_paths = [
            Path.cwd() / "config.yaml",
            Path.cwd() / "config" / "config.yaml",
            Path.cwd() / ".wintestlab" / "config.yaml",
            Path.home() / ".wintestlab" / "config.yaml",
        ]
        
        if self.system_type == "Windows":
            self._setup_windows_paths()
        elif self.system_type == "Linux":
            self._setup_linux_paths()
        elif self.system_type == "Darwin":  # macOS
            self._setup_macos_paths()
        else:
            logger.warning(f"Unknown system type: {self.system_type}")
            self._setup_fallback_paths()
    
    def _setup_windows_paths(self):
        """Setup Windows-specific paths"""
        # Windows config search paths
        programdata = Path(os.environ.get('PROGRAMDATA', 'C:\\ProgramData'))
        appdata = Path(os.environ.get('APPDATA', ''))
        localappdata = Path(os.environ.get('LOCALAPPDATA', ''))
        
        self._config_search_paths.extend([
            programdata / "WinTestLab" / "config.yaml",
            appdata / "WinTestLab" / "config.yaml",
            localappdata / "WinTestLab" / "config.yaml"
        ])
        
        # Default directories for Windows
        if self.config.data_dir is None:
            self.config.data_dir = localappdata / "WinTestLab" / "data"
        if self.config.log_dir is None:
            self.config.log_dir = localappdata / "WinTestLab" / "logs" 
        if self.config.temp_dir is None:
            self.config.temp_dir = Path(os.environ.get('TEMP', str(localappdata / "Temp"))) / "WinTestLab"
    
    def _setup_linux_paths(self):
        """Setup Linux-specific paths"""
        self._config_search_paths.extend([
            Path("/etc/wintestlab/config.yaml"),
            Path("/usr/local/etc/wintestlab/config.yaml"),
            Path.home() / ".config" / "wintestlab" / "config.yaml"
        ])
        
        # XDG Base Directory specification
        xdg_data_home = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local' / 'share')))
        xdg_cache_home = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache')))
        
        if self.config.data_dir is None:
            self.config.data_dir = xdg_data_home / "wintestlab"
        if self.config.log_dir is None:
            self.config.log_dir = xdg_data_home / "wintestlab" / "logs"
        if self.config.temp_dir is None:
            self.config.temp_dir = xdg_cache_home / "wintestlab"
    
    def _setup_macos_paths(self):
        """Setup macOS-specific paths"""
        self._config_search_paths.extend([
            Path.home() / "Library" / "Application Support" / "WinTestLab" / "config.yaml",
            Path("/Library/Application Support/WinTestLab/config.yaml")
        ])
        
        if self.config.data_dir is None:
            self.config.data_dir = Path.home() / "Library" / "Application Support" / "WinTestLab"
        if self.config.log_dir is None:
            self.config.log_dir = Path.home() / "Library" / "Logs" / "WinTestLab"
        if self.config.temp_dir is None:
            try:
                username = os.getlogin()
            except OSError:
                username = str(os.getuid())
            self.config.temp_dir = Path("/tmp") / "wintestlab" / username
    
    def _setup_fallback_paths(self):
        """Setup fallback paths for unknown systems"""
        home = Path.home()
        if self.config.data_dir is None:
            self.config.data_dir = home / ".wintestlab" / "data"
        if self.config.log_dir is None:
            self.config.log_dir = home / ".wintestlab" / "logs"
        if self.config.temp_dir is None:
            temp_base = "/tmp" if os.name != 'nt' else os.environ.get('TEMP', str(home))
            self.config.temp_dir = Path(temp_base) / "wintestlab"
    
    def _load_configuration(self, config_file: Optional[str] = None):
        """Load configuration from multiple sources in priority order"""
        
        # 1. Load environment variables first (lowest priority for .env file)
        load_dotenv()
        
        # 2. Load from config file
        config_data = {}
        
        if config_file:
            config_path = Path(config_file)
            if config_path.exists():
                logger.info(f"Loading config from specified file: {config_path}")
                config_data = self._load_config_file(config_path)
            else:
                logger.warning(f"Specified config file not found: {config_path}")
        else:
            # Search for config file in standard locations
            for path in self._config_search_paths:
                if path.exists():
                    logger.info(f"Loading config from: {path}")
                    config_data = self._load_config_file(path)
                    break
            else:
                logger.info("No config file found, using defaults and environment variables")
        
        # 3. Override with environment variables (highest priority)
        self._apply_environment_overrides(config_data)
        
        # 4. Apply loaded configuration
        self._apply_config_data(config_data)
    
    def _load_config_file(self, path: Path) -> Dict[str, Any]:
        """Load configuration from YAML or JSON file"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                if path.suffix.lower() in ['.yaml', '.yml']:
                    return yaml.safe_load(f) or {}
                elif path.suffix.lower() == '.json':
                    return json.load(f)
                else:
                    logger.warning(f"Unknown config file format: {path}")
                    return {}
        except Exception as e:
            logger.error(f"Error loading config file {path}: {e}")
            return {}
    
    def _apply_environment_overrides(self, config_data: Dict[str, Any]):
        """Apply environment variable overrides"""
        
        env_mapping = {
            # Server settings
            'WINTESTLAB_HOST': ('server_host', str),
            'WINTESTLAB_PORT': ('server_port', int),
            
            # Paths
            'WINTESTLAB_DATA_DIR': ('data_dir', Path),
            'WINTESTLAB_LOG_DIR': ('log_dir', Path),
            'WINTESTLAB_SCREENSHOT_DIR': ('screenshot_dir', Path),
            'WINTESTLAB_CONFIG_DIR': ('config_dir', Path),
            'WINTESTLAB_RESOURCE_DIR': ('resource_dir', Path),
            'WINTESTLAB_TEMP_DIR': ('temp_dir', Path),
            
            # Security
            'WINTESTLAB_JWT_SECRET': ('jwt_secret', str),
            'WINTESTLAB_ENABLE_AUTH': ('enable_auth', lambda x: x.lower() == 'true'),
            
            # Browser settings
            'WINTESTLAB_MAX_BROWSERS': ('max_browsers', int),
            'WINTESTLAB_BROWSER_TIMEOUT': ('browser_timeout', int),
            'WINTESTLAB_BROWSER_HEADLESS': ('browser_headless', lambda x: x.lower() == 'true'),
            'WINTESTLAB_VIEWPORT_WIDTH': ('browser_viewport_width', int),
            'WINTESTLAB_VIEWPORT_HEIGHT': ('browser_viewport_height', int),
            
            # Environment
            'WINTESTLAB_ENV': ('environment', str),
            'WINTESTLAB_DEBUG': ('debug', lambda x: x.lower() == 'true'),
            
            # Database
            'WINTESTLAB_DATABASE_PATH': ('database_path', Path),
            
            # Testing
            'WINTESTLAB_TEST_TIMEOUT': ('test_timeout', int),
            'WINTESTLAB_MAX_QUEUE_SIZE': ('max_queue_size', int),
            'WINTESTLAB_TEST_RETRY_COUNT': ('test_retry_count', int),
            
            # Performance
            'WINTESTLAB_PROCESS_TIMEOUT': ('process_timeout', int),
            'WINTESTLAB_CLEANUP_INTERVAL': ('cleanup_interval', int),
            'WINTESTLAB_MAX_MEMORY_MB': ('max_memory_mb', int),
            
            # Logging
            'WINTESTLAB_LOG_LEVEL': ('log_level', str),
            'WINTESTLAB_LOG_MAX_SIZE': ('log_max_size', int),
            'WINTESTLAB_LOG_BACKUP_COUNT': ('log_backup_count', int),
        }
        
        for env_var, (config_key, converter) in env_mapping.items():
            value = os.environ.get(env_var)
            if value is not None:
                try:
                    converted_value = converter(value)
                    config_data[config_key] = converted_value
                    logger.debug(f"Environment override: {config_key} = {converted_value}")
                except Exception as e:
                    logger.error(f"Error converting environment variable {env_var}={value}: {e}")
    
    def _apply_config_data(self, config_data: Dict[str, Any]):
        """Apply configuration data to config object"""
        for key, value in config_data.items():
            if hasattr(self.config, key):
                # Skip null values for paths - let defaults be used
                if value is None and (key.endswith('_dir') or key.endswith('_path')):
                    logger.debug(f"Skipping null path config: {key}")
                    continue
                    
                # Handle Path conversion
                if key.endswith('_dir') or key.endswith('_path'):
                    if value is not None:
                        value = Path(value).expanduser().resolve()
                
                setattr(self.config, key, value)
                logger.debug(f"Config applied: {key} = {value}")
    
    def _resolve_paths(self):
        """Resolve and create all necessary paths"""
        
        # Ensure base directories exist
        base_dirs = ['data_dir', 'log_dir', 'temp_dir']
        for dir_attr in base_dirs:
            dir_path = getattr(self.config, dir_attr)
            if dir_path:
                dir_path = Path(dir_path).resolve()
                dir_path.mkdir(parents=True, exist_ok=True)
                setattr(self.config, dir_attr, dir_path)
                logger.debug(f"Created directory: {dir_path}")
        
        # Set derived paths if not explicitly configured
        if self.config.screenshot_dir is None and self.config.data_dir:
            self.config.screenshot_dir = self.config.data_dir / "screenshots"
        
        if self.config.config_dir is None and self.config.data_dir:
            self.config.config_dir = self.config.data_dir / "config"
        
        if self.config.database_backup_dir is None and self.config.data_dir:
            self.config.database_backup_dir = self.config.data_dir / "backups"
        
        if self.config.interaction_scripts_dir is None and self.config.resource_dir:
            self.config.interaction_scripts_dir = self.config.resource_dir / "scripts"
        
        # Find resource directory
        if self.config.resource_dir is None:
            self.config.resource_dir = self._find_resource_dir()
        
        # Set specific resource file paths
        if self.config.d3_utilities_path is None and self.config.resource_dir:
            self.config.d3_utilities_path = self.config.resource_dir / "d3_test_utilities.js"
        
        if self.config.database_path is None and self.config.data_dir:
            self.config.database_path = self.config.data_dir / "wintestlab.db"
        
        # Create all derived directories
        derived_dirs = [
            self.config.screenshot_dir,
            self.config.config_dir,
            self.config.database_backup_dir,
            self.config.interaction_scripts_dir
        ]
        
        for dir_path in derived_dirs:
            if dir_path:
                dir_path = Path(dir_path).resolve()
                dir_path.mkdir(parents=True, exist_ok=True)
    
    def _find_resource_dir(self) -> Path:
        """Find directory containing resource files like d3_test_utilities.js"""
        
        # Search locations for resource files
        search_paths = [
            Path.cwd(),
            Path.cwd() / "resources",
            Path.cwd() / "static",
            Path.cwd() / "assets",
            Path(__file__).parent,
            Path(__file__).parent / "resources",
            Path(__file__).parent.parent,
            Path(__file__).parent.parent / "resources"
        ]
        
        # Add system-specific paths
        if self.system_type == "Windows":
            search_paths.extend([
                Path(sys.prefix) / "share" / "wintestlab",
                Path(os.environ.get('PROGRAMFILES', '')) / "WinTestLab" / "resources"
            ])
        else:
            search_paths.extend([
                Path("/usr/share/wintestlab"),
                Path("/usr/local/share/wintestlab"),
                Path(sys.prefix) / "share" / "wintestlab"
            ])
        
        # Look for known resource files
        resource_files = ["d3_test_utilities.js", "test_utilities.js", "wintestlab.js"]
        
        for path in search_paths:
            if not path.exists():
                continue
                
            for resource_file in resource_files:
                test_file = path / resource_file
                if test_file.exists():
                    logger.info(f"Found resource directory: {path}")
                    return path.resolve()
        
        # Default to resources directory in current path
        default_resource_dir = Path.cwd() / "resources"
        default_resource_dir.mkdir(exist_ok=True)
        logger.warning(f"Resource directory not found, using default: {default_resource_dir}")
        return default_resource_dir
    
    def _validate_configuration(self):
        """Validate configuration and set secure defaults"""
        
        # Generate JWT secret if not provided and auth is enabled
        if not self.config.jwt_secret and self.config.enable_auth:
            self.config.jwt_secret = secrets.token_urlsafe(32)
            logger.info("Generated JWT secret for authentication")
        
        # Validate port range
        if not (1 <= self.config.server_port <= 65535):
            logger.warning(f"Invalid port {self.config.server_port}, using default 8765")
            self.config.server_port = 8765
        
        # Validate timeout values
        if self.config.browser_timeout < 1000:
            logger.warning(f"Browser timeout too low ({self.config.browser_timeout}), setting to 10000ms")
            self.config.browser_timeout = 10000
        
        if self.config.test_timeout < 10:
            logger.warning(f"Test timeout too low ({self.config.test_timeout}), setting to 60s")
            self.config.test_timeout = 60
        
        # Validate browser limits
        if self.config.max_browsers < 1:
            self.config.max_browsers = 1
        elif self.config.max_browsers > 20:
            logger.warning(f"Max browsers too high ({self.config.max_browsers}), limiting to 20")
            self.config.max_browsers = 20
        
        # Validate paths exist or can be created
        critical_paths = [
            ('data_dir', self.config.data_dir),
            ('log_dir', self.config.log_dir),
            ('temp_dir', self.config.temp_dir)
        ]
        
        for name, path in critical_paths:
            if path:
                try:
                    path.mkdir(parents=True, exist_ok=True)
                    # Test write access
                    test_file = path / f".test_{os.getpid()}"
                    test_file.write_text("test")
                    test_file.unlink()
                except Exception as e:
                    logger.error(f"Cannot create or write to {name} ({path}): {e}")
                    raise ConfigurationError(f"Invalid {name}: {path}")
        
        # Warn about missing resource files
        if self.config.d3_utilities_path and not self.config.d3_utilities_path.exists():
            logger.warning(f"D3 utilities file not found: {self.config.d3_utilities_path}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return getattr(self.config, key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value at runtime"""
        if hasattr(self.config, key):
            setattr(self.config, key, value)
            logger.debug(f"Runtime config change: {key} = {value}")
        else:
            logger.warning(f"Unknown config key: {key}")
    
    def get_path(self, key: str) -> Optional[Path]:
        """Get a path configuration value as Path object"""
        value = self.get(key)
        return Path(value) if value is not None else None
    
    def to_dict(self) -> Dict[str, Any]:
        """Export configuration as dictionary"""
        result = {}
        for key, value in self.config.__dict__.items():
            if isinstance(value, Path):
                result[key] = str(value)
            else:
                result[key] = value
        return result
    
    def save(self, path: Optional[Union[str, Path]] = None):
        """Save current configuration to file"""
        if not path:
            path = self.config.config_dir / "config.yaml"
        
        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        config_dict = self.to_dict()
        
        # Add metadata
        config_dict['_metadata'] = {
            'generated_by': 'WinTestLab Configuration Manager',
            'platform': self.system_type,
            'version': '4.3',
            'created_at': str(Path().resolve())
        }
        
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            logger.info(f"Configuration saved to: {config_path}")
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            raise
    
    async def load(self, config_file: Optional[str] = None):
        """Async wrapper for loading configuration"""
        await asyncio.sleep(0)  # Make it truly async
        self._load_configuration(config_file)
        return self
    
    async def save_async(self, path: Optional[Union[str, Path]] = None):
        """Async wrapper for saving configuration"""
        await asyncio.sleep(0)  # Make it truly async
        self.save(path)
    
    def reload(self, config_file: Optional[str] = None):
        """Reload configuration from sources"""
        logger.info("Reloading configuration...")
        self._load_configuration(config_file)
        self._resolve_paths()
        self._validate_configuration()
        logger.info("Configuration reloaded successfully")

class ConfigurationError(Exception):
    """Configuration-related errors"""
    pass

# Global configuration instance
_config_manager: Optional[ConfigManager] = None

def get_config() -> ConfigManager:
    """Get global configuration instance"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager

def init_config(config_file: Optional[str] = None) -> ConfigManager:
    """Initialize global configuration with optional config file"""
    global _config_manager
    _config_manager = ConfigManager(config_file)
    return _config_manager

def reset_config():
    """Reset global configuration (useful for testing)"""
    global _config_manager
    _config_manager = None

# Convenience functions for common configuration access patterns
def get_data_dir() -> Path:
    """Get data directory path"""
    return get_config().config.data_dir

def get_log_dir() -> Path:
    """Get log directory path"""
    return get_config().config.log_dir

def get_screenshot_dir() -> Path:
    """Get screenshot directory path"""
    return get_config().config.screenshot_dir

def get_resource_path(filename: str) -> Path:
    """Get path to a resource file"""
    config = get_config()
    return config.config.resource_dir / filename

def get_d3_utilities_path() -> Path:
    """Get path to D3 utilities JavaScript file"""
    return get_config().config.d3_utilities_path

def is_debug_mode() -> bool:
    """Check if debug mode is enabled"""
    return get_config().config.debug

def is_production() -> bool:
    """Check if running in production environment"""
    return get_config().config.environment == "production"

if __name__ == "__main__":
    # CLI for configuration management
    import argparse
    
    parser = argparse.ArgumentParser(description="WinTestLab Configuration Manager")
    parser.add_argument("--config", help="Path to configuration file")
    parser.add_argument("--show", action="store_true", help="Show current configuration")
    parser.add_argument("--save", help="Save configuration to file")
    parser.add_argument("--validate", action="store_true", help="Validate configuration")
    
    args = parser.parse_args()
    
    # Setup basic logging
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    try:
        config_manager = ConfigManager(args.config)
        
        if args.show:
            print(yaml.dump(config_manager.to_dict(), default_flow_style=False, indent=2))
        
        if args.save:
            config_manager.save(args.save)
            print(f"Configuration saved to: {args.save}")
        
        if args.validate:
            print("Configuration validation passed")
    
    except Exception as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)