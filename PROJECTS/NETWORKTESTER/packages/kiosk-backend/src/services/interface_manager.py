"""USB-ETH adapter interface management."""

import json
import logging
import os
import subprocess
import threading
from dataclasses import dataclass, asdict
from typing import Optional, Any

import psutil

# SOW-106 R2: Dynamic thresholds based on link speed
from .system_checks import get_interface_link_speed, calculate_threshold

logger = logging.getLogger(__name__)


# SOW-064: Configuration file path for interface mapping
CONFIG_DIR = os.path.expanduser("~/networktester/config")
MAPPING_FILE = os.path.join(CONFIG_DIR, "interface_mapping.json")


@dataclass
class InterfaceInfo:
    """Information about a detected USB ethernet interface."""
    interface_name: str  # e.g., "eth1"
    mac_address: str     # e.g., "00:e0:4c:68:02:ec"
    ip_address: Optional[str]
    is_up: bool
    usb_path: Optional[str] = None  # e.g., "1-1.3.2"


@dataclass
class ChannelConfig:
    """Configuration for a channel's interface mapping."""
    mac: str
    ip: str
    label: str = ""


@dataclass
class ApplyResult:
    """Result of applying interface mapping."""
    channel: str
    status: str  # "configured", "not_found", "error"
    interface: Optional[str]
    ip: Optional[str]
    error: Optional[str] = None


# Port to interface mapping (updated 2026-01-12)
# CH 1 = eth3 (TP-Link USB-ETH, tether to Agent @ 10.42.0.50) - ONLY CONNECTED INTERFACE
# CH 2 = eth1 (TP-Link USB-ETH adapter #2) - currently DOWN
# CH 3 = eth2 (TP-Link USB-ETH adapter #3) - currently DOWN
# CH 4 = eth4 (USB-ETH adapter #4, if present) - currently DOWN
# Note: All interfaces currently in default namespace (no namespace isolation)
# Note: Interface mapping may need adjustment when adapters are reconnected
PORT_INTERFACE_MAP = {
    "port1": {"interface": "eth3", "namespace": None, "ip": "10.42.0.50"},
    "port2": {"interface": "eth1", "namespace": None, "ip": "10.42.0.52"},
    "port3": {"interface": "eth2", "namespace": None, "ip": "10.42.0.53"},
    "port4": {"interface": "eth4", "namespace": None, "ip": "10.42.0.54"},
}


class InterfaceManager:
    """Manages USB-ETH adapter interfaces.

    Handles interface detection, status checking, and
    network namespace configuration.
    """

    def __init__(self):
        """Initialize interface manager."""
        self._interface_cache: dict[str, dict[str, Any]] = {}
        self._apply_lock = threading.Lock()  # SOW-064: Mutex for apply operations

    def get_interface_status(self, interface: str) -> dict[str, Any]:
        """Get status of a specific interface.

        Checks both default namespace and network namespaces for the interface.

        Args:
            interface: Interface name (e.g., "eth1")

        Returns:
            dict: Interface status
        """
        # First try default namespace using psutil
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            if interface in stats:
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
            logger.debug(f"Failed to get interface {interface} from default namespace: {e}")

        # Check if interface is in a network namespace (ns-ethX)
        namespace = f"ns-{interface}"
        try:
            # Use sudo for namespace access (requires passwordless sudo)
            result = subprocess.run(
                ["sudo", "ip", "netns", "exec", namespace, "ip", "-j", "link", "show", interface],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0 and result.stdout:
                import json
                link_info = json.loads(result.stdout)
                if link_info and len(link_info) > 0:
                    info = link_info[0]
                    operstate = info.get("operstate", "UNKNOWN").upper()
                    is_up = operstate == "UP"

                    # Get IP address from namespace
                    ip_result = subprocess.run(
                        ["sudo", "ip", "netns", "exec", namespace, "ip", "-j", "addr", "show", interface],
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )

                    ip_addr = None
                    if ip_result.returncode == 0 and ip_result.stdout:
                        addr_info = json.loads(ip_result.stdout)
                        if addr_info and len(addr_info) > 0:
                            for addr_entry in addr_info[0].get("addr_info", []):
                                if addr_entry.get("family") == "inet":
                                    ip_addr = addr_entry.get("local")
                                    break

                    return {
                        "status": "up" if is_up else "down",
                        "ip": ip_addr,
                        "speed": None,  # Can't easily get speed from namespace
                    }

        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout checking namespace {namespace}")
        except FileNotFoundError:
            logger.debug(f"Namespace {namespace} not found")
        except Exception as e:
            logger.debug(f"Failed to check namespace {namespace}: {e}")

        return {
            "status": "missing",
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

    # =========================================================================
    # SOW-106 R2: Dynamic Thresholds based on Link Speed
    # =========================================================================

    def get_port_link_speed(self, port: str) -> dict[str, Any]:
        """Get link speed and calculated threshold for a port.

        Uses ethtool for accurate link speed detection, falling back to psutil.
        Calculates dynamic pass/fail threshold based on actual link speed.

        Args:
            port: Port name (e.g., "port1")

        Returns:
            dict: {
                "link_speed_mbps": int (0 if unknown),
                "threshold_mbps": int (calculated or default 900),
                "source": str ("ethtool" | "psutil" | "unknown"),
            }
        """
        config = self.get_port_config(port)
        if not config:
            return {
                "link_speed_mbps": 0,
                "threshold_mbps": 900,  # Default fallback
                "source": "unknown",
            }

        interface = config.get("interface")
        if not interface:
            return {
                "link_speed_mbps": 0,
                "threshold_mbps": 900,
                "source": "unknown",
            }

        # Try ethtool first (more accurate)
        link_speed = get_interface_link_speed(interface)
        if link_speed > 0:
            return {
                "link_speed_mbps": link_speed,
                "threshold_mbps": calculate_threshold(link_speed),
                "source": "ethtool",
            }

        # Fallback to psutil
        try:
            stats = psutil.net_if_stats()
            if interface in stats and stats[interface].speed > 0:
                speed = stats[interface].speed
                return {
                    "link_speed_mbps": speed,
                    "threshold_mbps": calculate_threshold(speed),
                    "source": "psutil",
                }
        except Exception:
            pass

        # Unknown - return default threshold
        return {
            "link_speed_mbps": 0,
            "threshold_mbps": 900,  # Assume gigabit
            "source": "unknown",
        }

    def get_all_port_thresholds(self) -> dict[str, dict[str, Any]]:
        """Get link speed and thresholds for all configured ports.

        Returns:
            dict: Port name -> link speed info
        """
        result = {}
        for port in PORT_INTERFACE_MAP.keys():
            result[port] = self.get_port_link_speed(port)
        return result

    def get_available_ports(self) -> list[str]:
        """Get list of available (link up) ports.

        Returns:
            list: Port names with link up
        """
        return [port for port in PORT_INTERFACE_MAP.keys() if self.is_port_up(port)]

    def get_system_interfaces(self) -> list[dict[str, Any]]:
        """Get all ethernet interfaces on the system.

        SOW-046: Returns all eth* interfaces for user configuration.

        Returns:
            list: List of interface info dicts with name, ip, status, speed, mac
        """
        interfaces = []
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            for iface_name, iface_stats in stats.items():
                # Only include ethernet interfaces (eth*)
                if not iface_name.startswith('eth'):
                    continue

                ip_addr = None
                mac_addr = None

                if iface_name in addrs:
                    for addr in addrs[iface_name]:
                        if addr.family.name == 'AF_INET':
                            ip_addr = addr.address
                        elif addr.family.name == 'AF_LINK' or addr.family.name == 'AF_PACKET':
                            mac_addr = addr.address

                speed = f"{iface_stats.speed}Mb/s" if iface_stats.speed > 0 else None

                interfaces.append({
                    'name': iface_name,
                    'ip': ip_addr,
                    'status': 'up' if iface_stats.isup else 'down',
                    'speed': speed,
                    'mac': mac_addr or 'unknown',
                })

            # Sort by name for consistent ordering
            interfaces.sort(key=lambda x: x['name'])

        except Exception as e:
            logger.error(f"Failed to get system interfaces: {e}")

        return interfaces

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

    # =========================================================================
    # SOW-064: USB Ethernet Interface Mapping Methods
    # =========================================================================

    def scan_usb_ethernet(self) -> list[InterfaceInfo]:
        """Scan for USB ethernet interfaces.

        SOW-064 REQ-1: Returns list of all USB ethernet adapters with
        MAC address, IP, link state, and USB path.

        Returns:
            list: InterfaceInfo objects for each detected USB ethernet
        """
        interfaces = []
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            for iface_name, iface_stats in stats.items():
                # Only include ethernet interfaces (eth*)
                if not iface_name.startswith('eth'):
                    continue

                ip_addr = None
                mac_addr = None

                if iface_name in addrs:
                    for addr in addrs[iface_name]:
                        if addr.family.name == 'AF_INET':
                            ip_addr = addr.address
                        elif addr.family.name in ('AF_LINK', 'AF_PACKET'):
                            mac_addr = addr.address

                # Try to get USB path from sysfs
                usb_path = self._get_usb_path(iface_name)

                interfaces.append(InterfaceInfo(
                    interface_name=iface_name,
                    mac_address=mac_addr or 'unknown',
                    ip_address=ip_addr,
                    is_up=iface_stats.isup,
                    usb_path=usb_path,
                ))

            # Sort by name for consistent ordering
            interfaces.sort(key=lambda x: x.interface_name)

        except Exception as e:
            logger.error(f"Failed to scan USB ethernet interfaces: {e}")

        return interfaces

    def _get_usb_path(self, interface: str) -> Optional[str]:
        """Get the USB device path for an interface.

        Args:
            interface: Interface name (e.g., "eth1")

        Returns:
            str: USB path (e.g., "1-1.3.2") or None
        """
        try:
            # Path: /sys/class/net/eth1/device -> ../../usb1/1-1/1-1.3/1-1.3.2/1-1.3.2:2.0
            device_path = f"/sys/class/net/{interface}/device"
            if os.path.islink(device_path):
                real_path = os.path.realpath(device_path)
                # Extract USB path from the device path
                # Look for pattern like 1-1.3.2:2.0
                parts = real_path.split('/')
                for part in parts:
                    if ':' in part and part[0].isdigit():
                        return part.split(':')[0]
        except Exception as e:
            logger.debug(f"Failed to get USB path for {interface}: {e}")
        return None

    def apply_mapping(self, mapping: Optional[dict] = None) -> list[ApplyResult]:
        """Apply saved MAC→IP mapping to current interfaces.

        SOW-064 REQ-1: For each channel in mapping:
        1. Find interface with matching MAC
        2. Flush existing IPs
        3. Assign configured IP
        4. Bring interface up

        Args:
            mapping: Optional mapping to apply. If None, loads from config file.

        Returns:
            list: ApplyResult for each channel
        """
        with self._apply_lock:  # Thread safety
            results = []

            if mapping is None:
                mapping = self.load_mapping()

            if not mapping or 'channels' not in mapping:
                logger.warning("No interface mapping configured")
                return results

            # Scan current interfaces
            current_interfaces = {
                iface.mac_address.lower(): iface
                for iface in self.scan_usb_ethernet()
            }

            for channel, config in mapping.get('channels', {}).items():
                mac = config.get('mac', '').lower()
                target_ip = config.get('ip')

                if not mac or not target_ip:
                    results.append(ApplyResult(
                        channel=channel,
                        status='error',
                        interface=None,
                        ip=None,
                        error='Missing MAC or IP in config',
                    ))
                    continue

                # Find interface with matching MAC
                iface = current_interfaces.get(mac)
                if not iface:
                    results.append(ApplyResult(
                        channel=channel,
                        status='not_found',
                        interface=None,
                        ip=None,
                        error=f'No interface found with MAC {mac}',
                    ))
                    continue

                # Apply IP configuration
                try:
                    self._configure_interface(iface.interface_name, target_ip)
                    results.append(ApplyResult(
                        channel=channel,
                        status='configured',
                        interface=iface.interface_name,
                        ip=target_ip,
                    ))
                except Exception as e:
                    results.append(ApplyResult(
                        channel=channel,
                        status='error',
                        interface=iface.interface_name,
                        ip=None,
                        error=str(e),
                    ))

            return results

    def _configure_interface(self, interface: str, ip: str) -> None:
        """Configure an interface with the given IP.

        Args:
            interface: Interface name
            ip: IP address to assign (with /24 subnet mask assumed)

        Raises:
            RuntimeError: If configuration fails
        """
        # Flush existing IPs
        flush_cmd = ['sudo', 'ip', 'addr', 'flush', 'dev', interface]
        result = subprocess.run(flush_cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            logger.warning(f"Failed to flush {interface}: {result.stderr}")

        # Add new IP
        add_cmd = ['sudo', 'ip', 'addr', 'add', f'{ip}/24', 'dev', interface]
        result = subprocess.run(add_cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to add IP: {result.stderr}")

        # Bring interface up
        up_cmd = ['sudo', 'ip', 'link', 'set', interface, 'up']
        result = subprocess.run(up_cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to bring up interface: {result.stderr}")

        logger.info(f"Configured {interface} with IP {ip}")

    def rebind_driver(self, usb_path: str) -> bool:
        """Rebind cdc_ncm driver for USB adapters that don't auto-create interfaces.

        SOW-064 REQ-1: Handles ASIX adapters and similar that may need driver rebind.

        Args:
            usb_path: USB device path (e.g., "1-1.3.2:2.0")

        Returns:
            bool: True if rebind succeeded
        """
        try:
            # Unbind
            unbind_path = "/sys/bus/usb/drivers/cdc_ncm/unbind"
            if os.path.exists(unbind_path):
                with open(unbind_path, 'w') as f:
                    f.write(usb_path)
                logger.info(f"Unbound {usb_path} from cdc_ncm")

                # Brief pause
                import time
                time.sleep(0.5)

                # Bind
                bind_path = "/sys/bus/usb/drivers/cdc_ncm/bind"
                with open(bind_path, 'w') as f:
                    f.write(usb_path)
                logger.info(f"Bound {usb_path} to cdc_ncm")
                return True

        except Exception as e:
            logger.error(f"Failed to rebind driver for {usb_path}: {e}")
            return False

    # SOW-065: Fixed IP convention for each channel
    CHANNEL_IPS = {
        'CH1': '10.42.0.50',
        'CH2': '10.42.0.52',
        'CH3': '10.42.0.53',
        'CH4': '10.42.0.54',
    }

    def learn_current_mapping(self) -> dict:
        """Learn current interface state and create mapping.

        SOW-065: Assigns adapters to channels in detection order with fixed IPs.
        - CH1 = 10.42.0.50 (Tether)
        - CH2 = 10.42.0.52
        - CH3 = 10.42.0.53
        - CH4 = 10.42.0.54

        Returns:
            dict: Mapping configuration
        """
        interfaces = self.scan_usb_ethernet()
        channels = {}

        # Assign channels based on detection order with fixed IPs
        channel_num = 1
        for iface in interfaces:
            if iface.mac_address and iface.mac_address != 'unknown':
                channel_key = f"CH{channel_num}"
                channels[channel_key] = {
                    'mac': iface.mac_address,
                    'ip': self.CHANNEL_IPS.get(channel_key, f'10.42.0.{49 + channel_num}'),
                    'label': 'Tether' if channel_num == 1 else '',
                }
                channel_num += 1
                if channel_num > 4:
                    break

        mapping = {
            'version': 1,
            'channels': channels,
            'agent_ip': '10.42.0.51',
            'auto_configure_on_boot': True,  # SOW-065: Always auto-configure
        }

        self.save_mapping(mapping)
        return mapping

    def load_mapping(self) -> dict:
        """Load interface mapping from config file.

        SOW-064 REQ-3: Loads from ~/networktester/config/interface_mapping.json

        Returns:
            dict: Mapping configuration or empty dict
        """
        try:
            if os.path.exists(MAPPING_FILE):
                with open(MAPPING_FILE, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load interface mapping: {e}")
        return {}

    def save_mapping(self, mapping: dict) -> None:
        """Save interface mapping to config file.

        SOW-064 REQ-3: Saves to ~/networktester/config/interface_mapping.json

        Args:
            mapping: Mapping configuration to save
        """
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            with open(MAPPING_FILE, 'w') as f:
                json.dump(mapping, f, indent=2)
            logger.info(f"Saved interface mapping to {MAPPING_FILE}")
        except Exception as e:
            logger.error(f"Failed to save interface mapping: {e}")
            raise

    def get_interface_status_with_mapping(self) -> dict:
        """Get current interface status with channel mapping info.

        SOW-064 REQ-2: Returns interface status enriched with channel assignments.

        Returns:
            dict: Interface status with channel info
        """
        interfaces = self.scan_usb_ethernet()
        mapping = self.load_mapping()
        channels = mapping.get('channels', {})

        # Create MAC to channel lookup
        mac_to_channel = {
            config['mac'].lower(): channel
            for channel, config in channels.items()
        }

        result_interfaces = []
        for iface in interfaces:
            channel = mac_to_channel.get(iface.mac_address.lower())
            result_interfaces.append({
                'name': iface.interface_name,
                'mac': iface.mac_address,
                'ip': iface.ip_address,
                'is_up': iface.is_up,
                'channel': channel,
                'usb_path': iface.usb_path,
            })

        # Check agent reachability
        agent_ip = mapping.get('agent_ip', '10.42.0.51')
        agent_reachable = self._check_ping(agent_ip)

        return {
            'interfaces': result_interfaces,
            'agent_reachable': agent_reachable,
            'agent_ip': agent_ip,
        }

    def _check_ping(self, ip: str, timeout: int = 2) -> bool:
        """Check if an IP is reachable via ping.

        Args:
            ip: IP address to ping
            timeout: Timeout in seconds

        Returns:
            bool: True if reachable
        """
        try:
            result = subprocess.run(
                ['ping', '-c', '1', '-W', str(timeout), ip],
                capture_output=True,
                timeout=timeout + 1,
            )
            return result.returncode == 0
        except Exception:
            return False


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
