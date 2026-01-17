"""iperf3 server management endpoints."""

import asyncio
from typing import List
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..services import get_iperf3_service
from ..services.iperf3_service import Iperf3ExecutionError, Iperf3ParseError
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


# SOW-055: One-shot server request
class Iperf3OneshotRequest(BaseModel):
    """Request to start a one-shot iperf3 server for RX metrics capture."""
    port: int = Field(5201, ge=5201, le=5210)
    duration: int = Field(10, ge=1, le=7200, description="Expected test duration in seconds (1s - 2hr)")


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


# =============================================================================
# SOW-055: One-Shot Server Endpoints for RX Metrics Capture
# =============================================================================

@router.post("/iperf3/start-oneshot", status_code=201)
@limiter.limit("120/minute")
async def start_oneshot_server(request: Request, body: Iperf3OneshotRequest):
    """Start a one-shot iperf3 server that captures metrics.

    Unlike daemon mode, one-shot mode:
    - Accepts exactly one connection then exits
    - Captures JSON output to stdout for RX metrics
    - Returns server_id to retrieve results later

    Args:
        request: HTTP request (for rate limiting)
        body: Port and duration configuration

    Returns:
        {"server_id": str, "port": int}
    """
    iperf3_service = get_iperf3_service()

    if not iperf3_service.is_iperf3_installed():
        error = create_error_response(
            IPERF3_NOT_INSTALLED,
            "iperf3 is not installed on this system",
        )
        raise HTTPException(status_code=503, detail=error.model_dump())

    try:
        success, server_id = await iperf3_service.start_server_oneshot(body.port, body.duration)
        if success:
            return {
                "server_id": server_id,
                "port": body.port,
                "status": "listening",
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to start one-shot server")

    except Iperf3ExecutionError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/iperf3/oneshot-results/{server_id}")
@limiter.limit("100/minute")
async def get_oneshot_results(request: Request, server_id: str, timeout: float = 30.0):
    """Get results from completed one-shot server.

    Blocks until server completes (or timeout).

    Args:
        request: HTTP request (for rate limiting)
        server_id: Server ID from start-oneshot response
        timeout: Max seconds to wait for results (default 30s)

    Returns:
        {
            "intervals": [...],
            "total_bytes": N,
            "avg_throughput_mbps": N,
            "duration_seconds": N
        }
    """
    iperf3_service = get_iperf3_service()

    try:
        results = await iperf3_service.get_server_results(server_id, timeout=timeout)
        return results

    except KeyError:
        raise HTTPException(status_code=404, detail=f"One-shot server {server_id} not found")
    except asyncio.TimeoutError:
        raise HTTPException(status_code=408, detail=f"Timeout waiting for one-shot server results")
    except Iperf3ParseError as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse server results: {e}")


@router.get("/iperf3/oneshot-status/{server_id}")
@limiter.limit("100/minute")
async def get_oneshot_status(request: Request, server_id: str):
    """Get status of a running one-shot server.

    Args:
        request: HTTP request (for rate limiting)
        server_id: Server ID from start-oneshot response

    Returns:
        Server info or 404 if not found
    """
    iperf3_service = get_iperf3_service()

    info = iperf3_service.get_oneshot_server_info(server_id)
    if info is None:
        raise HTTPException(status_code=404, detail=f"One-shot server {server_id} not found")

    return info


@router.post("/iperf3/cleanup-oneshot")
@limiter.limit("60/minute")
async def cleanup_oneshot_servers(request: Request):
    """Cleanup orphaned one-shot servers that exceeded timeout.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        {"cleaned": int}
    """
    iperf3_service = get_iperf3_service()
    cleaned = await iperf3_service.cleanup_oneshot_servers()
    return {"cleaned": cleaned}
