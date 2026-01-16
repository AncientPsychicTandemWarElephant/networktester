"""Configuration and preset management service."""

import json
import logging
import os
from typing import Optional, Any

# SOW-094: Import centralized config for defaults
from ..config.loader import (
    DEFAULT_AGENT_IP,
    DEFAULT_AGENT_PORT,
    get_agent_ip as config_get_agent_ip,
    get_agent_url as config_get_agent_url,
)

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Raised when configuration operation fails."""

    pass


class ConfigService:
    """Manages configuration and test presets.

    Handles loading, saving, and validating configuration.
    """

    # SOW-094: Use centralized defaults
    DEFAULT_CONFIG = {
        "agent": {
            "ip": DEFAULT_AGENT_IP,
            "port": DEFAULT_AGENT_PORT,
        },
        "defaults": {
            "test_duration_seconds": 10,
            "throughput_threshold_mbps": 900,
            "parallel_streams": 4,
        },
        "ports": {
            "tether": {"enabled": True, "interface": "eth0"},
            "port1": {"enabled": True, "interface": "eth1"},
            "port2": {"enabled": True, "interface": "eth2"},
            "port3": {"enabled": True, "interface": "eth3"},
            "port4": {"enabled": True, "interface": "eth4"},
            "port5": {"enabled": True, "interface": "eth5"},
        },
    }

    def __init__(self, config_dir: Optional[str] = None):
        """Initialize config service.

        Args:
            config_dir: Configuration directory path
        """
        if config_dir is None:
            # Default to config directory relative to package
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            config_dir = os.path.join(base_dir, "config")

        self._config_dir = config_dir
        self._config_file = os.path.join(config_dir, "settings.json")
        self._presets_file = os.path.join(config_dir, "presets.json")
        self._config: dict[str, Any] = {}
        self._presets: list[dict[str, Any]] = []

        self._ensure_config_dir()
        self._load_config()
        self._load_presets()

    def _ensure_config_dir(self) -> None:
        """Ensure configuration directory exists."""
        os.makedirs(self._config_dir, exist_ok=True)

    def _load_config(self) -> None:
        """Load configuration from file."""
        try:
            if os.path.exists(self._config_file):
                with open(self._config_file, "r") as f:
                    self._config = json.load(f)
            else:
                self._config = self.DEFAULT_CONFIG.copy()
                self._save_config()
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self._config = self.DEFAULT_CONFIG.copy()

    def _save_config(self) -> None:
        """Save configuration to file."""
        try:
            with open(self._config_file, "w") as f:
                json.dump(self._config, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
            raise ConfigError(f"Failed to save configuration: {e}")

    def _load_presets(self) -> None:
        """Load presets from file."""
        try:
            if os.path.exists(self._presets_file):
                with open(self._presets_file, "r") as f:
                    self._presets = json.load(f)
            else:
                self._presets = self._get_default_presets()
                self._save_presets()
        except Exception as e:
            logger.error(f"Failed to load presets: {e}")
            self._presets = self._get_default_presets()

    def _save_presets(self) -> None:
        """Save presets to file."""
        try:
            with open(self._presets_file, "w") as f:
                json.dump(self._presets, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save presets: {e}")
            raise ConfigError(f"Failed to save presets: {e}")

    def _get_default_presets(self) -> list[dict[str, Any]]:
        """Get default test presets.

        Returns:
            list: Default presets
        """
        return [
            {
                "id": "quick_production",
                "name": "Quick Production Test",
                "test_type": "production",
                "config": {
                    "ports": ["tether", "port1", "port2", "port3"],
                    "test_duration_seconds": 5,
                    "throughput_threshold_mbps": 900,
                },
            },
            {
                "id": "full_production",
                "name": "Full Production Test",
                "test_type": "production",
                "config": {
                    "ports": ["tether", "port1", "port2", "port3", "port4", "port5"],
                    "test_duration_seconds": 10,
                    "throughput_threshold_mbps": 900,
                },
            },
            {
                "id": "standard_load",
                "name": "Standard Load Test",
                "test_type": "load",
                "config": {
                    "traffic_type": "udp",
                    "duration_seconds": 120,
                    "parallel_streams": 4,
                    "ports": ["tether", "port1", "port2", "port3"],
                },
            },
        ]

    def get_config(self) -> dict[str, Any]:
        """Get current configuration.

        Returns:
            dict: Configuration
        """
        return self._config.copy()

    def get_agent_config(self) -> dict[str, Any]:
        """Get Agent connection configuration.

        Returns:
            dict: Agent config
        """
        return self._config.get("agent", self.DEFAULT_CONFIG["agent"])

    def get_agent_ip(self) -> str:
        """Get the Agent IP address.

        Returns:
            str: Agent IP address
        """
        return self.get_agent_config().get("ip", self.DEFAULT_CONFIG["agent"]["ip"])

    def get_agent_url(self) -> str:
        """Get the Agent base URL.

        Returns:
            str: Agent URL (e.g., http://10.42.0.51:8080)
        """
        config = self.get_agent_config()
        ip = config.get("ip", self.DEFAULT_CONFIG["agent"]["ip"])
        port = config.get("port", self.DEFAULT_CONFIG["agent"]["port"])
        return f"http://{ip}:{port}"

    def get_defaults(self) -> dict[str, Any]:
        """Get default test settings.

        Returns:
            dict: Default settings
        """
        return self._config.get("defaults", self.DEFAULT_CONFIG["defaults"])

    def update_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        """Update configuration.

        Args:
            updates: Configuration updates

        Returns:
            dict: Updated configuration

        Raises:
            ConfigError: If update fails
        """
        # Apply updates
        if "agent_ip" in updates:
            if "agent" not in self._config:
                self._config["agent"] = {}
            self._config["agent"]["ip"] = updates["agent_ip"]

        if "agent_port" in updates:
            if "agent" not in self._config:
                self._config["agent"] = {}
            self._config["agent"]["port"] = updates["agent_port"]

        if "default_test_duration" in updates:
            if "defaults" not in self._config:
                self._config["defaults"] = {}
            self._config["defaults"]["test_duration_seconds"] = updates["default_test_duration"]

        if "default_threshold_mbps" in updates:
            if "defaults" not in self._config:
                self._config["defaults"] = {}
            self._config["defaults"]["throughput_threshold_mbps"] = updates["default_threshold_mbps"]

        self._save_config()
        return self._config.copy()

    def get_presets(self) -> list[dict[str, Any]]:
        """Get all test presets.

        Returns:
            list: Presets
        """
        return self._presets.copy()

    def get_preset(self, preset_id: str) -> Optional[dict[str, Any]]:
        """Get a specific preset.

        Args:
            preset_id: Preset identifier

        Returns:
            dict: Preset or None
        """
        for preset in self._presets:
            if preset["id"] == preset_id:
                return preset
        return None

    def create_preset(
        self,
        name: str,
        test_type: str,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a new preset.

        Args:
            name: Preset name
            test_type: Type of test
            config: Test configuration

        Returns:
            dict: Created preset

        Raises:
            ConfigError: If creation fails
        """
        preset_id = name.lower().replace(" ", "_")

        # Check for duplicate
        if any(p["id"] == preset_id for p in self._presets):
            raise ConfigError(f"Preset '{preset_id}' already exists")

        preset = {
            "id": preset_id,
            "name": name,
            "test_type": test_type,
            "config": config,
        }

        self._presets.append(preset)
        self._save_presets()
        return preset

    def delete_preset(self, preset_id: str) -> bool:
        """Delete a preset.

        Args:
            preset_id: Preset identifier

        Returns:
            bool: True if deleted
        """
        for i, preset in enumerate(self._presets):
            if preset["id"] == preset_id:
                del self._presets[i]
                self._save_presets()
                return True
        return False


# Singleton instance
_config_service: Optional[ConfigService] = None


def get_config_service() -> ConfigService:
    """Get global config service instance.

    Returns:
        ConfigService: Singleton instance
    """
    global _config_service
    if _config_service is None:
        _config_service = ConfigService()
    return _config_service
