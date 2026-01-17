"""
SOW-110: Camera Discovery Service

Discovers IP cameras on specified subnets by scanning for common camera ports.
"""

import asyncio
from dataclasses import dataclass
from typing import Optional, Callable
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CameraProtocol(Enum):
    RTSP = "rtsp"
    HTTP = "http"
    ONVIF = "onvif"


@dataclass
class DiscoveredCamera:
    ip: str
    rtsp_port: Optional[int] = None      # Usually 554
    http_port: Optional[int] = None      # Usually 80 or 8080
    rtsp_path: Optional[str] = None      # e.g., "/Streaming/Channels/101"
    name: Optional[str] = None           # From HTTP probe or ONVIF
    manufacturer: Optional[str] = None
    is_reachable: bool = True


class CameraDiscoveryService:
    """Discovers IP cameras on specified subnets."""

    # Common RTSP paths to probe
    RTSP_PATHS = [
        "/",
        "/Streaming/Channels/101",       # Hikvision
        "/cam/realmonitor",              # Dahua
        "/live/ch00_0",                  # Generic
        "/stream1",                      # Generic
        "/h264Preview_01_main",          # Reolink
    ]

    CAMERA_PORTS = {
        "rtsp": [554, 8554],
        "http": [80, 8080, 8000],
    }

    def __init__(self):
        self._scan_active = False
        self._cancel_requested = False

    async def scan_subnet(
        self,
        subnet: str,              # e.g., "10.0.0"
        start: int = 1,
        end: int = 254,
        on_progress: Optional[Callable[[int, int], None]] = None,
        on_found: Optional[Callable[[DiscoveredCamera], None]] = None,
    ) -> list[DiscoveredCamera]:
        """
        Scan a subnet range for cameras.

        Args:
            subnet: First 3 octets, e.g., "10.0.0"
            start: Start of range (1-254)
            end: End of range (1-254)
            on_progress: Callback(current, total)
            on_found: Callback(camera) when camera discovered

        Returns:
            List of discovered cameras
        """
        self._scan_active = True
        self._cancel_requested = False
        cameras = []
        total = end - start + 1

        logger.info(f"Starting camera scan on {subnet}.{start}-{end}")

        # Scan in batches of 10 for performance
        batch_size = 10

        for batch_start in range(start, end + 1, batch_size):
            if self._cancel_requested:
                logger.info("Camera scan cancelled")
                break

            batch_end = min(batch_start + batch_size, end + 1)
            batch_ips = [f"{subnet}.{i}" for i in range(batch_start, batch_end)]

            # Parallel port check for batch
            tasks = [self._check_camera(ip) for ip in batch_ips]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, DiscoveredCamera) and result.rtsp_port:
                    cameras.append(result)
                    logger.info(f"Found camera at {result.ip}:{result.rtsp_port}")
                    if on_found:
                        on_found(result)

            if on_progress:
                on_progress(batch_end - start, total)

        self._scan_active = False
        logger.info(f"Camera scan complete. Found {len(cameras)} cameras")
        return cameras

    async def _check_camera(self, ip: str) -> Optional[DiscoveredCamera]:
        """Check if IP has camera ports open."""
        camera = DiscoveredCamera(ip=ip)

        # Check RTSP ports
        for port in self.CAMERA_PORTS["rtsp"]:
            if await self._is_port_open(ip, port, timeout=0.5):
                camera.rtsp_port = port
                break

        # Check HTTP ports
        for port in self.CAMERA_PORTS["http"]:
            if await self._is_port_open(ip, port, timeout=0.5):
                camera.http_port = port
                break

        # Only return if RTSP port found
        if camera.rtsp_port:
            # Try to get camera name from HTTP
            if camera.http_port:
                camera.name = await self._probe_http_name(ip, camera.http_port)
            return camera

        return None

    async def _is_port_open(self, ip: str, port: int, timeout: float = 1.0) -> bool:
        """Check if a TCP port is open."""
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=timeout
            )
            writer.close()
            await writer.wait_closed()
            return True
        except (asyncio.TimeoutError, ConnectionRefusedError, OSError):
            return False

    async def _probe_http_name(self, ip: str, port: int) -> Optional[str]:
        """Try to get camera name/model from HTTP headers."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=1.0
            )
            writer.write(b"GET / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
            await writer.drain()

            response = await asyncio.wait_for(reader.read(1024), timeout=1.0)
            writer.close()
            await writer.wait_closed()

            # Parse Server header
            for line in response.decode(errors='ignore').split('\r\n'):
                if line.lower().startswith('server:'):
                    return line.split(':', 1)[1].strip()

            return None
        except Exception:
            return None

    def cancel(self):
        """Cancel ongoing scan."""
        self._cancel_requested = True

    @property
    def is_scanning(self) -> bool:
        """Check if a scan is currently active."""
        return self._scan_active


# Singleton instance
camera_discovery = CameraDiscoveryService()
