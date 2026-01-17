"""SOW-045: Lidar traffic validation API endpoints."""

import asyncio
from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional

from ..services.lidar_validator import (
    get_lidar_validator,
    LidarValidatorError,
    LIDAR_PORT_RANGE_START,
    LIDAR_PORT_RANGE_END,
)
from ..middleware import limiter

router = APIRouter()


class LidarStartValidatorRequest(BaseModel):
    """Request to start Lidar validator."""
    port: int = Field(
        LIDAR_PORT_RANGE_START,
        ge=LIDAR_PORT_RANGE_START,
        le=LIDAR_PORT_RANGE_END,
        description="UDP port to listen on (5230-5239)"
    )
    duration: int = Field(
        10,
        ge=1,
        le=7200,
        description="Expected duration in seconds (1s - 2hr)"
    )
    profile: str = Field(
        "lidar-vlp16",
        description="Lidar profile: lidar-vlp16, lidar-vlp32, lidar-os1-64"
    )


class LidarResultsRequest(BaseModel):
    """Request to get Lidar results."""
    packets_sent: int = Field(
        ...,
        ge=0,
        description="Number of packets the sender reports sending"
    )


@router.post("/lidar/start-validator", status_code=201)
@limiter.limit("60/minute")
async def start_lidar_validator(
    request: Request,
    body: LidarStartValidatorRequest,
    background_tasks: BackgroundTasks,
):
    """Start Lidar validator on specified port.

    The validator listens for UDP packets and validates Lidar
    burst-rotation patterns. Call this BEFORE starting the simulator.

    SOW-059: Uses FastAPI BackgroundTasks to ensure HTTP response
    is sent immediately before the packet receiving task runs.

    Args:
        request: HTTP request (for rate limiting)
        body: Validator configuration
        background_tasks: FastAPI background tasks handler

    Returns:
        dict: {validator_id, status, port}
    """
    validator = get_lidar_validator()

    try:
        # SOW-059: Use prepare_validator to set up socket without starting task
        validator_id = await validator.prepare_validator(
            port=body.port,
            duration=body.duration,
            profile=body.profile,
        )

        # SOW-059: Schedule packet receiving as FastAPI background task
        # This ensures HTTP response is sent BEFORE the task runs
        background_tasks.add_task(
            validator.run_receive_packets,
            validator_id,
            body.duration + 10,
        )

        return {
            "validator_id": validator_id,
            "status": "listening",
            "port": body.port,
            "profile": body.profile,
            "message": f"Lidar validator ready on UDP port {body.port}",
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LidarValidatorError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lidar/{validator_id}/results")
@limiter.limit("60/minute")
async def get_lidar_results(
    request: Request,
    validator_id: str,
    body: LidarResultsRequest,
):
    """Get validation results for a Lidar validator.

    Call this AFTER the packet stream has completed to get
    packet loss and rotation integrity metrics.

    Args:
        request: HTTP request (for rate limiting)
        validator_id: Validator session ID
        body: Contains packets_sent from sender

    Returns:
        dict: Lidar validation metrics including loss, OoO, rotation stats
    """
    validator = get_lidar_validator()

    try:
        results = validator.get_results(validator_id, body.packets_sent)
        return results

    except LidarValidatorError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/lidar/{validator_id}/status")
@limiter.limit("100/minute")
async def get_lidar_validator_status(request: Request, validator_id: str):
    """Get current status of a Lidar validator.

    Args:
        request: HTTP request (for rate limiting)
        validator_id: Validator session ID

    Returns:
        dict: Status information
    """
    validator = get_lidar_validator()

    status = validator.get_validator_status(validator_id)
    if status is None:
        raise HTTPException(status_code=404, detail=f"Validator {validator_id} not found")

    return status


@router.post("/lidar/{validator_id}/stop")
@limiter.limit("60/minute")
async def stop_lidar_validator(request: Request, validator_id: str):
    """Stop a Lidar validator.

    Args:
        request: HTTP request (for rate limiting)
        validator_id: Validator session ID

    Returns:
        dict: Stop confirmation
    """
    validator = get_lidar_validator()

    if validator.stop_validator(validator_id):
        return {
            "validator_id": validator_id,
            "status": "stopped",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Validator {validator_id} not found")


@router.post("/lidar/stop-all")
@limiter.limit("60/minute")
async def stop_all_lidar_validators(request: Request):
    """Stop all running Lidar validators.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Number of validators stopped
    """
    validator = get_lidar_validator()
    stopped = validator.stop_all_validators()

    return {
        "status": "stopped",
        "stopped_count": stopped,
    }


@router.post("/lidar/stop-by-port/{port}")
@limiter.limit("30/minute")
async def stop_lidar_validator_by_port(request: Request, port: int):
    """Stop Lidar validator by port number (SOW-046: Pre-cleanup support).

    Args:
        request: HTTP request (for rate limiting)
        port: Port number to stop validator on

    Returns:
        dict: Stop result
    """
    validator = get_lidar_validator()
    found = validator.stop_validator_by_port(port)

    return {
        "status": "stopped" if found else "not_found",
        "port": port,
    }


@router.get("/lidar/status")
@limiter.limit("100/minute")
async def get_all_lidar_status(request: Request):
    """Get status of all Lidar validators.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: All validator status and available ports
    """
    validator = get_lidar_validator()
    return validator.get_all_validators()


@router.delete("/lidar/{validator_id}")
@limiter.limit("60/minute")
async def cleanup_lidar_validator(request: Request, validator_id: str):
    """Clean up a Lidar validator session.

    Args:
        request: HTTP request (for rate limiting)
        validator_id: Validator session ID

    Returns:
        dict: Cleanup confirmation
    """
    validator = get_lidar_validator()

    if validator.cleanup_session(validator_id):
        return {
            "validator_id": validator_id,
            "status": "cleaned_up",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Validator {validator_id} not found")
