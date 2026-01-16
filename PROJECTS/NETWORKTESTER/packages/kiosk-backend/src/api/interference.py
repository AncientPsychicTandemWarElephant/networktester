"""Interference test endpoints."""

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request

from ..models.schemas import (
    InterferenceStartRequest,
    InterferenceLevelRequest,
    InterferenceFeedbackRequest,
)
from ..models.errors import (
    create_error_response,
    TEST_ALREADY_RUNNING,
    TEST_NOT_FOUND,
    AGENT_UNREACHABLE,
)
from ..services import (
    get_session_manager,
    get_agent_client,
    get_iperf3_runner,
    get_config_service,
)
from ..services.results_storage import get_results_storage
from ..services.session_manager import SessionExistsError
from ..services.agent_client import AgentClientError
from ..services.iperf3_runner import Iperf3RunnerError
from ..middleware import limiter

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/interference/start", status_code=201)
@limiter.limit("5/minute")
async def start_interference(
    request: Request,
    body: InterferenceStartRequest,
):
    """Start interference injection.

    Args:
        request: HTTP request (for rate limiting)
        body: Interference configuration

    Returns:
        dict: Session information
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()

    # Verify Agent is reachable
    try:
        await agent_client.health_check()
    except AgentClientError as e:
        error = create_error_response(
            AGENT_UNREACHABLE,
            f"Cannot connect to Agent: {e}",
        )
        raise HTTPException(status_code=502, detail=error.model_dump())

    # Create session
    # SOW-093: Await async session method
    try:
        session = await session_manager.create_session(
            session_type="interference",
            config={
                "level_percent": body.level_percent,
                "traffic_type": body.traffic_type,
                "link_speed_mbps": body.link_speed_mbps,
            },
            prefix="int",
        )
    except SessionExistsError as e:
        error = create_error_response(
            TEST_ALREADY_RUNNING,
            str(e),
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    # Calculate initial bandwidth
    bandwidth_mbps = int(body.link_speed_mbps * body.level_percent / 100)

    # Start iperf3 server on Agent
    try:
        await agent_client.start_iperf3_server(5201)
    except AgentClientError as e:
        # SOW-093: Await async session method
        await session_manager.fail_session(str(e))
        raise HTTPException(status_code=502, detail=str(e))

    # Start continuous iperf3 stream if level > 0
    if bandwidth_mbps > 0:
        try:
            iperf3_runner.start_continuous_udp(
                server_ip=get_config_service().get_agent_ip(),
                port=5201,
                bandwidth=f"{bandwidth_mbps}M",
                test_id=session.session_id,
            )
        except Iperf3RunnerError as e:
            # SOW-093: Await async session method
            await session_manager.fail_session(str(e))
            raise HTTPException(status_code=500, detail=str(e))

    session.update_progress({
        "level_percent": body.level_percent,
        "bandwidth_mbps": bandwidth_mbps,
        "max_level_reached": body.level_percent,
    })

    session_manager.start_session()

    return {
        "session_id": session.session_id,
        "status": "started",
        "level_percent": body.level_percent,
        "bandwidth_mbps": bandwidth_mbps,
    }


@router.put("/interference/{session_id}/level")
@limiter.limit("100/minute")
async def adjust_interference_level(
    request: Request,
    session_id: str,
    body: InterferenceLevelRequest,
):
    """Adjust interference level.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID
        body: New level configuration

    Returns:
        dict: Updated level
    """
    session_manager = get_session_manager()
    iperf3_runner = get_iperf3_runner()

    session = session_manager.get_session(session_id)

    if not session:
        error = create_error_response(
            TEST_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    if session.status != "running":
        raise HTTPException(status_code=400, detail="Session is not running")

    link_speed = session.config.get("link_speed_mbps", 1000)
    bandwidth_mbps = int(link_speed * body.level_percent / 100)

    # Stop current stream
    iperf3_runner.stop_continuous(session_id)

    # Start new stream at updated bandwidth if > 0
    if bandwidth_mbps > 0:
        try:
            iperf3_runner.start_continuous_udp(
                server_ip=get_config_service().get_agent_ip(),
                port=5201,
                bandwidth=f"{bandwidth_mbps}M",
                test_id=session_id,
            )
        except Iperf3RunnerError as e:
            logger.error(f"Failed to adjust interference: {e}")

    # Update progress
    max_level = max(
        session.progress.get("max_level_reached", 0),
        body.level_percent,
    )
    session.update_progress({
        "level_percent": body.level_percent,
        "bandwidth_mbps": bandwidth_mbps,
        "max_level_reached": max_level,
    })

    # Log level change event
    session.add_event("level_change", {
        "level_percent": body.level_percent,
        "bandwidth_mbps": bandwidth_mbps,
    })

    return {
        "session_id": session_id,
        "level_percent": body.level_percent,
        "bandwidth_mbps": bandwidth_mbps,
    }


@router.post("/interference/{session_id}/feedback")
@limiter.limit("100/minute")
async def log_interference_feedback(
    request: Request,
    session_id: str,
    body: InterferenceFeedbackRequest,
):
    """Log operator feedback.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID
        body: Feedback data

    Returns:
        dict: Confirmation
    """
    session_manager = get_session_manager()
    session = session_manager.get_session(session_id)

    if not session:
        error = create_error_response(
            TEST_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    current_level = session.progress.get("level_percent", 0)
    timestamp = datetime.utcnow().isoformat() + "Z"

    # Log feedback event
    session.add_event("feedback", {
        "feedback_type": body.type,
        "custom_text": body.custom_text,
        "level_at_time": current_level,
    })

    # SOW-049: Updated feedback categorization to match frontend types
    # Warning-level feedback (degraded but usable)
    WARNING_FEEDBACK = {"video_choppy", "ctrl_lag", "audio_issues", "audio_dropout", "latency_spike"}
    # Critical-level feedback (unusable)
    CRITICAL_FEEDBACK = {"video_frozen", "ctrl_lost", "lost_conn", "complete_loss"}
    # Positive feedback
    POSITIVE_FEEDBACK = {"all_good"}

    # Track first warning/critical levels
    if body.type in WARNING_FEEDBACK:
        if session.progress.get("first_warning_level") is None:
            session.update_progress({"first_warning_level": current_level})

    if body.type in CRITICAL_FEEDBACK:
        if session.progress.get("first_critical_level") is None:
            session.update_progress({"first_critical_level": current_level})

    # Track positive feedback (useful for analysis)
    if body.type in POSITIVE_FEEDBACK:
        session.update_progress({"last_all_good_level": current_level})

    return {
        "logged": True,
        "timestamp": timestamp,
        "level_at_time": current_level,
    }


@router.post("/interference/{session_id}/stop")
@limiter.limit("10/minute")
async def stop_interference(
    request: Request,
    session_id: str,
):
    """Stop interference test.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Test summary
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()

    session = session_manager.get_session(session_id)

    if not session:
        error = create_error_response(
            TEST_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    # Stop iperf3 stream
    iperf3_runner.stop_continuous(session_id)

    # Stop server on Agent
    try:
        await agent_client.stop_iperf3_server(5201)
    except AgentClientError:
        pass

    # Calculate headroom
    max_level = session.progress.get("max_level_reached", 0)
    first_warning = session.progress.get("first_warning_level")

    headroom = None
    if first_warning is not None:
        headroom = max(0, first_warning - 10)  # 10% safety margin

    # Build summary
    summary = {
        "max_level_reached": max_level,
        "first_warning_level": first_warning,
        "first_critical_level": session.progress.get("first_critical_level"),
        "headroom_percent": headroom,
    }

    # SOW-093: Await async session method
    await session_manager.complete_session({"summary": summary})

    # Persist results to storage
    try:
        storage = get_results_storage()
        storage.save_test_result(
            test_type="interference",
            started_at=session.started_at or datetime.utcnow(),
            completed_at=datetime.utcnow(),
            status="completed",
            overall_result="pass" if headroom is not None and headroom >= 20 else "fail",
            config=session.config,
            port_results=[{
                "summary": summary,
                "events": session.events,
            }],
        )
        logger.info(f"Saved interference test results for session {session_id}")
    except Exception as e:
        logger.error(f"Failed to save test results: {e}")

    return {
        "session_id": session_id,
        "status": "completed",
        "summary": summary,
        "events": session.events,
    }
