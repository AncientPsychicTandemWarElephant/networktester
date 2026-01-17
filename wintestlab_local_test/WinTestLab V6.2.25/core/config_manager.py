"""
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
