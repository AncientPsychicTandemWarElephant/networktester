"""
SOW-113: Camera Auto-Discovery Service

High-level orchestration that runs the full discovery process.
"""

import asyncio
import logging
from typing import Optional, Callable
from dataclasses import dataclass

from .interface_detection import get_interfaces_with_carrier, InterfaceStatus
from .subnet_probe import probe_subnet_for_camera, SubnetProbeResult, CAMERA_SUBNETS

logger = logging.getLogger(__name__)


@dataclass
class AutoDiscoveryResult:
    success: bool
    camera_ip: Optional[str]
    camera_subnet: Optional[str]
    interface: str
    camera_info: Optional[dict]
    steps_log: list[str]  # For UI feedback


async def auto_discover_camera(
    on_progress: Optional[Callable[[str], None]] = None,
) -> AutoDiscoveryResult:
    """
    Automatically find a camera on any subnet.

    Steps:
    1. Find interfaces with carrier (physical link)
    2. For each interface, try common camera subnets
    3. Return first camera found
    """
    steps_log = []

    def log(msg: str):
        logger.info(msg)
        steps_log.append(msg)
        if on_progress:
            on_progress(msg)

    # Step 1: Find interfaces with carrier
    log("Detecting interfaces with physical link...")
    interfaces = await get_interfaces_with_carrier()
    active_interfaces = [i for i in interfaces if i.has_carrier and i.name.startswith('eth')]

    if not active_interfaces:
        log("ERROR: No interfaces with carrier detected")
        return AutoDiscoveryResult(
            success=False,
            camera_ip=None,
            camera_subnet=None,
            interface="",
            camera_info=None,
            steps_log=steps_log,
        )

    log(f"Found {len(active_interfaces)} active interface(s): {[i.name for i in active_interfaces]}")

    # Step 2: For each interface, probe common subnets
    for iface in active_interfaces:
        log(f"Probing subnets on {iface.name}...")

        # First check if camera is on current subnet
        if iface.current_ip:
            current_subnet = '.'.join(iface.current_ip.split('.')[:3])
            log(f"  Checking current subnet {current_subnet}.x...")

            result = await probe_subnet_for_camera(iface.name, current_subnet)
            if result and result.camera_ip:
                log(f"  FOUND: Camera at {result.camera_ip}")
                return AutoDiscoveryResult(
                    success=True,
                    camera_ip=result.camera_ip,
                    camera_subnet=current_subnet,
                    interface=iface.name,
                    camera_info=result.camera_info,
                    steps_log=steps_log,
                )

        # Try common camera subnets
        for subnet in CAMERA_SUBNETS:
            # Skip if this is the current subnet (already checked)
            if iface.current_ip and iface.current_ip.startswith(subnet):
                continue

            log(f"  Trying {subnet}.x...")
            result = await probe_subnet_for_camera(iface.name, subnet)

            if result and result.camera_ip:
                log(f"  FOUND: Camera at {result.camera_ip} on {subnet}.x")
                return AutoDiscoveryResult(
                    success=True,
                    camera_ip=result.camera_ip,
                    camera_subnet=subnet,
                    interface=iface.name,
                    camera_info=result.camera_info,
                    steps_log=steps_log,
                )

    log("No camera found on any subnet")
    return AutoDiscoveryResult(
        success=False,
        camera_ip=None,
        camera_subnet=None,
        interface="",
        camera_info=None,
        steps_log=steps_log,
    )
