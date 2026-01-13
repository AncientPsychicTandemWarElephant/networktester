"""iperf3 server management endpoints."""

from typing import List
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..services import get_iperf3_service
from ..services.iperf3_service import Iperf3ExecutionError
from ..models.errors import create_error_response, PORT_IN_USE, IPERF3_NOT_INSTALLED
from ..middleware import limiter

router = APIRouter()


class Iperf3StartRequest(BaseModel):
    """Request to start iperf3 server."""
    port: int = Field(5201, ge=5201, le=5210)


class Iperf3StopRequest(BaseModel):
    """Request to stop iperf3 server."""
    port: int = Field(5201, ge=5201, le=5210)


class Iperf3StartMultiRequest(BaseModel):
    """Request to start multiple iperf3 servers."""
    ports: List[int] = Field(..., min_length=1, max_length=10)


@router.post("/iperf3/start", status_code=201)
@limiter.limit("120/minute")
async def start_iperf3_server(request: Request, body: Iperf3StartRequest):
    """Start iperf3 server on a specific port.

    Args:
        request: HTTP request (for rate limiting)
        body: Port configuration

    Returns:
        Iperf3StartResponse: Server information
    """
    iperf3_service = get_iperf3_service()

    if not iperf3_service.is_iperf3_installed():
        error = create_error_response(
            IPERF3_NOT_INSTALLED,
            "iperf3 is not installed on this system",
        )
        raise HTTPException(status_code=503, detail=error.model_dump())

    # Check if already running
    existing_pid = iperf3_service.get_running_pid(body.port)
    if existing_pid:
        error = create_error_response(
            PORT_IN_USE,
            f"iperf3 server already running on port {body.port}",
            {"port": body.port, "pid": existing_pid},
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    try:
        success, pid = iperf3_service.start_server(body.port)
        if success:
            return {
                "status": "started",
                "port": body.port,
                "pid": pid,
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to start iperf3 server")

    except Iperf3ExecutionError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/iperf3/stop")
@limiter.limit("120/minute")
async def stop_iperf3_server(request: Request, body: Iperf3StopRequest):
    """Stop iperf3 server on a specific port.

    Args:
        request: HTTP request (for rate limiting)
        body: Port configuration

    Returns:
        Iperf3StopResponse: Stop status
    """
    iperf3_service = get_iperf3_service()

    if iperf3_service.stop_server(body.port):
        return {
            "status": "stopped",
            "port": body.port,
        }
    else:
        return {
            "status": "stopped",
            "port": body.port,
            "message": "Server was not running",
        }


@router.post("/iperf3/start-multi", status_code=201)
@limiter.limit("120/minute")
async def start_iperf3_multi(request: Request, body: Iperf3StartMultiRequest):
    """Start multiple iperf3 servers for concurrent testing.

    Args:
        request: HTTP request (for rate limiting)
        body: List of ports

    Returns:
        Iperf3StartMultiResponse: Server information
    """
    iperf3_service = get_iperf3_service()

    if not iperf3_service.is_iperf3_installed():
        error = create_error_response(
            IPERF3_NOT_INSTALLED,
            "iperf3 is not installed on this system",
        )
        raise HTTPException(status_code=503, detail=error.model_dump())

    # Validate all ports are in range
    for port in body.ports:
        if port < 5201 or port > 5210:
            raise HTTPException(
                status_code=400,
                detail=f"Port {port} out of valid range (5201-5210)",
            )

    servers = iperf3_service.start_multi_servers(body.ports)

    return {
        "status": "started",
        "servers": servers,
    }


@router.post("/iperf3/stop-all")
@limiter.limit("120/minute")
async def stop_all_iperf3(request: Request):
    """Stop all running iperf3 servers.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        Iperf3StopAllResponse: Number of stopped servers
    """
    iperf3_service = get_iperf3_service()
    stopped = iperf3_service.stop_all_servers()

    return {
        "status": "stopped",
        "stopped_count": stopped,
    }


@router.get("/iperf3/status")
@limiter.limit("100/minute")
async def get_iperf3_status(request: Request):
    """Get status of all iperf3 servers.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        Dict: Server status information
    """
    iperf3_service = get_iperf3_service()
    return iperf3_service.get_server_status()
