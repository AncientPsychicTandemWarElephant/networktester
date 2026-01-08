"""Health check endpoint."""

from datetime import datetime
from fastapi import APIRouter, Request

from ..services import get_metrics_service, get_iperf3_service
from ..middleware import limiter

router = APIRouter()


@router.get("/health")
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Get agent health status.

    Returns comprehensive health information including:
    - Agent system metrics (CPU, memory, disk)
    - iperf3 server status
    - Network interface status

    Returns:
        HealthResponse: Complete health information
    """
    metrics_service = get_metrics_service()
    iperf3_service = get_iperf3_service()

    # Get agent info
    agent_info = metrics_service.get_agent_info()

    # Get iperf3 status
    iperf3_status = iperf3_service.get_server_status()

    # Get interface status
    interfaces = metrics_service.get_all_interfaces()

    # Determine overall health status
    status = "healthy"
    if agent_info["cpu_percent"] > 90 or agent_info["memory_percent"] > 90:
        status = "degraded"
    if agent_info["disk_percent"] > 95:
        status = "unhealthy"

    return {
        "status": status,
        "api_version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "agent": agent_info,
        "iperf3": iperf3_status,
        "interfaces": interfaces,
    }
