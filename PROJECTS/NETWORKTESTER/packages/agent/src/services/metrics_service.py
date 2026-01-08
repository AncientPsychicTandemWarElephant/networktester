"""System metrics collection service."""

import logging
import socket
import subprocess
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Import psutil - optional dependency
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logger.warning("psutil not installed - some metrics unavailable")


class MetricsService:
    """Collects system and network metrics.

    Provides CPU, memory, disk, and network interface information.
    """

    def __init__(self):
        """Initialize metrics service."""
        self._boot_time: Optional[datetime] = None
        if PSUTIL_AVAILABLE:
            self._boot_time = datetime.fromtimestamp(psutil.boot_time())

    def get_hostname(self) -> str:
        """Get system hostname.

        Returns:
            str: Hostname
        """
        return socket.gethostname()

    def get_ip_address(self) -> str:
        """Get primary IP address.

        Returns:
            str: IP address or 'unknown'
        """
        try:
            # Get the IP used to connect to external network
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.42.0.50", 80))  # Kiosk IP
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            try:
                return socket.gethostbyname(socket.gethostname())
            except socket.gaierror:
                return "unknown"

    def get_uptime_seconds(self) -> int:
        """Get system uptime in seconds.

        Returns:
            int: Uptime in seconds
        """
        if not PSUTIL_AVAILABLE or self._boot_time is None:
            return 0
        delta = datetime.now() - self._boot_time
        return int(delta.total_seconds())

    def get_cpu_percent(self) -> float:
        """Get CPU usage percentage.

        Returns:
            float: CPU usage 0-100
        """
        if not PSUTIL_AVAILABLE:
            return 0.0
        return psutil.cpu_percent(interval=0.1)

    def get_memory_percent(self) -> float:
        """Get memory usage percentage.

        Returns:
            float: Memory usage 0-100
        """
        if not PSUTIL_AVAILABLE:
            return 0.0
        return psutil.virtual_memory().percent

    def get_disk_percent(self) -> float:
        """Get disk usage percentage.

        Returns:
            float: Disk usage 0-100
        """
        if not PSUTIL_AVAILABLE:
            return 0.0
        return psutil.disk_usage("/").percent

    def get_interface_status(self, interface: str = "eth0") -> Dict[str, Any]:
        """Get network interface status.

        Args:
            interface: Interface name (default: eth0)

        Returns:
            Dict: Interface status information
        """
        result = {
            "status": "unknown",
            "ip": None,
            "speed": None,
        }

        if not PSUTIL_AVAILABLE:
            return result

        # Get IP address
        addrs = psutil.net_if_addrs()
        if interface in addrs:
            for addr in addrs[interface]:
                if addr.family == socket.AF_INET:
                    result["ip"] = addr.address
                    break

        # Get interface status
        stats = psutil.net_if_stats()
        if interface in stats:
            stat = stats[interface]
            result["status"] = "up" if stat.isup else "down"
            if stat.speed > 0:
                result["speed"] = f"{stat.speed}Mbps"

        return result

    def get_all_interfaces(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all network interfaces.

        Returns:
            Dict: Map of interface names to status
        """
        if not PSUTIL_AVAILABLE:
            return {}

        interfaces = {}
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        for iface in stats:
            # Skip loopback
            if iface == "lo":
                continue

            status = {
                "status": "up" if stats[iface].isup else "down",
                "ip": None,
                "speed": f"{stats[iface].speed}Mbps" if stats[iface].speed > 0 else None,
            }

            if iface in addrs:
                for addr in addrs[iface]:
                    if addr.family == socket.AF_INET:
                        status["ip"] = addr.address
                        break

            interfaces[iface] = status

        return interfaces

    def get_agent_info(self) -> Dict[str, Any]:
        """Get complete agent information.

        Returns:
            Dict: Agent system information
        """
        return {
            "hostname": self.get_hostname(),
            "ip": self.get_ip_address(),
            "uptime_seconds": self.get_uptime_seconds(),
            "cpu_percent": round(self.get_cpu_percent(), 1),
            "memory_percent": round(self.get_memory_percent(), 1),
            "disk_percent": round(self.get_disk_percent(), 1),
        }


# Singleton instance
_metrics_service: Optional[MetricsService] = None


def get_metrics_service() -> MetricsService:
    """Get global metrics service instance.

    Returns:
        MetricsService: Singleton service instance
    """
    global _metrics_service
    if _metrics_service is None:
        _metrics_service = MetricsService()
    return _metrics_service
