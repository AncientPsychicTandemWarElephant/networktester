"""Device management endpoints."""

from fastapi import APIRouter, HTTPException, Request

from ..services import get_interface_manager, get_agent_client
from ..services.agent_client import AgentClientError
from ..models.errors import create_error_response, AGENT_UNREACHABLE
from ..middleware import limiter

router = APIRouter()


@router.get("/devices/scan")
@limiter.limit("2/minute")
async def scan_devices(request: Request):
    """Scan for connected devices.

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
