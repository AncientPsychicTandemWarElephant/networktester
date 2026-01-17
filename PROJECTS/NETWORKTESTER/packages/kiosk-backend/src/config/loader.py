"""Network configuration loader with JSON file support.

SOW-094: Original externalization
SOW-105: Simplified to single JSON config file

Provides centralized access to deployment configuration with:
- JSON file loading from config/config.json
- Environment variable overrides
- Cache invalidation for hot-reload
- MAC address lookup for USB-ETH adapter detection

Environment Variables:
    CONFIG_PATH: Path to custom JSON config file
    AGENT_IP: Override agent IP address (highest priority)
    AGENT_PORT: Override agent port (highest priority)
"""

import json
import os
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Default path relative to this file's location
# src/config/loader.py -> config/config.json
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "config.json"
CONFIG_PATH = Path(os.getenv("CONFIG_PATH", str(DEFAULT_CONFIG_PATH)))

# Cache for loaded config
_config_cache: Optional[dict] = None


def load_config() -> dict:
    """Load config from JSON file with caching.

    Returns:
        dict: Complete configuration, empty dict if file not found
    """
    global _config_cache
    if _config_cache is not None:
        return _config_cache

    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH) as f:
                _config_cache = json.load(f)
                logger.info(f"Loaded config from {CONFIG_PATH}")
                return _config_cache
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
    else:
        logger.warning(f"Config file not found at {CONFIG_PATH}, using defaults")

    _config_cache = {}
    return _config_cache


def clear_config_cache() -> None:
    """Clear cached config - call when config file changes."""
    global _config_cache
    _config_cache = None
    logger.info("Config cache cleared")


def reload_config() -> dict:
    """Force reload config from disk.

    Returns:
        dict: Freshly loaded configuration
    """
    clear_config_cache()
    return load_config()


# =============================================================================
# Agent Configuration
# =============================================================================

def get_agent_ip() -> str:
    """Get the Agent IP address.

    Priority: AGENT_IP env var > config.json > default

    Returns:
        str: Agent IP address
    """
    # Environment variable override (highest priority)
    env_ip = os.getenv("AGENT_IP")
    if env_ip:
        return env_ip
    return load_config().get("network", {}).get("agent", {}).get("ip", "10.42.0.51")


def get_agent_port() -> int:
    """Get the Agent HTTP port.

    Priority: AGENT_PORT env var > config.json > default (8080)

    Returns:
        int: Agent port number
    """
    # Environment variable override (highest priority)
    env_port = os.getenv("AGENT_PORT")
    if env_port:
        return int(env_port)
    return load_config().get("network", {}).get("agent", {}).get("port", 8080)


def get_agent_iperf3_port() -> int:
    """Get the Agent iperf3 server port.

    Returns:
        int: iperf3 port number (default: 5201)
    """
    return load_config().get("network", {}).get("agent", {}).get("iperf3Port", 5201)


def get_agent_url() -> str:
    """Get the complete Agent base URL.

    Returns:
        str: Agent URL (e.g., http://10.42.0.51:8080)
    """
    return f"http://{get_agent_ip()}:{get_agent_port()}"


# =============================================================================
# Controller Configuration
# =============================================================================

def get_controller_ip() -> str:
    """Get the Controller IP address.

    Priority: CONTROLLER_IP env var > config.json > default

    Returns:
        str: Controller IP address
    """
    env_ip = os.getenv("CONTROLLER_IP")
    if env_ip:
        return env_ip
    return load_config().get("network", {}).get("controller", {}).get("ip", "10.42.0.50")


# =============================================================================
# Channel Configuration
# =============================================================================

def get_channel_config(channel: str) -> dict:
    """Get configuration for a specific channel.

    Args:
        channel: Channel name (e.g., "CH 1", "DIAG")

    Returns:
        dict: Channel configuration or empty dict if not found
    """
    return load_config().get("network", {}).get("channels", {}).get(channel, {})


def get_channel_by_mac(mac: str) -> Optional[str]:
    """Find channel name by MAC address.

    Used for USB-ETH adapter detection during interface discovery.

    Args:
        mac: MAC address to look up (case-insensitive)

    Returns:
        str: Channel name (e.g., "CH 2") or None if not found
    """
    channels = load_config().get("network", {}).get("channels", {})
    mac_lower = mac.lower()
    for channel_name, channel_config in channels.items():
        if channel_config.get("mac", "").lower() == mac_lower:
            return channel_name
    return None


def get_channel_ip(channel: str) -> Optional[str]:
    """Get IP address for a specific channel.

    Args:
        channel: Channel name (e.g., "CH 1")

    Returns:
        str: IP address or None if not found
    """
    return get_channel_config(channel).get("ip")


def get_channel_interface(channel: str) -> Optional[str]:
    """Get interface name for a specific channel.

    Args:
        channel: Channel name (e.g., "CH 1")

    Returns:
        str: Interface name (e.g., "eth1") or None if not found
    """
    return get_channel_config(channel).get("interface")


def get_all_channels() -> dict:
    """Get all channel configurations.

    Returns:
        dict: All channels keyed by channel name
    """
    return load_config().get("network", {}).get("channels", {})


def get_auto_configure_on_boot() -> bool:
    """Check if interfaces should be auto-configured on boot.

    Returns:
        bool: True if auto-configuration is enabled
    """
    return load_config().get("network", {}).get("autoConfigureOnBoot", True)


# =============================================================================
# Known Devices
# =============================================================================

def get_known_devices() -> list:
    """Get list of known devices for network scan.

    Returns:
        list: Array of device objects with name, ip, type, protocol, ports
    """
    return load_config().get("knownDevices", [])


# =============================================================================
# Systems Under Test
# =============================================================================

def get_systems_under_test() -> list:
    """Get list of systems under test for interference test.

    Returns:
        list: Array of system objects with id, label, ip, protocol
    """
    return load_config().get("systemsUnderTest", [])


# =============================================================================
# Defaults
# =============================================================================

def get_default(key: str, fallback=None):
    """Get a default value from config.

    Args:
        key: Key name (e.g., "linkSpeedMbps", "testDurationSeconds")
        fallback: Value to return if key not found

    Returns:
        Value from config or fallback
    """
    return load_config().get("defaults", {}).get(key, fallback)


def get_link_speed_mbps() -> int:
    """Get default link speed in Mbps."""
    return get_default("linkSpeedMbps", 1000)


def get_test_duration_seconds() -> int:
    """Get default test duration in seconds."""
    return get_default("testDurationSeconds", 300)


def get_throughput_threshold_mbps() -> int:
    """Get default throughput threshold in Mbps."""
    return get_default("throughputThresholdMbps", 900)
