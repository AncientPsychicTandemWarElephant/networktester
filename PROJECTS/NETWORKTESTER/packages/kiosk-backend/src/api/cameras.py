"""
SOW-110: Camera Discovery API Endpoints (REQ-3)
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Optional
import asyncio
import subprocess
import logging

from ..services.camera_discovery import camera_discovery, DiscoveredCamera
from ..services.onvif_discovery import onvif_discovery
from ..services.camera_autodiscovery import auto_discover_camera, AutoDiscoveryResult

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cameras", tags=["cameras"])


class SubnetScanRequest(BaseModel):
    subnet: str           # e.g., "10.0.0"
    start: int = 1
    end: int = 254


class CameraResponse(BaseModel):
    ip: str
    rtsp_port: Optional[int]
    http_port: Optional[int]
    rtsp_path: Optional[str]
    name: Optional[str]
    is_reachable: bool
    protocol: Optional[str] = None       # "rtsp" or "onvif"
    is_verified: bool = False            # True if confirmed via API probe
    manufacturer: Optional[str] = None   # e.g., "Parantek"
    sensor_name: Optional[str] = None    # e.g., "IMX327"
    firmware: Optional[str] = None       # Firmware version
    resolution: Optional[str] = None     # e.g., "1920x1080"


class ScanProgressResponse(BaseModel):
    current: int
    total: int
    cameras_found: int
    is_complete: bool


# In-memory state for current scan
_scan_state = {
    "cameras": [],
    "progress": {"current": 0, "total": 0},
    "is_scanning": False,
}


@router.post("/scan")
async def start_camera_scan(request: Request, body: SubnetScanRequest):
    """Start scanning a subnet for cameras."""
    if _scan_state["is_scanning"]:
        return {"error": "Scan already in progress"}

    _scan_state["is_scanning"] = True
    _scan_state["cameras"] = []
    _scan_state["progress"] = {"current": 0, "total": body.end - body.start + 1}

    def on_progress(current: int, total: int):
        _scan_state["progress"] = {"current": current, "total": total}

    def on_found(camera: DiscoveredCamera):
        _scan_state["cameras"].append(camera)

    # Run scan in background
    asyncio.create_task(_run_scan(body, on_progress, on_found))

    return {"status": "started", "total": body.end - body.start + 1}


async def _run_scan(request: SubnetScanRequest, on_progress, on_found):
    """Run combined ONVIF and port scan."""
    try:
        # First, try ONVIF WS-Discovery (fast, broadcast-based)
        logger.info("Starting ONVIF discovery...")
        onvif_cameras = await onvif_discovery.discover(timeout=3.0)

        # Convert ONVIF results to DiscoveredCamera
        for cam in onvif_cameras:
            discovered = DiscoveredCamera(
                ip=cam["ip"],
                rtsp_port=554,  # Default RTSP port for ONVIF cameras
                name=f"ONVIF Camera",
            )
            on_found(discovered)

        # Then, fall back to port scanning for non-ONVIF cameras
        logger.info(f"Starting port scan on {request.subnet}.{request.start}-{request.end}")
        scanned_cameras = await camera_discovery.scan_subnet(
            request.subnet,
            request.start,
            request.end,
            on_progress,
            on_found
        )

        # Note: Duplicates possible if camera found by both ONVIF and port scan
        # Frontend should dedupe by IP

    except Exception as e:
        logger.error(f"Camera scan error: {e}")
    finally:
        _scan_state["is_scanning"] = False


@router.post("/scan/cancel")
async def cancel_camera_scan():
    """Cancel ongoing camera scan."""
    camera_discovery.cancel()
    _scan_state["is_scanning"] = False
    return {"status": "cancelled"}


@router.get("/scan/progress")
async def get_scan_progress() -> ScanProgressResponse:
    """Get current scan progress."""
    return ScanProgressResponse(
        current=_scan_state["progress"]["current"],
        total=_scan_state["progress"]["total"],
        cameras_found=len(_scan_state["cameras"]),
        is_complete=not _scan_state["is_scanning"],
    )


@router.get("/discovered")
async def get_discovered_cameras() -> list[CameraResponse]:
    """Get list of discovered cameras."""
    # Dedupe by IP (prefer first found, which is usually ONVIF)
    seen_ips = set()
    unique_cameras = []

    for c in _scan_state["cameras"]:
        if c.ip not in seen_ips:
            seen_ips.add(c.ip)
            unique_cameras.append(c)

    return [
        CameraResponse(
            ip=c.ip,
            rtsp_port=c.rtsp_port,
            http_port=c.http_port,
            rtsp_path=c.rtsp_path,
            name=c.name,
            is_reachable=c.is_reachable,
            is_verified=c.is_verified,
            manufacturer=c.manufacturer,
            sensor_name=c.sensor_name,
            firmware=c.firmware,
            resolution=c.resolution,
        )
        for c in unique_cameras
    ]


@router.post("/onvif/discover")
async def discover_onvif_cameras(timeout: float = 3.0):
    """Run ONVIF WS-Discovery only."""
    cameras = await onvif_discovery.discover(timeout=timeout)
    return {"cameras": cameras, "count": len(cameras)}


@router.get("/subnets")
async def get_available_subnets():
    """Get available network subnets from Pi's interfaces plus common camera subnets."""
    try:
        result = subprocess.run(
            ["ip", "-4", "-o", "addr", "show"],
            capture_output=True,
            text=True
        )

        subnets = []
        seen_subnets = set()

        for line in result.stdout.strip().split('\n'):
            parts = line.split()
            if len(parts) >= 4:
                iface = parts[1]
                ip_cidr = parts[3]
                ip = ip_cidr.split('/')[0]
                # Get first 3 octets
                octets = ip.split('.')
                if len(octets) == 4:
                    subnet = '.'.join(octets[:3])
                    if subnet not in seen_subnets:
                        seen_subnets.add(subnet)
                        subnets.append({
                            "interface": iface,
                            "subnet": subnet,
                            "ip": ip,
                        })

        # Add common camera subnets if not already present
        common_camera_subnets = [
            ("192.168.1", "Camera default"),
            ("192.168.0", "Camera alt"),
        ]
        for subnet, label in common_camera_subnets:
            if subnet not in seen_subnets:
                subnets.append({
                    "interface": label,
                    "subnet": subnet,
                    "ip": f"{subnet}.x",
                })

        return {"subnets": subnets}
    except Exception as e:
        logger.error(f"Failed to get subnets: {e}")
        return {"subnets": [], "error": str(e)}


# SOW-113: Auto-Discovery Endpoints

class AutoDiscoveryResponse(BaseModel):
    success: bool
    camera_ip: Optional[str]
    camera_subnet: Optional[str]
    interface: str
    camera_info: Optional[dict]
    steps_log: list[str]


@router.post("/auto-discover")
async def start_auto_discovery() -> AutoDiscoveryResponse:
    """
    Automatically discover a camera on any subnet.

    This will:
    1. Detect interfaces with physical link
    2. Probe common camera subnets (192.168.1.x, 192.168.0.x, etc.)
    3. Return camera info if found

    Note: Requires sudo access for temporary IP assignment.
    """
    result = await auto_discover_camera()

    return AutoDiscoveryResponse(
        success=result.success,
        camera_ip=result.camera_ip,
        camera_subnet=result.camera_subnet,
        interface=result.interface,
        camera_info=result.camera_info,
        steps_log=result.steps_log,
    )


class ConfigureSubnetRequest(BaseModel):
    interface: str
    subnet: str
    ip_suffix: int = 1  # e.g., 1 for 192.168.1.1


class ConfigureSubnetResponse(BaseModel):
    success: bool
    assigned_ip: str
    message: str


@router.post("/configure-subnet")
async def configure_subnet_for_camera(request: ConfigureSubnetRequest) -> ConfigureSubnetResponse:
    """
    Permanently configure an interface for a camera subnet.

    Use this after auto-discovery finds a camera to make the
    configuration persistent.
    """
    ip = f"{request.subnet}.{request.ip_suffix}/24"

    try:
        # Add IP address
        subprocess.run(
            ['sudo', 'ip', 'addr', 'add', ip, 'dev', request.interface],
            check=True, capture_output=True
        )

        return ConfigureSubnetResponse(
            success=True,
            assigned_ip=ip,
            message=f"Assigned {ip} to {request.interface}",
        )
    except subprocess.CalledProcessError as e:
        return ConfigureSubnetResponse(
            success=False,
            assigned_ip="",
            message=f"Failed to assign IP: {e.stderr.decode() if e.stderr else str(e)}",
        )
