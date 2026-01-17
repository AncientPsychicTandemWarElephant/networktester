#!/usr/bin/env python3
"""
Samba Path Configuration Manager for WinTestLab
Handles dynamic discovery and user configuration of Samba paths
"""

import os
import json
import socket
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import platform

DEFAULT_SAMBA_CONFIG = {
    "samba_base_path": r"\\10.0.0.24\SharedFolder\WinTestLab",
    "auto_discovery": True,
    "fallback_to_local": True,
    "last_known_good": None,
    "discovered_paths": []
}

class SambaConfig:
    """Manages Samba path configuration with discovery and persistence"""
    
    def __init__(self, config_file: str = "samba_config.json"):
        self.config_file = Path(config_file)
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """Load configuration from file or create default"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading config: {e}")
        return DEFAULT_SAMBA_CONFIG.copy()
    
    def save_config(self) -> None:
        """Save current configuration to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def get_samba_path(self) -> str:
        """Get the configured Samba path"""
        return self.config.get("samba_base_path", DEFAULT_SAMBA_CONFIG["samba_base_path"])
    
    def set_samba_path(self, path: str) -> None:
        """Set and save the Samba path"""
        self.config["samba_base_path"] = path
        self.save_config()
    
    def test_samba_path(self, path: str) -> Tuple[bool, str]:
        """Test if a Samba path is accessible"""
        if platform.system() != 'Windows':
            return False, "Samba path testing only supported on Windows"
            
        try:
            # Convert to Windows path format
            test_path = Path(path)
            
            # Try to list the directory
            if test_path.exists():
                # Try to create a test file
                test_file = test_path / ".wintestlab_test"
                try:
                    test_file.touch()
                    test_file.unlink()
                    return True, "Path is accessible and writable"
                except:
                    return True, "Path is accessible (read-only)"
            else:
                return False, f"Path does not exist: {path}"
        except Exception as e:
            return False, f"Error accessing path: {str(e)}"
    
    def discover_samba_shares(self) -> List[str]:
        """Attempt to discover available Samba shares on the network"""
        discovered = []
        
        if platform.system() != 'Windows':
            return discovered
            
        try:
            # Common IP ranges for local networks
            ip_ranges = [
                "10.0.0.",
                "192.168.1.",
                "192.168.0.",
                "172.16.0."
            ]
            
            # Common share names
            share_names = [
                "SharedFolder",
                "shared",
                "share",
                "sambashare",
                "WinTestLab"
            ]
            
            # Get current subnet
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            subnet = '.'.join(local_ip.split('.')[:-1]) + '.'
            
            if subnet not in ip_ranges:
                ip_ranges.insert(0, subnet)
            
            # Quick scan for common IPs
            for ip_base in ip_ranges[:2]:  # Only scan first 2 ranges to be quick
                for last_octet in [1, 2, 10, 20, 21, 24, 25, 26, 100, 254]:
                    ip = f"{ip_base}{last_octet}"
                    
                    # Try to resolve hostname
                    try:
                        socket.gethostbyaddr(ip)
                        
                        # Try common share paths
                        for share in share_names:
                            test_path = f"\\\\{ip}\\{share}"
                            if self._quick_test_path(test_path):
                                discovered.append(test_path)
                                
                                # Also check for WinTestLab subfolder
                                wintest_path = f"{test_path}\\WinTestLab"
                                if self._quick_test_path(wintest_path):
                                    discovered.append(wintest_path)
                    except:
                        continue
            
            # Update config with discoveries
            self.config["discovered_paths"] = discovered
            self.save_config()
            
        except Exception as e:
            print(f"Discovery error: {e}")
            
        return discovered
    
    def _quick_test_path(self, path: str) -> bool:
        """Quick test if a path exists without hanging"""
        try:
            # Use Windows dir command with short timeout
            result = subprocess.run(
                f'cmd /c "dir "{path}" >nul 2>&1"',
                shell=True,
                timeout=1,
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False
    
    def find_best_samba_path(self) -> Optional[str]:
        """Find the best available Samba path"""
        # First try the configured path
        current = self.get_samba_path()
        is_valid, _ = self.test_samba_path(current)
        if is_valid:
            self.config["last_known_good"] = current
            self.save_config()
            return current
            
        # Try last known good
        last_good = self.config.get("last_known_good")
        if last_good:
            is_valid, _ = self.test_samba_path(last_good)
            if is_valid:
                return last_good
        
        # Try discovery if enabled
        if self.config.get("auto_discovery", True):
            print("Attempting to discover Samba shares...")
            discovered = self.discover_samba_shares()
            
            for path in discovered:
                is_valid, _ = self.test_samba_path(path)
                if is_valid:
                    print(f"Found valid Samba path: {path}")
                    self.config["last_known_good"] = path
                    self.save_config()
                    return path
        
        return None


def create_default_config():
    """Create a default samba_config.json file"""
    config = SambaConfig()
    config.save_config()
    print(f"Created default config: {config.config_file}")


if __name__ == "__main__":
    # Test the configuration
    config = SambaConfig()
    
    print("Current Samba Configuration:")
    print(f"  Path: {config.get_samba_path()}")
    
    # Test current path
    is_valid, message = config.test_samba_path(config.get_samba_path())
    print(f"  Status: {message}")
    
    # Try discovery
    print("\nDiscovering Samba shares...")
    discovered = config.discover_samba_shares()
    if discovered:
        print(f"Found {len(discovered)} shares:")
        for path in discovered:
            print(f"  - {path}")
    else:
        print("No shares discovered")
    
    # Find best path
    best = config.find_best_samba_path()
    if best:
        print(f"\nBest available path: {best}")
    else:
        print("\nNo valid Samba path found")