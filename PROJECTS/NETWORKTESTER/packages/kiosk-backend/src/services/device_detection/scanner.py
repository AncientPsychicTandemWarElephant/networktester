"""Device scanner for network scanning."""

import asyncio
import logging
import secrets
import time
from datetime import datetime
from typing import Optional, Any

from .known_devices import KNOWN_DEVICES, get_device_config
from .port_checker import ping_device, check_port
from .models import (
    DeviceStatus,
    PortStatus,
    ScanResult,
    ScanSummary,
    DeviceScanResult,
)

logger = logging.getLogger(__name__)


class DeviceScanner:
    """Scans network for devices and checks their health.

    Provides parallel scanning of known devices with port checking.
    """

    DEFAULT_TIMEOUT_MS = 1000
    MAX_CONCURRENT_SCANS = 30

    def __init__(self):
        """Initialize device scanner."""
        self._scan_history: dict[str, ScanResult] = {}
        self._max_history = 100

    def generate_scan_id(self) -> str:
        """Generate unique scan ID.

        Returns:
            str: Scan ID
        """
        return f"scan_{secrets.token_hex(4)}"

    async def scan(
        self,
        targets: str = "known",
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
        include_ports: bool = True,
        device_ips: Optional[list[str]] = None,
    ) -> ScanResult:
        """Perform a network scan.

        Args:
            targets: "known" for known devices, "all" for subnet scan
            timeout_ms: Timeout per device in milliseconds
            include_ports: Whether to check device-specific ports
            device_ips: Specific IPs to scan (overrides targets)

        Returns:
            ScanResult: Scan results
        """
        scan_id = self.generate_scan_id()
        started_at = datetime.utcnow()
        start_time = time.time()

        result = ScanResult(
            scan_id=scan_id,
            started_at=started_at,
            status="running",
        )

        try:
            # Determine target IPs
            if device_ips:
                target_ips = device_ips
            elif targets == "known":
                target_ips = list(KNOWN_DEVICES.keys())
            elif targets == "all":
                # Full subnet scan (1-254)
                target_ips = [f"10.42.0.{i}" for i in range(1, 255)]
            else:
                target_ips = list(KNOWN_DEVICES.keys())

            # Scan all devices concurrently with semaphore for limit
            semaphore = asyncio.Semaphore(self.MAX_CONCURRENT_SCANS)

            async def scan_with_limit(ip: str) -> DeviceScanResult:
                async with semaphore:
                    return await self._scan_device(ip, timeout_ms, include_ports)

            tasks = [scan_with_limit(ip) for ip in target_ips]
            device_results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            summary = ScanSummary(total_devices=0)
            devices = []
            unknown_devices = []

            for res in device_results:
                if isinstance(res, Exception):
                    logger.error(f"Scan error: {res}")
                    continue

                if res.is_known:
                    devices.append(res)
                    summary.total_devices += 1

                    if res.status == DeviceStatus.ONLINE:
                        summary.online += 1
                    elif res.status == DeviceStatus.OFFLINE:
                        summary.offline += 1
                    elif res.status == DeviceStatus.DEGRADED:
                        summary.degraded += 1
                else:
                    # Unknown device that responded
                    if res.status != DeviceStatus.OFFLINE:
                        unknown_devices.append({
                            "ip": res.ip,
                            "ping_ms": res.ping_ms,
                        })

            result.status = "completed"
            result.duration_ms = (time.time() - start_time) * 1000
            result.summary = summary
            result.devices = devices
            result.unknown_devices = unknown_devices

        except Exception as e:
            logger.exception(f"Scan failed: {e}")
            result.status = "failed"
            result.duration_ms = (time.time() - start_time) * 1000

        # Store in history
        self._scan_history[scan_id] = result
        self._cleanup_history()

        return result

    async def _scan_device(
        self,
        ip: str,
        timeout_ms: int,
        include_ports: bool,
    ) -> DeviceScanResult:
        """Scan a single device.

        Args:
            ip: Device IP address
            timeout_ms: Timeout in milliseconds
            include_ports: Whether to check ports

        Returns:
            DeviceScanResult: Device scan result
        """
        config = get_device_config(ip)
        is_known = config is not None

        if config:
            name = config["name"]
            device_type = config["type"]
            tests = config.get("tests", ["ping"])
        else:
            name = "Unknown"
            device_type = "unknown"
            tests = ["ping"]

        # Ping first
        ping_ok, ping_ms = await ping_device(ip, timeout_ms)

        if not ping_ok:
            return DeviceScanResult(
                ip=ip,
                name=name,
                type=device_type,
                status=DeviceStatus.OFFLINE,
                ping_ms=None,
                ports={},
                is_known=is_known,
            )

        # Check ports if requested
        ports: dict[str, Any] = {}

        if include_ports and is_known:
            port_specs = [t for t in tests if t.startswith("tcp:") or t.startswith("udp:")]

            if port_specs:
                port_tasks = [check_port(ip, spec, timeout_ms) for spec in port_specs]
                port_results = await asyncio.gather(*port_tasks, return_exceptions=True)

                for spec, res in zip(port_specs, port_results):
                    if isinstance(res, Exception):
                        continue
                    # Extract port number for key
                    port_num = spec.split(":")[1]
                    ports[port_num] = res

        # Determine status
        status = self._determine_status(config, ping_ok, ports)

        return DeviceScanResult(
            ip=ip,
            name=name,
            type=device_type,
            status=status,
            ping_ms=ping_ms,
            ports=ports,
            is_known=is_known,
        )

    def _determine_status(
        self,
        config: Optional[dict[str, Any]],
        ping_ok: bool,
        ports: dict[str, Any],
    ) -> DeviceStatus:
        """Determine device status based on scan results.

        Args:
            config: Device configuration
            ping_ok: Whether ping succeeded
            ports: Port check results

        Returns:
            DeviceStatus: Determined status
        """
        if not ping_ok:
            return DeviceStatus.OFFLINE

        if config is None:
            return DeviceStatus.ONLINE

        # Get required ports from config
        tests = config.get("tests", [])
        required_ports = [t for t in tests if t.startswith("tcp:") or t.startswith("udp:")]

        if not required_ports:
            # No port requirements, ping is enough
            return DeviceStatus.ONLINE

        # Count open ports
        open_ports = 0
        for port_spec in required_ports:
            port_num = port_spec.split(":")[1]
            port_result = ports.get(port_num)
            if port_result and port_result.status == PortStatus.OPEN:
                open_ports += 1

        if open_ports == len(required_ports):
            return DeviceStatus.ONLINE
        elif open_ports > 0:
            return DeviceStatus.DEGRADED
        else:
            # Ping ok but no ports responding
            return DeviceStatus.OFFLINE

    def get_scan_result(self, scan_id: str) -> Optional[ScanResult]:
        """Get a previous scan result.

        Args:
            scan_id: Scan identifier

        Returns:
            ScanResult: Scan result or None
        """
        return self._scan_history.get(scan_id)

    def _cleanup_history(self) -> None:
        """Clean up old scan history."""
        if len(self._scan_history) > self._max_history:
            # Remove oldest entries
            sorted_ids = sorted(
                self._scan_history.keys(),
                key=lambda x: self._scan_history[x].started_at,
            )
            for scan_id in sorted_ids[: len(sorted_ids) - self._max_history]:
                del self._scan_history[scan_id]


# Singleton instance
_device_scanner: Optional[DeviceScanner] = None


def get_device_scanner() -> DeviceScanner:
    """Get global device scanner instance.

    Returns:
        DeviceScanner: Singleton instance
    """
    global _device_scanner
    if _device_scanner is None:
        _device_scanner = DeviceScanner()
    return _device_scanner
