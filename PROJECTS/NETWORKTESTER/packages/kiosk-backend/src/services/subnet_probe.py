"""
SOW-113: Subnet Probe Service

Temporarily adds IPs to interfaces and probes common camera subnets.
"""

import asyncio
import subprocess
import logging
from typing import Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Common camera subnets to probe (in order of likelihood)
CAMERA_SUBNETS = [
    '192.168.1',   # Most common default
    '192.168.0',   # Second most common
    '10.0.0',      # Enterprise/custom
    '172.16.0',    # Enterprise
]


@dataclass
class SubnetProbeResult:
    subnet: str
    interface: str
    camera_ip: Optional[str]
    camera_info: Optional[dict]


async def probe_subnet_for_camera(
    interface: str,
    subnet: str,
    probe_ip: str = '1',  # IP to assign to interface (e.g., 192.168.1.1)
    timeout: float = 5.0,
) -> Optional[SubnetProbeResult]:
    """
    Temporarily add IP to interface and scan subnet for cameras.

    1. Add temporary IP (e.g., 192.168.1.1/24)
    2. Scan subnet range for Parantek API response
    3. Remove temporary IP
    4. Return camera info if found
    """
    temp_ip = f"{subnet}.{probe_ip}/24"

    try:
        # Add temporary IP
        add_result = subprocess.run(
            ['sudo', 'ip', 'addr', 'add', temp_ip, 'dev', interface],
            capture_output=True, text=True
        )
        if add_result.returncode != 0:
            # May fail if IP already exists (EEXIST) - continue anyway
            if 'RTNETLINK answers: File exists' not in add_result.stderr:
                logger.warning(f"Failed to add temp IP {temp_ip}: {add_result.stderr}")
                return None

        # Allow network stack to settle
        await asyncio.sleep(0.5)

        # Quick scan: probe common camera IPs first
        # Cameras often use .31, .100, .64, .10, etc.
        priority_ips = [31, 100, 64, 10, 11, 12, 13, 1, 2]

        for ip_suffix in priority_ips:
            camera_ip = f"{subnet}.{ip_suffix}"
            camera_info = await _probe_parantek_api(camera_ip)

            if camera_info:
                return SubnetProbeResult(
                    subnet=subnet,
                    interface=interface,
                    camera_ip=camera_ip,
                    camera_info=camera_info,
                )

        # If not found in priority IPs, do quick ARP scan
        # This finds any device that responds, then probe those
        active_ips = await _arp_scan(subnet, interface, timeout=2.0)

        for ip in active_ips:
            if int(ip.split('.')[-1]) in priority_ips:
                continue  # Already checked

            camera_info = await _probe_parantek_api(ip)
            if camera_info:
                return SubnetProbeResult(
                    subnet=subnet,
                    interface=interface,
                    camera_ip=ip,
                    camera_info=camera_info,
                )

        return None

    finally:
        # Always remove temporary IP
        subprocess.run(
            ['sudo', 'ip', 'addr', 'del', temp_ip, 'dev', interface],
            capture_output=True  # Ignore errors if already removed
        )


async def _arp_scan(subnet: str, interface: str, timeout: float = 2.0) -> list[str]:
    """
    Quick ARP scan to find active devices on subnet.
    Uses arping if available.
    """
    active_ips = []

    # Try arping first (fast, single target)
    # Scan common camera IP suffixes
    scan_targets = [31, 100, 64, 10, 11, 12, 13, 1, 2, 50, 51, 52]

    tasks = []
    for suffix in scan_targets:
        ip = f"{subnet}.{suffix}"
        tasks.append(_arping_check(ip, interface, timeout=0.5))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    for i, result in enumerate(results):
        if result is True:
            active_ips.append(f"{subnet}.{scan_targets[i]}")

    return active_ips


async def _arping_check(ip: str, interface: str, timeout: float = 0.5) -> bool:
    """Check if IP responds to ARP.

    Requires: arping (iputils-arping package)
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            'arping', '-c', '1', '-w', str(timeout), '-I', interface, ip,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await asyncio.wait_for(proc.wait(), timeout=timeout + 1)
        return proc.returncode == 0
    except (asyncio.TimeoutError, asyncio.CancelledError, FileNotFoundError, OSError):
        # FileNotFoundError: arping not installed
        # OSError: general subprocess errors
        return False


async def _probe_parantek_api(ip: str, port: int = 80) -> Optional[dict]:
    """
    Quick probe for Parantek camera API.
    Returns camera info dict if found, None otherwise.
    """
    try:
        import httpx
    except ImportError:
        logger.warning("httpx not installed, cannot probe Parantek API")
        return None

    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(
                f"http://{ip}:{port}/xml_4.xml",
                auth=("admin", "admin")
            )

            if response.status_code == 200 and "<SENSOR_NAME>" in response.text:
                # Parse basic info
                import re

                def extract(tag: str) -> Optional[str]:
                    match = re.search(f"<{tag}>([^<]*)</{tag}>", response.text)
                    return match.group(1) if match else None

                return {
                    "sensor_name": extract("SENSOR_NAME"),
                    "firmware": extract("VERSION"),
                    "resolution": f"{extract('SENSOR_WIDTH')}x{extract('SENSOR_HEIGHT')}",
                }
    except Exception as e:
        # RequestError, TimeoutException, HTTPStatusError, etc.
        logger.debug(f"Parantek API probe failed for {ip}: {e}")

    return None
