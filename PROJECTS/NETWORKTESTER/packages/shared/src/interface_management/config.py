"""Configuration models for interface management."""

import json
import logging
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional, Any

logger = logging.getLogger(__name__)


DEFAULT_CONFIG_PATH = "~/.networktester/interface-config.json"


@dataclass
class InterfaceEntry:
    """Configuration for a single network interface."""

    name: str
    type: str  # "builtin" or "usb-eth"
    ip: str
    netmask: str = "255.255.255.0"
    namespace: Optional[str] = None
    logical_port: str = ""
    enabled: bool = True
    usb_path: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {k: v for k, v in asdict(self).items() if v is not None}

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> "InterfaceEntry":
        """Create from dictionary."""
        return cls(
            name=name,
            type=data.get("type", "unknown"),
            ip=data.get("ip", ""),
            netmask=data.get("netmask", "255.255.255.0"),
            namespace=data.get("namespace"),
            logical_port=data.get("logical_port", name),
            enabled=data.get("enabled", True),
            usb_path=data.get("usb_path"),
        )


@dataclass
class InterfaceConfig:
    """Complete interface configuration."""

    interfaces: dict[str, InterfaceEntry] = field(default_factory=dict)
    agent_ip: str = "10.42.0.51"
    agent_port: int = 8080
    iperf3_base_port: int = 5201

    def get_interface(self, name: str) -> Optional[InterfaceEntry]:
        """Get interface by name."""
        return self.interfaces.get(name)

    def get_interface_for_port(self, logical_port: str) -> Optional[InterfaceEntry]:
        """Get interface for a logical port name."""
        for iface in self.interfaces.values():
            if iface.logical_port == logical_port:
                return iface
        return None

    def get_enabled_interfaces(self) -> list[InterfaceEntry]:
        """Get all enabled interfaces."""
        return [i for i in self.interfaces.values() if i.enabled]

    def get_namespaced_interfaces(self) -> list[InterfaceEntry]:
        """Get interfaces that use namespaces."""
        return [i for i in self.interfaces.values() if i.namespace is not None]

    def get_logical_ports(self) -> list[str]:
        """Get list of all logical port names."""
        return [i.logical_port for i in self.interfaces.values() if i.enabled]

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "interfaces": {
                name: iface.to_dict()
                for name, iface in self.interfaces.items()
            },
            "agent_ip": self.agent_ip,
            "agent_port": self.agent_port,
            "iperf3_base_port": self.iperf3_base_port,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InterfaceConfig":
        """Create from dictionary."""
        interfaces = {}
        for name, iface_data in data.get("interfaces", {}).items():
            interfaces[name] = InterfaceEntry.from_dict(name, iface_data)

        return cls(
            interfaces=interfaces,
            agent_ip=data.get("agent_ip", "10.42.0.51"),
            agent_port=data.get("agent_port", 8080),
            iperf3_base_port=data.get("iperf3_base_port", 5201),
        )


def get_default_config() -> InterfaceConfig:
    """Get default interface configuration.

    Returns:
        InterfaceConfig: Default configuration
    """
    return InterfaceConfig(
        interfaces={
            "eth0": InterfaceEntry(
                name="eth0",
                type="builtin",
                ip="10.42.0.50",
                namespace=None,
                logical_port="tether",
            ),
            "eth1": InterfaceEntry(
                name="eth1",
                type="usb-eth",
                ip="10.42.0.54",
                namespace="ns-eth1",
                logical_port="port1",
                usb_path="1-1.2",
            ),
            "eth2": InterfaceEntry(
                name="eth2",
                type="usb-eth",
                ip="10.42.0.52",
                namespace="ns-eth2",
                logical_port="port2",
                usb_path="1-1.3",
            ),
            "eth3": InterfaceEntry(
                name="eth3",
                type="usb-eth",
                ip="10.42.0.53",
                namespace="ns-eth3",
                logical_port="port3",
                usb_path="1-1.4",
            ),
            "eth4": InterfaceEntry(
                name="eth4",
                type="usb-eth",
                ip="10.42.0.55",
                namespace="ns-eth4",
                logical_port="port4",
                usb_path="1-1.5",
            ),
            "eth5": InterfaceEntry(
                name="eth5",
                type="usb-eth",
                ip="10.42.0.56",
                namespace="ns-eth5",
                logical_port="port5",
                usb_path="1-1.6",
            ),
        },
        agent_ip="10.42.0.51",
        agent_port=8080,
        iperf3_base_port=5201,
    )


def load_config(config_path: Optional[str] = None) -> InterfaceConfig:
    """Load interface configuration from file.

    Args:
        config_path: Path to config file (default: ~/.networktester/interface-config.json)

    Returns:
        InterfaceConfig: Loaded or default configuration
    """
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH

    path = Path(config_path).expanduser()

    if not path.exists():
        logger.info(f"Config file not found at {path}, using defaults")
        return get_default_config()

    try:
        with open(path, "r") as f:
            data = json.load(f)
        return InterfaceConfig.from_dict(data)
    except Exception as e:
        logger.error(f"Failed to load config from {path}: {e}")
        return get_default_config()


def save_config(config: InterfaceConfig, config_path: Optional[str] = None) -> bool:
    """Save interface configuration to file.

    Args:
        config: Configuration to save
        config_path: Path to config file

    Returns:
        bool: True if saved successfully
    """
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH

    path = Path(config_path).expanduser()

    try:
        # Ensure directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w") as f:
            json.dump(config.to_dict(), f, indent=2)

        logger.info(f"Saved config to {path}")
        return True
    except Exception as e:
        logger.error(f"Failed to save config to {path}: {e}")
        return False
