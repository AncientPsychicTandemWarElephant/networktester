"""USB device status API endpoints.

SOW-109: USB Export Functionality
"""

import urllib.parse
from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Optional, List
from ..middleware import limiter
from ..services.usb_monitor import usb_monitor

router = APIRouter(tags=["usb"])


class USBDeviceResponse(BaseModel):
    device_path: str
    mount_point: Optional[str]
    label: Optional[str]
    filesystem: Optional[str]
    total_bytes: int
    free_bytes: int
    state: str
    error: str
    is_writable: bool
    vendor: Optional[str]
    model: Optional[str]


class USBStatusResponse(BaseModel):
    devices: List[USBDeviceResponse]
    has_writable_device: bool


@router.get("/usb/status")
@limiter.limit("60/minute")
async def get_usb_status(request: Request) -> USBStatusResponse:
    """Get USB device status.

    Returns:
        USBStatusResponse: Current USB devices and availability
    """
    devices = usb_monitor.get_devices()
    return USBStatusResponse(
        devices=[
            USBDeviceResponse(
                device_path=d.device_path,
                mount_point=d.mount_point,
                label=d.label,
                filesystem=d.filesystem,
                total_bytes=d.total_bytes,
                free_bytes=d.free_bytes,
                state=d.state.value,
                error=d.error.value,
                is_writable=d.is_writable,
                vendor=d.vendor,
                model=d.model,
            )
            for d in devices
        ],
        has_writable_device=usb_monitor.get_primary_device() is not None,
    )


@router.post("/usb/{device_path:path}/eject")
@limiter.limit("10/minute")
async def eject_device(request: Request, device_path: str):
    """Safely eject USB device.

    Args:
        request: HTTP request (for rate limiting)
        device_path: URL-encoded device path (e.g., /dev/sda1)

    Returns:
        dict: Success status
    """
    # URL decode the device path
    device_path = urllib.parse.unquote(device_path)

    # Ensure device path starts with /dev/
    if not device_path.startswith('/dev/'):
        device_path = f'/dev/{device_path}'

    success = await usb_monitor.eject_device(device_path)
    return {"success": success, "device_path": device_path}
