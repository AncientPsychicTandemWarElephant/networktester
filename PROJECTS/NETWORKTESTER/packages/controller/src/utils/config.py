#!/usr/bin/env python3
"""
NETWORKTESTER - Configuration Management
SOW-003 § 1: Configuration System
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

# Default configuration
DEFAULT_CONFIG: Dict[str, Any] = {
    "interface": "eth0",
    "agent_ip": "192.168.100.2",
    "agent_ssh_ip": "10.0.0.48",
    "agent_ssh_user": "ntrevean",
    "thresholds": {
        "throughput_pass": 90,
        "throughput_warn": 80,
        "latency_pass": 5,
        "latency_warn": 10,
        "jitter_pass": 2,
        "jitter_warn": 5
    },
    "test_durations": {
        "latency_count": 100,
        "throughput_seconds": 10,
        "stress_seconds": 15
    }
}

# Config directory
CONFIG_DIR = Path.home() / ".networktester"
CONFIG_FILE = CONFIG_DIR / "config.json"
RESULTS_DIR = CONFIG_DIR / "results"


def ensure_config_dir() -> None:
    """Ensure config directory exists."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> Dict[str, Any]:
    """
    Load config from file or return defaults.

    Priority:
    1. Environment variables (NETWORKTESTER_INTERFACE, NETWORKTESTER_AGENT_IP)
    2. Config file (~/.networktester/config.json)
    3. Default values
    """
    config = DEFAULT_CONFIG.copy()

    # Load from file if exists
    if CONFIG_FILE.exists():
        try:
            file_config = json.loads(CONFIG_FILE.read_text())
            config = _deep_merge(config, file_config)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load config file: {e}")

    # Override with environment variables
    if os.environ.get("NETWORKTESTER_INTERFACE"):
        config["interface"] = os.environ["NETWORKTESTER_INTERFACE"]

    if os.environ.get("NETWORKTESTER_AGENT_IP"):
        config["agent_ip"] = os.environ["NETWORKTESTER_AGENT_IP"]

    if os.environ.get("NETWORKTESTER_AGENT_SSH_IP"):
        config["agent_ssh_ip"] = os.environ["NETWORKTESTER_AGENT_SSH_IP"]

    if os.environ.get("NETWORKTESTER_AGENT_SSH_USER"):
        config["agent_ssh_user"] = os.environ["NETWORKTESTER_AGENT_SSH_USER"]

    return config


def save_config(config: Dict[str, Any]) -> bool:
    """Save config to file."""
    try:
        ensure_config_dir()
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
        return True
    except IOError as e:
        print(f"Error saving config: {e}")
        return False


def get_config() -> Dict[str, Any]:
    """Get current config (cached singleton)."""
    if not hasattr(get_config, '_cache'):
        get_config._cache = load_config()
    return get_config._cache


def reload_config() -> Dict[str, Any]:
    """Force reload config from file."""
    if hasattr(get_config, '_cache'):
        del get_config._cache
    return get_config()


def parse_serial_prefix(serial: str) -> tuple:
    """
    Parse serial input for interface prefix.
    Format: "eth1:TEST-001" -> ("eth1", "TEST-001")
    """
    if ':' in serial:
        parts = serial.split(':', 1)
        return (parts[0], parts[1])
    return (None, serial)


def _deep_merge(base: Dict, override: Dict) -> Dict:
    """Deep merge two dictionaries."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def get_results_dir() -> Path:
    """Get results directory, creating if needed."""
    ensure_config_dir()
    return RESULTS_DIR


if __name__ == "__main__":
    # Quick test
    print("Config directory:", CONFIG_DIR)
    print("Config file:", CONFIG_FILE)
    print()
    print("Current config:")
    config = load_config()
    print(json.dumps(config, indent=2))
