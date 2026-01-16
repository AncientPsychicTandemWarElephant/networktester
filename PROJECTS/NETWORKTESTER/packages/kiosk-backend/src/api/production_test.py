"""Production test endpoints."""

import asyncio
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from ..models.schemas import ProductionTestStartRequest, PortResult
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
    get_interface_manager,
    get_config_service,
)
from ..services.results_storage import get_results_storage
from ..services.session_manager import SessionExistsError
from ..services.agent_client import AgentClientError
from ..services.iperf3_runner import Iperf3RunnerError
from ..middleware import limiter

logger = logging.getLogger(__name__)
router = APIRouter()


async def run_production_test(session_id: str) -> None:
    """Background task for running production test.

    Args:
        session_id: Test session ID
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()
    interface_manager = get_interface_manager()

    session = session_manager.get_session(session_id)
    if not session:
        return

    ports = session.config.get("ports", [])
    duration = session.config.get("test_duration_seconds", 10)
    threshold = session.config.get("throughput_threshold_mbps", 900)

    completed_ports = []
    overall_pass = True

    for i, port in enumerate(ports):
        if session.status != "running":
            break

        # Update progress
        session.update_progress({
            "current_port": port,
            "current_port_index": i,
            "total_ports": len(ports),
        })

        # Get port configuration
        port_config = interface_manager.get_port_config(port)
        if not port_config:
            completed_ports.append(PortResult(
                port=port,
                status="fail",
                throughput_mbps=None,
                link="down",
            ))
            overall_pass = False
            continue

        # Check link status
        if not interface_manager.is_port_up(port):
            completed_ports.append(PortResult(
                port=port,
                status="fail",
                throughput_mbps=None,
                link="down",
            ))
            overall_pass = False
            continue

        try:
            # Start iperf3 server on Agent
            iperf3_port = 5201 + i
            await agent_client.start_iperf3_server(iperf3_port)

            # Small delay for server startup
            await asyncio.sleep(0.5)

            # Run iperf3 client test
            config_service = get_config_service()
            result = await iperf3_runner.run_tcp_test(
                server_ip=config_service.get_agent_ip(),
                port=iperf3_port,
                duration=duration,
                namespace=port_config.get("namespace"),
                bind_ip=port_config.get("ip"),
            )

            # Stop iperf3 server
            await agent_client.stop_iperf3_server(iperf3_port)

            throughput = result.get("throughput_mbps", 0)
            port_status = "pass" if throughput >= threshold else "fail"

            if port_status == "fail":
                overall_pass = False

            completed_ports.append(PortResult(
                port=port,
                status=port_status,
                throughput_mbps=round(throughput, 2),
                link="up",
                speed="1Gbps",
            ))

            # Update progress with current metrics
            session.update_progress({
                "currentMetrics": {
                    "throughputMbps": round(throughput, 2),
                    "elapsedSeconds": duration,
                },
            })

        except (AgentClientError, Iperf3RunnerError) as e:
            logger.error(f"Test failed for port {port}: {e}")
            completed_ports.append(PortResult(
                port=port,
                status="fail",
                throughput_mbps=None,
                link="up",
            ))
            overall_pass = False

    # Complete session with results
    # SOW-093: Await async session method
    await session_manager.complete_session({
        "overallPass": overall_pass,
        "ports": [p.model_dump(by_alias=True) for p in completed_ports],
        "durationSeconds": session.elapsed_seconds,
    })

    # Persist results to storage
    try:
        storage = get_results_storage()
        storage.save_test_result(
            test_type="production",
            started_at=session.started_at or datetime.utcnow(),
            completed_at=datetime.utcnow(),
            status="completed",
            overall_result="pass" if overall_pass else "fail",
            config=session.config,
            port_results=[p.model_dump() for p in completed_ports],
        )
        logger.info(f"Saved production test results for session {session_id}")
    except Exception as e:
        logger.error(f"Failed to save test results: {e}")


@router.post("/production-test/start", status_code=201)
@limiter.limit("5/minute")
async def start_production_test(
    request: Request,
    body: ProductionTestStartRequest,
):
    """Start a production test (sequential port testing).

    Args:
        request: HTTP request (for rate limiting)
        body: Test configuration

    Returns:
        dict: Session information
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()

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
            session_type="production",
            config={
                "ports": body.ports,
                "test_duration_seconds": body.test_duration_seconds,
                "throughput_threshold_mbps": body.throughput_threshold_mbps,
            },
            prefix="prod",
        )
    except SessionExistsError as e:
        error = create_error_response(
            TEST_ALREADY_RUNNING,
            str(e),
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    # Estimate duration (duration per port + overhead)
    estimated_duration = len(body.ports) * (body.test_duration_seconds + 2)

    # Start the test in background
    async def run_test():
        await run_production_test(session.session_id)

    session_manager.start_session(run_test)

    return {
        "session_id": session.session_id,
        "status": "started",
        "total_ports": len(body.ports),
        "estimated_duration_seconds": estimated_duration,
    }


@router.get("/production-test/{session_id}/status")
@limiter.limit("100/minute")
async def get_production_test_status(
    request: Request,
    session_id: str,
):
    """Get production test progress.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Test status and progress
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

    progress = session.progress
    completed_ports = session.results.get("ports", [])

    return {
        "session_id": session.session_id,
        "status": session.status,
        "current_port": progress.get("current_port"),
        "current_port_index": progress.get("current_port_index"),
        "total_ports": progress.get("total_ports", len(session.config.get("ports", []))),
        "elapsed_seconds": round(session.elapsed_seconds, 2),
        "ports_completed": completed_ports,
        "current_metrics": progress.get("current_metrics"),
        "overall_pass": session.results.get("overall_pass"),
    }


@router.post("/production-test/{session_id}/stop")
@limiter.limit("10/minute")
async def stop_production_test(
    request: Request,
    session_id: str,
):
    """Stop production test and get results.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Final test results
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

    # Stop the session
    # SOW-093: Await async session method
    results = await session_manager.stop_session()

    return {
        "session_id": session_id,
        "status": "stopped",
        "overall_pass": results.get("results", {}).get("overall_pass"),
        "ports": results.get("results", {}).get("ports", []),
        "duration_seconds": round(results.get("elapsed_seconds", 0), 2),
    }
