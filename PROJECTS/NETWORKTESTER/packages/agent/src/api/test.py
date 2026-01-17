"""Test session endpoints."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Optional, Literal

from ..services import get_session_service, get_iperf3_service
from ..models.errors import create_error_response, SESSION_NOT_FOUND, PORT_IN_USE
from ..middleware import limiter

router = APIRouter()


class TestStartRequest(BaseModel):
    """Request body for starting a test session."""

    test_type: Literal["throughput", "latency", "bidirectional"]
    duration_seconds: int = Field(..., ge=1, le=7200)
    direction: Literal["download", "upload"] = "download"
    parallel_streams: int = Field(1, ge=1, le=10)
    target_bandwidth: Optional[str] = None
    port: int = Field(5201, ge=5201, le=5210)


@router.post("/test/start", status_code=201)
@limiter.limit("120/minute")
async def start_test(request: Request, body: TestStartRequest):
    """Start a new test session.

    Creates a test session and starts an iperf3 server on the specified port.
    The client should then run iperf3 client to begin the actual test.

    Args:
        request: HTTP request (for rate limiting)
        body: Test configuration

    Returns:
        TestStartResponse: Session information
    """
    session_service = get_session_service()
    iperf3_service = get_iperf3_service()

    # Check if port is available
    if iperf3_service.get_running_pid(body.port):
        error = create_error_response(
            PORT_IN_USE,
            f"iperf3 server already running on port {body.port}",
            {"port": body.port, "pid": iperf3_service.get_running_pid(body.port)},
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    # Create and start session
    session = session_service.create_session(
        test_type=body.test_type,
        duration_seconds=body.duration_seconds,
        direction=body.direction,
        parallel_streams=body.parallel_streams,
        target_bandwidth=body.target_bandwidth,
        port=body.port,
    )

    if session_service.start_session(session.session_id):
        return {
            "session_id": session.session_id,
            "status": "started",
            "iperf3_server_port": session.port,
            "message": "Test session started. Run iperf3 client to begin.",
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to start test session")


@router.get("/test/{session_id}/status")
@limiter.limit("100/minute")
async def get_test_status(request: Request, session_id: str):
    """Get status of a running test.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session identifier

    Returns:
        TestStatusResponse: Current test status and metrics
    """
    session_service = get_session_service()
    status = session_service.get_status(session_id)

    if not status:
        error = create_error_response(
            SESSION_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    return status


@router.post("/test/{session_id}/stop")
@limiter.limit("120/minute")
async def stop_test(request: Request, session_id: str):
    """Stop a running test and get results.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session identifier

    Returns:
        TestStopResponse: Final test results
    """
    session_service = get_session_service()
    session = session_service.get_session(session_id)

    if not session:
        error = create_error_response(
            SESSION_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    results = session_service.stop_session(session_id)

    return {
        "session_id": session_id,
        "status": session.status,
        "results": results,
    }


@router.get("/test/results")
@limiter.limit("100/minute")
async def get_last_results(request: Request):
    """Get results from last completed test.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        TestStopResponse: Last test results
    """
    session_service = get_session_service()
    results = session_service.get_last_results()

    if not results:
        raise HTTPException(status_code=404, detail="No completed tests found")

    return {
        "session_id": "last",
        "status": "completed",
        "results": results,
    }
