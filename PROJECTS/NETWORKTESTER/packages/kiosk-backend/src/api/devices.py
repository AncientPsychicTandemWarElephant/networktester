"""Device management endpoints."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

from ..services import get_interface_manager, get_agent_client
from ..services.agent_client import AgentClientError
from ..services.device_detection import (
    get_device_scanner,
    get_watch_service,
    get_all_known_devices,
)
from ..models.errors import create_error_response, AGENT_UNREACHABLE
from ..middleware import limiter

router = APIRouter()


# Request/Response models
class ScanRequest(BaseModel):
    """Request body for scan endpoint."""

    targets: str = "known"
    timeout_ms: int = 1000
    include_ports: bool = True
    device_ips: Optional[list[str]] = None


class WatchStartRequest(BaseModel):
    """Request body for watch start endpoint."""

    device_ip: str
    poll_interval_ms: int = 2000
    include_ports: bool = True


# Scan endpoints
@router.post("/devices/scan")
@limiter.limit("10/minute")
async def start_scan(request: Request, body: ScanRequest):
    """Trigger a network scan.

    Scans the robotics network for known devices, checking ping
    and optionally port availability.

    Args:
        request: HTTP request (for rate limiting)
        body: Scan configuration

    Returns:
        dict: Scan results with device statuses
    """
    scanner = get_device_scanner()

    result = await scanner.scan(
        targets=body.targets,
        timeout_ms=body.timeout_ms,
        include_ports=body.include_ports,
        device_ips=body.device_ips,
    )

    return result.to_dict()


@router.get("/devices/scan/{scan_id}")
@limiter.limit("60/minute")
async def get_scan_result(request: Request, scan_id: str):
    """Get results from a previous scan.

    Args:
        request: HTTP request (for rate limiting)
        scan_id: Scan identifier

    Returns:
        dict: Scan results

    Raises:
        HTTPException: 404 if scan not found
    """
    scanner = get_device_scanner()
    result = scanner.get_scan_result(scan_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=create_error_response(
                code="SCAN_NOT_FOUND",
                message=f"Scan {scan_id} not found or expired",
                details={"scan_id": scan_id},
            ),
        )

    return result.to_dict()


# Watch endpoints
@router.post("/devices/watch/start", status_code=201)
@limiter.limit("5/minute")
async def start_watch(request: Request, body: WatchStartRequest):
    """Start continuous polling of a device.

    Creates a watch session that continuously polls a device
    and tracks status changes.

    Args:
        request: HTTP request (for rate limiting)
        body: Watch configuration

    Returns:
        dict: Watch session info
    """
    watch_service = get_watch_service()

    try:
        result = await watch_service.start_watch(
            device_ip=body.device_ip,
            poll_interval_ms=body.poll_interval_ms,
            include_ports=body.include_ports,
        )
        return result.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                code="WATCH_LIMIT_EXCEEDED",
                message=str(e),
                details={"limit": watch_service.MAX_CONCURRENT_WATCHES},
            ),
        )


@router.get("/devices/watch/{watch_id}")
@limiter.limit("60/minute")
async def get_watch_status(request: Request, watch_id: str):
    """Get current status from watch session.

    Args:
        request: HTTP request (for rate limiting)
        watch_id: Watch session identifier

    Returns:
        dict: Watch session status

    Raises:
        HTTPException: 404 if watch not found
    """
    watch_service = get_watch_service()
    result = watch_service.get_watch(watch_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=create_error_response(
                code="WATCH_NOT_FOUND",
                message=f"Watch session {watch_id} not found",
                details={"watch_id": watch_id},
            ),
        )

    return result.to_dict()


@router.post("/devices/watch/{watch_id}/stop")
@limiter.limit("60/minute")
async def stop_watch(request: Request, watch_id: str):
    """Stop a watch session.

    Args:
        request: HTTP request (for rate limiting)
        watch_id: Watch session identifier

    Returns:
        dict: Final watch session status

    Raises:
        HTTPException: 404 if watch not found
    """
    watch_service = get_watch_service()
    result = watch_service.stop_watch(watch_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=create_error_response(
                code="WATCH_NOT_FOUND",
                message=f"Watch session {watch_id} not found",
                details={"watch_id": watch_id},
            ),
        )

    return result.to_dict()


# Known devices endpoint
@router.get("/devices/known")
@limiter.limit("100/minute")
async def get_known_devices(request: Request):
    """Get the known device database.

    Returns list of all known devices on the robotics network
    with their expected tests.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Known devices list
    """
    devices = get_all_known_devices()

    return {
        "devices": devices,
        "total": len(devices),
    }


# Legacy endpoints (kept for compatibility)
@router.get("/devices/scan")
@limiter.limit("2/minute")
async def scan_devices(request: Request):
    """Scan for connected devices (legacy endpoint).

    This endpoint returns the status of all configured ports/interfaces.
    Can optionally proxy to Agent for additional device information.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Device scan results
    """
    interface_manager = get_interface_manager()
    agent_client = get_agent_client()

    # Get local interface status
    interfaces = interface_manager.get_all_interfaces()
    available_ports = interface_manager.get_available_ports()

    # Get Agent status
    agent_status = None
    try:
        agent_health = await agent_client.health_check()
        agent_status = {
            "connected": True,
            "interfaces": agent_health.get("interfaces", {}),
        }
    except AgentClientError:
        agent_status = {"connected": False}

    # Build port status list
    port_status = []
    for port in ["tether", "port1", "port2", "port3", "port4", "port5"]:
        status = interface_manager.get_port_status(port)
        if status:
            port_status.append({
                "port": port,
                "interface": status.get("interface"),
                "link": status.get("status"),
                "ip": status.get("ip"),
                "speed": status.get("speed"),
                "namespace": status.get("namespace"),
            })

    return {
        "kiosk_ports": port_status,
        "available_ports": available_ports,
        "agent": agent_status,
    }


@router.get("/devices/ports")
@limiter.limit("100/minute")
async def get_ports(request: Request):
    """Get status of all configured ports.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Port status
    """
    interface_manager = get_interface_manager()

    ports = []
    for port_name in ["tether", "port1", "port2", "port3", "port4", "port5"]:
        status = interface_manager.get_port_status(port_name)
        if status:
            ports.append({
                "name": port_name,
                "interface": status.get("interface"),
                "link_up": status.get("status") == "up",
                "ip": status.get("ip"),
                "speed": status.get("speed"),
                "namespace": status.get("namespace"),
            })

    return {"ports": ports}


@router.get("/devices/agent")
@limiter.limit("60/minute")
async def get_agent_status(request: Request):
    """Get Agent connection status.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Agent status
    """
    agent_client = get_agent_client()

    try:
        ping_ms = await agent_client.ping()
        health = await agent_client.health_check()

        return {
            "connected": True,
            "ip": "10.42.0.51",
            "ping_ms": round(ping_ms, 2),
            "api_version": health.get("api_version"),
            "status": health.get("status"),
            "iperf3": health.get("iperf3", {}),
        }

    except AgentClientError as e:
        return {
            "connected": False,
            "ip": "10.42.0.51",
            "error": str(e),
        }
