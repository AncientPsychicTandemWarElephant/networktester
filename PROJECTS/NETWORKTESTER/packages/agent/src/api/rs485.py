"""SOW-044: RS485 serial traffic API endpoints."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Optional

from ..services.rs485_responder import (
    get_rs485_responder,
    RS485ResponderError,
    RS485_PORT_RANGE_START,
    RS485_PORT_RANGE_END,
)
from ..middleware import limiter

router = APIRouter()


class RS485StartResponderRequest(BaseModel):
    """Request to start RS485 responder."""
    port: int = Field(
        RS485_PORT_RANGE_START,
        ge=RS485_PORT_RANGE_START,
        le=RS485_PORT_RANGE_END,
        description="TCP port to listen on (5220-5229)"
    )
    duration: int = Field(
        10,
        ge=1,
        le=7200,
        description="Expected duration in seconds (1s - 2hr)"
    )
    profile: str = Field(
        "rs485-standard",
        description="RS485 profile: rs485-slow, rs485-standard, rs485-fast"
    )


@router.post("/rs485/start-responder", status_code=201)
@limiter.limit("60/minute")
async def start_rs485_responder(request: Request, body: RS485StartResponderRequest):
    """Start RS485 responder on specified port.

    The responder listens for TCP connections and responds to RS485
    command packets. Call this BEFORE starting the command sender.

    Args:
        request: HTTP request (for rate limiting)
        body: Responder configuration

    Returns:
        dict: {responder_id, status, port}
    """
    responder = get_rs485_responder()

    try:
        responder_id = await responder.start_responder(
            port=body.port,
            duration=body.duration,
            profile=body.profile,
        )

        return {
            "responder_id": responder_id,
            "status": "listening",
            "port": body.port,
            "profile": body.profile,
            "message": f"RS485 responder ready on TCP port {body.port}",
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RS485ResponderError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rs485/{responder_id}/results")
@limiter.limit("60/minute")
async def get_rs485_results(
    request: Request,
    responder_id: str,
    commands_sent: int = 0,
):
    """Get validation results for an RS485 responder.

    Call this AFTER the command stream has completed to get
    RTT and success rate metrics.

    Args:
        request: HTTP request (for rate limiting)
        responder_id: Responder session ID
        commands_sent: Number of commands the sender reports sending (query param)

    Returns:
        dict: RS485 validation metrics including RTT stats, success rate
    """
    responder = get_rs485_responder()

    try:
        results = responder.get_results(responder_id, commands_sent)
        return results

    except RS485ResponderError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/rs485/{responder_id}/status")
@limiter.limit("100/minute")
async def get_rs485_responder_status(request: Request, responder_id: str):
    """Get current status of an RS485 responder.

    Args:
        request: HTTP request (for rate limiting)
        responder_id: Responder session ID

    Returns:
        dict: Status information
    """
    responder = get_rs485_responder()

    status = responder.get_responder_status(responder_id)
    if status is None:
        raise HTTPException(status_code=404, detail=f"Responder {responder_id} not found")

    return status


@router.post("/rs485/{responder_id}/stop")
@limiter.limit("60/minute")
async def stop_rs485_responder(request: Request, responder_id: str):
    """Stop an RS485 responder.

    Args:
        request: HTTP request (for rate limiting)
        responder_id: Responder session ID

    Returns:
        dict: Stop confirmation
    """
    responder = get_rs485_responder()

    if responder.stop_responder(responder_id):
        return {
            "responder_id": responder_id,
            "status": "stopped",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Responder {responder_id} not found")


@router.post("/rs485/stop-all")
@limiter.limit("60/minute")
async def stop_all_rs485_responders(request: Request):
    """Stop all running RS485 responders.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Number of responders stopped
    """
    responder = get_rs485_responder()
    stopped = responder.stop_all_responders()

    return {
        "status": "stopped",
        "stopped_count": stopped,
    }


@router.post("/rs485/stop-by-port/{port}")
@limiter.limit("30/minute")
async def stop_rs485_responder_by_port(request: Request, port: int):
    """Stop RS485 responder by port number (SOW-046: Pre-cleanup support).

    Args:
        request: HTTP request (for rate limiting)
        port: Port number to stop responder on

    Returns:
        dict: Stop result
    """
    responder = get_rs485_responder()
    found = responder.stop_responder_by_port(port)

    return {
        "status": "stopped" if found else "not_found",
        "port": port,
    }


@router.get("/rs485/status")
@limiter.limit("100/minute")
async def get_all_rs485_status(request: Request):
    """Get status of all RS485 responders.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: All responder status and available ports
    """
    responder = get_rs485_responder()
    return responder.get_all_responders()


@router.delete("/rs485/{responder_id}")
@limiter.limit("60/minute")
async def cleanup_rs485_responder(request: Request, responder_id: str):
    """Clean up an RS485 responder session.

    Args:
        request: HTTP request (for rate limiting)
        responder_id: Responder session ID

    Returns:
        dict: Cleanup confirmation
    """
    responder = get_rs485_responder()

    if responder.cleanup_session(responder_id):
        return {
            "responder_id": responder_id,
            "status": "cleaned_up",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Responder {responder_id} not found")
