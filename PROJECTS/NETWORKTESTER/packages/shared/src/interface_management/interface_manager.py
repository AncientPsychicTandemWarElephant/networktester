"""Network interface management for NetworkTester."""

import logging
import subprocess
from dataclasses import dataclass
from typing import Optional, Any

import psutil

from .config import InterfaceConfig, InterfaceEntry, load_config

logger = logging.getLogger(__name__)


@dataclass
class InterfaceStatus:
    """Current status of a network interface."""

    name: str
    type: str
    ip: Optional[str]
    netmask: Optional[str]
    namespace: Optional[str]
    logical_port: str
    link_up: bool
    speed_mbps: Optional[int]
    mac_address: str
    enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "type": self.type,
            "ip": self.ip,
            "netmask": self.netmask,
            "namespace": self.namespace,
            "logical_port": self.logical_port,
            "link_up": self.link_up,
            "speed_mbps": self.speed_mbps,
            "mac_address": self.mac_address,
            "enabled": self.enabled,
        }


class InterfaceManager:
    """Manages network interfaces and namespaces for testing.

    Provides interface enumeration, status monitoring, and
    configuration management for multi-port network testing.
    """

    def __init__(self, config: Optional[InterfaceConfig] = None):
        """Initialize interface manager.

        Args:
            config: Interface configuration (loads default if not provided)
        """
        self._config = config or load_config()

    @property
    def config(self) -> InterfaceConfig:
        """Get current configuration."""
        return self._config

    def reload_config(self, config_path: Optional[str] = None) -> None:
        """Reload configuration from file.

        Args:
            config_path: Path to config file
        """
        self._config = load_config(config_path)

    def get_all_interfaces(self) -> list[InterfaceStatus]:
        """Get status of all configured interfaces.

        Returns:
            list[InterfaceStatus]: Status of all interfaces
        """
        interfaces = []
        for name, iface_cfg in self._config.interfaces.items():
            status = self._get_interface_status(name, iface_cfg)
            interfaces.append(status)
        return interfaces

    def get_interface_status(self, name: str) -> Optional[InterfaceStatus]:
        """Get status of a specific interface.

        Args:
            name: Interface name (e.g., "eth1")

        Returns:
            InterfaceStatus: Interface status or None if not configured
        """
        iface_cfg = self._config.get_interface(name)
        if iface_cfg is None:
            return None
        return self._get_interface_status(name, iface_cfg)

    def get_port_status(self, logical_port: str) -> Optional[InterfaceStatus]:
        """Get interface status for a logical port.

        Args:
            logical_port: Logical port name (e.g., "port1", "tether")

        Returns:
            InterfaceStatus: Interface status or None if not found
        """
        iface_cfg = self._config.get_interface_for_port(logical_port)
        if iface_cfg is None:
            return None
        return self._get_interface_status(iface_cfg.name, iface_cfg)

    def get_available_ports(self) -> list[str]:
        """Get list of ports with link up.

        Returns:
            list[str]: Logical port names with link up
        """
        available = []
        for iface_cfg in self._config.get_enabled_interfaces():
            status = self._get_interface_status(iface_cfg.name, iface_cfg)
            if status.link_up:
                available.append(status.logical_port)
        return available

    def is_port_up(self, logical_port: str) -> bool:
        """Check if a port's link is up.

        Args:
            logical_port: Logical port name

        Returns:
            bool: True if link is up
        """
        status = self.get_port_status(logical_port)
        return status is not None and status.link_up

    def get_namespace_for_port(self, logical_port: str) -> Optional[str]:
        """Get network namespace for a port.

        Args:
            logical_port: Logical port name

        Returns:
            str: Namespace name or None for root namespace
        """
        iface_cfg = self._config.get_interface_for_port(logical_port)
        if iface_cfg is None:
            return None
        return iface_cfg.namespace

    def get_ip_for_port(self, logical_port: str) -> Optional[str]:
        """Get IP address for a port.

        Args:
            logical_port: Logical port name

        Returns:
            str: IP address or None if not configured
        """
        iface_cfg = self._config.get_interface_for_port(logical_port)
        if iface_cfg is None:
            return None
        return iface_cfg.ip

    def _get_interface_status(
        self,
        name: str,
        cfg: InterfaceEntry,
    ) -> InterfaceStatus:
        """Get current status of a single interface.

        Args:
            name: Interface name
            cfg: Interface configuration

        Returns:
            InterfaceStatus: Current status
        """
        namespace = cfg.namespace

        # Check link status
        link_up = self._check_link_status(name, namespace)

        # Get speed if link is up
        speed_mbps = None
        if link_up:
            speed_mbps = self._get_interface_speed(name, namespace)

        # Get MAC address
        mac_address = self._get_mac_address(name, namespace)

        # Try to get actual IP if different from config
        actual_ip = self._get_actual_ip(name, namespace) or cfg.ip

        return InterfaceStatus(
            name=name,
            type=cfg.type,
            ip=actual_ip,
            netmask=cfg.netmask,
            namespace=namespace,
            logical_port=cfg.logical_port,
            link_up=link_up,
            speed_mbps=speed_mbps,
            mac_address=mac_address,
            enabled=cfg.enabled,
        )

    def _check_link_status(self, name: str, namespace: Optional[str]) -> bool:
        """Check if interface link is up.

        Args:
            name: Interface name
            namespace: Network namespace or None

        Returns:
            bool: True if link is up
        """
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "ip", "link", "show", name]
        else:
            cmd = ["ip", "link", "show", name]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                return False

            output = result.stdout
            # Link is up if state is UP and no NO-CARRIER flag
            return "state UP" in output or ("UP" in output and "NO-CARRIER" not in output)

        except Exception as e:
            logger.debug(f"Failed to check link status for {name}: {e}")
            return False

    def _get_interface_speed(
        self,
        name: str,
        namespace: Optional[str],
    ) -> Optional[int]:
        """Get interface speed in Mbps.

        Args:
            name: Interface name
            namespace: Network namespace or None

        Returns:
            int: Speed in Mbps or None
        """
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "ethtool", name]
        else:
            cmd = ["ethtool", name]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                return None

            for line in result.stdout.split("\n"):
                if "Speed:" in line:
                    speed_str = line.split(":")[1].strip()
                    # Parse "1000Mb/s" or "100Mb/s"
                    speed_str = speed_str.replace("Mb/s", "").strip()
                    return int(speed_str)

        except Exception as e:
            logger.debug(f"Failed to get speed for {name}: {e}")

        return None

    def _get_mac_address(self, name: str, namespace: Optional[str]) -> str:
        """Get MAC address of interface.

        Args:
            name: Interface name
            namespace: Network namespace or None

        Returns:
            str: MAC address or "unknown"
        """
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "cat", f"/sys/class/net/{name}/address"]
        else:
            cmd = ["cat", f"/sys/class/net/{name}/address"]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass

        # Fallback: try psutil for root namespace interfaces
        if namespace is None:
            try:
                addrs = psutil.net_if_addrs()
                if name in addrs:
                    for addr in addrs[name]:
                        if addr.family.name == "AF_LINK":
                            return addr.address
            except Exception:
                pass

        return "unknown"

    def _get_actual_ip(self, name: str, namespace: Optional[str]) -> Optional[str]:
        """Get actual IP address from interface.

        Args:
            name: Interface name
            namespace: Network namespace or None

        Returns:
            str: IP address or None
        """
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "ip", "-4", "addr", "show", name]
        else:
            cmd = ["ip", "-4", "addr", "show", name]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if "inet " in line:
                        # Parse "inet 10.42.0.50/24 ..."
                        parts = line.strip().split()
                        if len(parts) >= 2:
                            ip_cidr = parts[1]
                            return ip_cidr.split("/")[0]
        except Exception:
            pass

        return None


# Singleton instance
_interface_manager: Optional[InterfaceManager] = None


def get_interface_manager() -> InterfaceManager:
    """Get global interface manager instance.

    Returns:
        InterfaceManager: Singleton instance
    """
    global _interface_manager
    if _interface_manager is None:
        _interface_manager = InterfaceManager()
    return _interface_manager
