"""Health check endpoint."""

import socket
import time
from datetime import datetime

import psutil
from fastapi import APIRouter, Request

from ..services import get_agent_client, get_interface_manager, get_config_service
from ..services.agent_client import AgentClientError
from ..middleware import limiter

router = APIRouter()


def get_kiosk_ip() -> str:
    """Get Kiosk IP address.

    Tries to detect actual IP, falls back to configured default.

    Returns:
        str: Kiosk IP address
    """
    try:
        # Try to get IP from eth0 interface
        addrs = psutil.net_if_addrs()
        if "eth0" in addrs:
            for addr in addrs["eth0"]:
                if addr.family.name == "AF_INET":
                    return addr.address
    except Exception:
        pass
    return "10.42.0.50"  # Default fallback


def get_kiosk_info() -> dict:
    """Get Kiosk system information.

    Returns:
        dict: System info
    """
    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time

    return {
        "hostname": socket.gethostname(),
        "ip": get_kiosk_ip(),
        "uptime_seconds": int(uptime_seconds),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
    }


@router.get("/health")
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Get Kiosk and Agent health status.

    Returns comprehensive health information including:
    - Kiosk system metrics
    - Agent connection status
    - USB-ETH adapter status

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Complete health information
    """
    agent_client = get_agent_client()
    interface_manager = get_interface_manager()
    config_service = get_config_service()

    # Get Agent IP from config
    agent_config = config_service.get_agent_config()
    agent_ip = agent_config.get("ip", "10.42.0.51")

    # Get Kiosk info
    kiosk_info = get_kiosk_info()

    # Get Agent status
    agent_status = {
        "status": "disconnected",
        "ip": agent_ip,
        "ping_ms": None,
        "last_seen": None,
        "api_version": None,
    }

    try:
        ping_ms = await agent_client.ping()
        agent_health = await agent_client.health_check()

        agent_status = {
            "status": "connected",
            "ip": agent_ip,
            "ping_ms": round(ping_ms, 2),
            "last_seen": datetime.utcnow().isoformat() + "Z",
            "api_version": agent_health.get("api_version", "unknown"),
        }
    except AgentClientError:
        pass

    # Get interface status
    interfaces = interface_manager.get_all_interfaces()

    # Determine overall health
    status = "healthy"
    if agent_status["status"] == "disconnected":
        status = "degraded"
    if kiosk_info["cpu_percent"] > 90 or kiosk_info["memory_percent"] > 90:
        status = "degraded"
    if kiosk_info["disk_percent"] > 95:
        status = "unhealthy"

    return {
        "status": status,
        "api_version": "1.0.0",
        "kiosk_version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "kiosk": kiosk_info,
        "agent": agent_status,
        "interfaces": interfaces,
    }
