"""Dynamic Agent Routing Manager.

SOW-070: Intelligent, self-healing routing to ensure the kiosk can always
reach the agent device regardless of USB interface enumeration order.
"""

import asyncio
import json
import logging
import os
import subprocess
from dataclasses import dataclass, asdict
from typing import Optional, List

logger = logging.getLogger(__name__)

# Configuration file path
CONFIG_DIR = os.path.expanduser("~/networktester/config")
MAPPING_FILE = os.path.join(CONFIG_DIR, "interface_mapping.json")


@dataclass
class RouteResult:
    """Result of route establishment attempt."""
    success: bool
    interface: Optional[str]         # Interface used for route
    method: str                      # "config", "discovery", or "existing"
    latency_ms: Optional[float]      # Ping latency if successful
    error: Optional[str]             # Error message if failed
    attempts: List[str]              # Interfaces tried during discovery


class RouteManager:
    """Manages network routes to ensure agent connectivity.

    SOW-070: Implements hybrid routing approach:
    1. Check if agent is already reachable
    2. Try configured tether interface first (fast path)
    3. Fall back to discovery mode if config fails
    4. Auto-update config when discovery finds new interface
    """

    def __init__(self):
        """Initialize route manager."""
        self._config_cache: Optional[dict] = None

    def _load_config(self) -> dict:
        """Load interface mapping configuration.

        Returns:
            dict: Configuration with agent_ip, tether_channel, etc.
        """
        if self._config_cache is not None:
            return self._config_cache

        try:
            if os.path.exists(MAPPING_FILE):
                with open(MAPPING_FILE, 'r') as f:
                    self._config_cache = json.load(f)
                    return self._config_cache
        except Exception as e:
            logger.error(f"Failed to load config: {e}")

        return {
            'agent_ip': '10.42.0.51',
            'channels': {},
        }

    def _save_config(self, config: dict) -> None:
        """Save configuration to disk.

        Args:
            config: Configuration to save
        """
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            with open(MAPPING_FILE, 'w') as f:
                json.dump(config, f, indent=2)
            self._config_cache = config
            logger.info(f"Saved config to {MAPPING_FILE}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")

    def _invalidate_cache(self) -> None:
        """Invalidate config cache to force reload."""
        self._config_cache = None

    async def ensure_agent_route(self) -> RouteResult:
        """Ensure the agent is reachable.

        Tries configured tether first, then falls back to discovery mode.

        Returns:
            RouteResult with success status and details
        """
        self._invalidate_cache()
        config = self._load_config()
        agent_ip = config.get('agent_ip', '10.42.0.51')

        # Step 1: Check if agent is already reachable
        latency = await self._ping_agent(agent_ip)
        if latency is not None:
            # Already reachable, find out which interface
            current_iface = await self._get_current_route_interface(agent_ip)
            logger.info(f"Agent already reachable via {current_iface} ({latency:.1f}ms)")
            return RouteResult(
                success=True,
                interface=current_iface,
                method="existing",
                latency_ms=latency,
                error=None,
                attempts=[],
            )

        # Step 2: Try configured tether interface
        tether_iface = await self._get_tether_interface(config)
        if tether_iface:
            logger.info(f"Trying configured tether interface: {tether_iface}")

            # Clean up conflicting routes first
            await self._cleanup_conflicting_routes(agent_ip)

            # Add route via tether
            if await self._add_host_route(agent_ip, tether_iface):
                latency = await self._ping_agent(agent_ip, interface=tether_iface)
                if latency is not None:
                    logger.info(f"Agent route established via {tether_iface} (config, {latency:.1f}ms)")
                    return RouteResult(
                        success=True,
                        interface=tether_iface,
                        method="config",
                        latency_ms=latency,
                        error=None,
                        attempts=[tether_iface],
                    )
                else:
                    logger.warning(f"Tether {tether_iface} configured but agent not reachable")
                    # Remove the failed route
                    await self._remove_host_route(agent_ip)

        # Step 3: Fall back to discovery mode
        logger.info("Tether interface not found or not working, starting discovery...")
        result = await self._discover_agent_interface(agent_ip)

        if result.success and result.interface:
            # Update config with discovered interface
            await self._update_config_with_interface(config, result.interface)

        return result

    async def _get_tether_interface(self, config: dict) -> Optional[str]:
        """Find current interface name for tether channel.

        Uses MAC address to handle interface renaming.

        Args:
            config: Configuration with channels and tether info

        Returns:
            str: Interface name or None
        """
        # First try last known interface
        last_iface = config.get('last_tether_iface')
        if last_iface:
            # Verify it still exists
            if os.path.exists(f'/sys/class/net/{last_iface}'):
                return last_iface

        # Try to find interface by MAC address
        tether_mac = config.get('tether_mac')
        if not tether_mac:
            # Get MAC from CH1 (tether channel)
            channels = config.get('channels', {})
            ch1 = channels.get('CH1', {})
            tether_mac = ch1.get('mac')

        if tether_mac:
            tether_mac = tether_mac.lower()
            iface = await self._find_interface_by_mac(tether_mac)
            if iface:
                return iface

        return None

    async def _find_interface_by_mac(self, mac: str) -> Optional[str]:
        """Find interface name by MAC address.

        Args:
            mac: MAC address (lowercase)

        Returns:
            str: Interface name or None
        """
        try:
            import psutil
            addrs = psutil.net_if_addrs()

            for iface_name, addr_list in addrs.items():
                for addr in addr_list:
                    if addr.family.name in ('AF_LINK', 'AF_PACKET'):
                        if addr.address and addr.address.lower() == mac:
                            return iface_name
        except Exception as e:
            logger.error(f"Failed to find interface by MAC: {e}")

        return None

    async def _ping_agent(self, ip: str, timeout: float = 2.0, interface: Optional[str] = None) -> Optional[float]:
        """Ping agent to verify connectivity.

        Args:
            ip: Agent IP address
            timeout: Ping timeout in seconds
            interface: Optional interface to bind ping to

        Returns:
            float: Latency in ms, or None if unreachable
        """
        try:
            cmd = ['ping', '-c', '1', '-W', str(int(timeout))]
            if interface:
                cmd.extend(['-I', interface])
            cmd.append(ip)

            start = asyncio.get_event_loop().time()
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            stdout, _ = await proc.communicate()

            if proc.returncode == 0:
                end = asyncio.get_event_loop().time()
                # Parse actual ping time from output if available
                output = stdout.decode() if stdout else ""
                if "time=" in output:
                    try:
                        time_part = output.split("time=")[1].split()[0]
                        return float(time_part.rstrip("ms"))
                    except (IndexError, ValueError):
                        pass
                # Fallback to measured time
                return (end - start) * 1000

            return None
        except Exception as e:
            logger.debug(f"Ping failed: {e}")
            return None

    async def _get_current_route_interface(self, ip: str) -> Optional[str]:
        """Get the interface currently used to route to IP.

        Args:
            ip: Target IP address

        Returns:
            str: Interface name or None
        """
        try:
            result = subprocess.run(
                ['ip', 'route', 'get', ip],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                # Parse output: "10.42.0.51 dev eth3 src 10.42.0.50 uid 1000"
                output = result.stdout.strip()
                if 'dev ' in output:
                    return output.split('dev ')[1].split()[0]
        except Exception as e:
            logger.debug(f"Failed to get current route: {e}")
        return None

    async def _cleanup_conflicting_routes(self, ip: str) -> None:
        """Remove routes that conflict with agent connectivity.

        Removes subnet routes via eth0 that may interfere.

        Args:
            ip: Agent IP address
        """
        try:
            # Remove any existing host route to agent
            await self._remove_host_route(ip)

            # Check if there's a route via eth0 that could interfere
            # Get the subnet (10.42.0.0/24)
            subnet = '.'.join(ip.split('.')[:3]) + '.0/24'

            result = subprocess.run(
                ['ip', 'route', 'show', subnet],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0 and 'eth0' in result.stdout:
                # Check if eth0 is actually up and working
                import psutil
                stats = psutil.net_if_stats()
                if 'eth0' in stats and not stats['eth0'].isup:
                    logger.info("Removing conflicting route via eth0 (interface is down)")
                    subprocess.run(
                        ['sudo', 'ip', 'route', 'del', subnet, 'dev', 'eth0'],
                        capture_output=True,
                        timeout=5,
                    )
        except Exception as e:
            logger.debug(f"Error cleaning up routes: {e}")

    async def _add_host_route(self, ip: str, interface: str) -> bool:
        """Add a host route: ip route add <ip> dev <interface>

        Args:
            ip: Target IP address
            interface: Interface to route through

        Returns:
            bool: True if successful
        """
        try:
            result = subprocess.run(
                ['sudo', 'ip', 'route', 'add', f'{ip}/32', 'dev', interface],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                logger.info(f"Added route: {ip} via {interface}")
                return True
            elif 'File exists' in result.stderr:
                # Route already exists, that's OK
                logger.debug(f"Route to {ip} already exists")
                return True
            else:
                logger.warning(f"Failed to add route: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Exception adding route: {e}")
            return False

    async def _remove_host_route(self, ip: str) -> bool:
        """Remove existing route to IP.

        Args:
            ip: Target IP address

        Returns:
            bool: True if successful or route didn't exist
        """
        try:
            result = subprocess.run(
                ['sudo', 'ip', 'route', 'del', f'{ip}/32'],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                logger.debug(f"Removed route to {ip}")
                return True
            elif 'No such process' in result.stderr or 'not found' in result.stderr.lower():
                # Route didn't exist, that's OK
                return True
            else:
                logger.warning(f"Failed to remove route: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Exception removing route: {e}")
            return False

    async def _discover_agent_interface(self, agent_ip: str) -> RouteResult:
        """Try each USB interface to find which one reaches the agent.

        Args:
            agent_ip: Agent IP address

        Returns:
            RouteResult with discovery outcome
        """
        usb_interfaces = await self._get_usb_eth_interfaces()
        attempts = []

        for iface in usb_interfaces:
            attempts.append(iface)
            logger.info(f"Trying {iface}...")

            # Clean up any existing route first
            await self._remove_host_route(agent_ip)

            # Add temporary route
            if not await self._add_host_route(agent_ip, iface):
                continue

            # Try to ping with interface binding
            latency = await self._ping_agent(agent_ip, timeout=2.0, interface=iface)

            if latency is not None:
                logger.info(f"Discovered agent on {iface} ({latency:.1f}ms)")
                return RouteResult(
                    success=True,
                    interface=iface,
                    method="discovery",
                    latency_ms=latency,
                    error=None,
                    attempts=attempts,
                )

            # Remove route and try next
            logger.info(f"{iface}: not reachable")
            await self._remove_host_route(agent_ip)

        logger.warning(f"Agent not found on any interface. Tried: {attempts}")
        return RouteResult(
            success=False,
            interface=None,
            method="discovery",
            latency_ms=None,
            error="Agent not reachable on any USB interface. Check if agent is powered on and tether cable is connected.",
            attempts=attempts,
        )

    async def _get_usb_eth_interfaces(self) -> List[str]:
        """Get list of USB ethernet interfaces (excluding onboard eth0).

        Returns:
            list: USB ethernet interface names sorted alphabetically
        """
        interfaces = []
        try:
            net_path = '/sys/class/net'
            for iface in os.listdir(net_path):
                if iface.startswith('eth') and iface != 'eth0':
                    # Verify it's a USB device by checking sysfs path
                    device_path = f'{net_path}/{iface}/device'
                    if os.path.exists(device_path):
                        try:
                            real_path = os.path.realpath(device_path)
                            if 'usb' in real_path.lower():
                                interfaces.append(iface)
                        except Exception:
                            # If we can't resolve, include it anyway
                            interfaces.append(iface)
        except Exception as e:
            logger.error(f"Failed to enumerate USB interfaces: {e}")

        return sorted(interfaces)

    async def _update_config_with_interface(self, config: dict, interface: str) -> None:
        """Update config with discovered interface.

        Args:
            config: Current configuration
            interface: Discovered interface name
        """
        try:
            import psutil
            addrs = psutil.net_if_addrs()

            # Get MAC of discovered interface
            mac = None
            if interface in addrs:
                for addr in addrs[interface]:
                    if addr.family.name in ('AF_LINK', 'AF_PACKET'):
                        mac = addr.address
                        break

            # Update config
            config['last_tether_iface'] = interface
            if mac:
                config['tether_mac'] = mac

            self._save_config(config)
            logger.info(f"Updated config: tether={interface}, mac={mac}")

        except Exception as e:
            logger.error(f"Failed to update config: {e}")

    async def check_agent_reachable(self, timeout: float = 2.0) -> bool:
        """Check if agent is currently reachable.

        Args:
            timeout: Ping timeout in seconds

        Returns:
            bool: True if agent responds to ping
        """
        config = self._load_config()
        agent_ip = config.get('agent_ip', '10.42.0.51')
        return await self._ping_agent(agent_ip, timeout) is not None

    async def get_route_status(self) -> dict:
        """Get current agent route status.

        Returns:
            dict: Status including interface, latency, method
        """
        config = self._load_config()
        agent_ip = config.get('agent_ip', '10.42.0.51')

        interface = await self._get_current_route_interface(agent_ip)
        latency = await self._ping_agent(agent_ip)

        return {
            'agent_ip': agent_ip,
            'reachable': latency is not None,
            'route_interface': interface,
            'latency_ms': round(latency, 2) if latency else None,
            'tether_channel': config.get('tether_channel', 'CH1'),
            'last_tether_iface': config.get('last_tether_iface'),
        }


# Singleton instance
_route_manager: Optional[RouteManager] = None


def get_route_manager() -> RouteManager:
    """Get global route manager instance.

    Returns:
        RouteManager: Singleton instance
    """
    global _route_manager
    if _route_manager is None:
        _route_manager = RouteManager()
    return _route_manager
