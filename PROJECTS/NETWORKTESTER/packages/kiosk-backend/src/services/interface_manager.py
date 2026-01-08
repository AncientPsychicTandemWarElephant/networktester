"""USB-ETH adapter interface management."""

import logging
import subprocess
from typing import Optional, Any

import psutil

logger = logging.getLogger(__name__)


# Port to interface mapping
PORT_INTERFACE_MAP = {
    "tether": {"interface": "eth0", "namespace": None, "ip": "10.42.0.50"},
    "port1": {"interface": "eth1", "namespace": "ns-eth1", "ip": "10.42.0.54"},
    "port2": {"interface": "eth2", "namespace": "ns-eth2", "ip": "10.42.0.52"},
    "port3": {"interface": "eth3", "namespace": "ns-eth3", "ip": "10.42.0.53"},
    "port4": {"interface": "eth4", "namespace": "ns-eth4", "ip": "10.42.0.55"},
    "port5": {"interface": "eth5", "namespace": "ns-eth5", "ip": "10.42.0.56"},
}


class InterfaceManager:
    """Manages USB-ETH adapter interfaces.

    Handles interface detection, status checking, and
    network namespace configuration.
    """

    def __init__(self):
        """Initialize interface manager."""
        self._interface_cache: dict[str, dict[str, Any]] = {}

    def get_interface_status(self, interface: str) -> dict[str, Any]:
        """Get status of a specific interface.

        Args:
            interface: Interface name (e.g., "eth1")

        Returns:
            dict: Interface status
        """
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            if interface not in stats:
                return {
                    "status": "missing",
                    "ip": None,
                    "speed": None,
                }

            interface_stats = stats[interface]
            ip_addr = None

            if interface in addrs:
                for addr in addrs[interface]:
                    if addr.family.name == "AF_INET":
                        ip_addr = addr.address
                        break

            speed = f"{interface_stats.speed}Mbps" if interface_stats.speed > 0 else None

            return {
                "status": "up" if interface_stats.isup else "down",
                "ip": ip_addr,
                "speed": speed,
            }

        except Exception as e:
            logger.error(f"Failed to get interface status for {interface}: {e}")
            return {
                "status": "error",
                "ip": None,
                "speed": None,
            }

    def get_all_interfaces(self) -> dict[str, dict[str, Any]]:
        """Get status of all configured interfaces.

        Returns:
            dict: Map of interface name to status
        """
        result = {}

        for port, config in PORT_INTERFACE_MAP.items():
            interface = config["interface"]
            status = self.get_interface_status(interface)
            status["namespace"] = config.get("namespace")
            result[interface] = status

        return result

    def get_port_config(self, port: str) -> Optional[dict[str, Any]]:
        """Get configuration for a port name.

        Args:
            port: Port name (e.g., "tether", "port1")

        Returns:
            dict: Port configuration or None if not found
        """
        return PORT_INTERFACE_MAP.get(port)

    def get_port_status(self, port: str) -> Optional[dict[str, Any]]:
        """Get status for a port.

        Args:
            port: Port name

        Returns:
            dict: Port status or None if not configured
        """
        config = self.get_port_config(port)
        if not config:
            return None

        status = self.get_interface_status(config["interface"])
        return {
            "port": port,
            "interface": config["interface"],
            "namespace": config.get("namespace"),
            "configured_ip": config.get("ip"),
            **status,
        }

    def is_port_up(self, port: str) -> bool:
        """Check if a port's link is up.

        Args:
            port: Port name

        Returns:
            bool: True if link is up
        """
        status = self.get_port_status(port)
        return status is not None and status.get("status") == "up"

    def get_available_ports(self) -> list[str]:
        """Get list of available (link up) ports.

        Returns:
            list: Port names with link up
        """
        return [port for port in PORT_INTERFACE_MAP.keys() if self.is_port_up(port)]

    def run_in_namespace(
        self,
        namespace: str,
        command: list[str],
    ) -> subprocess.CompletedProcess:
        """Run a command in a network namespace.

        Args:
            namespace: Namespace name
            command: Command and arguments

        Returns:
            CompletedProcess: Command result
        """
        full_cmd = ["ip", "netns", "exec", namespace] + command
        return subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
        )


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
