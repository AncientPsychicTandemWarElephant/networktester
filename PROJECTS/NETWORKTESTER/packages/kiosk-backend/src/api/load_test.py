"""Load test endpoints."""

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from ..models.schemas import LoadTestStartRequest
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
)
from ..services.session_manager import SessionExistsError
from ..services.agent_client import AgentClientError
from ..services.iperf3_runner import Iperf3RunnerError
from ..middleware import limiter

logger = logging.getLogger(__name__)
router = APIRouter()


async def run_load_test(session_id: str) -> None:
    """Background task for running load test.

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

    config = session.config
    ports = config.get("ports", [])
    duration = config.get("duration_seconds", 120)
    traffic_type = config.get("traffic_type", "udp")
    parallel_streams = config.get("parallel_streams", 4)

    port_tasks = []
    port_metrics = {port: {"throughput_mbps": 0, "status": "pending"} for port in ports}

    try:
        # Start iperf3 servers on Agent for each port
        for i, port in enumerate(ports):
            iperf3_port = 5201 + i
            try:
                await agent_client.start_iperf3_server(iperf3_port)
            except AgentClientError as e:
                logger.error(f"Failed to start server for {port}: {e}")
                port_metrics[port]["status"] = "failed"

        # Small delay for servers to start
        await asyncio.sleep(0.5)

        # Start concurrent iperf3 clients
        async def run_port_test(port: str, port_index: int) -> dict[str, Any]:
            port_config = interface_manager.get_port_config(port)
            if not port_config:
                return {"port": port, "throughput_mbps": 0, "status": "failed"}

            iperf3_port = 5201 + port_index

            try:
                if traffic_type == "udp":
                    result = await iperf3_runner.run_udp_test(
                        server_ip="10.42.0.51",
                        port=iperf3_port,
                        duration=duration,
                        bandwidth="1G",
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                    )
                else:
                    result = await iperf3_runner.run_tcp_test(
                        server_ip="10.42.0.51",
                        port=iperf3_port,
                        duration=duration,
                        parallel=parallel_streams,
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                    )

                throughput = result.get("throughput_mbps", 0)
                status = "healthy" if throughput > 800 else "degraded" if throughput > 400 else "failed"

                return {
                    "port": port,
                    "throughput_mbps": round(throughput, 2),
                    "status": status,
                }

            except Iperf3RunnerError as e:
                logger.error(f"Test failed for port {port}: {e}")
                return {"port": port, "throughput_mbps": 0, "status": "failed"}

        # Run all port tests concurrently
        tasks = [
            run_port_test(port, i)
            for i, port in enumerate(ports)
            if port_metrics[port]["status"] != "failed"
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        final_port_metrics = []
        total_throughput = 0

        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Port test exception: {result}")
                continue

            final_port_metrics.append(result)
            total_throughput += result.get("throughput_mbps", 0)

        # Stop all servers
        await agent_client.stop_all_iperf3_servers()

        # Calculate aggregate metrics
        theoretical_max = len(ports) * 1000  # 1Gbps per port
        efficiency = (total_throughput / theoretical_max * 100) if theoretical_max > 0 else 0

        session_manager.complete_session({
            "aggregate": {
                "throughput_mbps": round(total_throughput, 2),
                "theoretical_max_mbps": theoretical_max,
                "efficiency_percent": round(efficiency, 2),
            },
            "ports": final_port_metrics,
            "metrics": {
                "avg_latency_ms": 0,  # Would need to aggregate from results
                "packet_loss_percent": 0,
                "retransmits": 0,
                "jitter_ms": 0,
            },
        })

    except Exception as e:
        logger.exception(f"Load test failed: {e}")
        session_manager.fail_session(str(e))


@router.post("/load-test/start", status_code=201)
@limiter.limit("5/minute")
async def start_load_test(
    request: Request,
    body: LoadTestStartRequest,
):
    """Start a load test (all ports simultaneously).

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
    try:
        session = session_manager.create_session(
            session_type="load",
            config={
                "traffic_type": body.traffic_type,
                "duration_seconds": body.duration_seconds,
                "bandwidth_target": body.bandwidth_target.model_dump(),
                "parallel_streams": body.parallel_streams,
                "ports": body.ports,
                "traffic_pattern": body.traffic_pattern,
            },
            prefix="load",
        )
    except SessionExistsError as e:
        error = create_error_response(
            TEST_ALREADY_RUNNING,
            str(e),
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    # Start the test in background
    async def run_test():
        await run_load_test(session.session_id)

    session_manager.start_session(run_test)

    return {
        "session_id": session.session_id,
        "status": "started",
        "config": session.config,
    }


@router.get("/load-test/{session_id}/metrics")
@limiter.limit("100/minute")
async def get_load_test_metrics(
    request: Request,
    session_id: str,
):
    """Get live load test metrics.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Current metrics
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

    results = session.results

    return {
        "session_id": session.session_id,
        "status": session.status,
        "elapsed_seconds": round(session.elapsed_seconds, 2),
        "total_seconds": session.config.get("duration_seconds", 120),
        "aggregate": results.get("aggregate", {
            "throughput_mbps": 0,
            "theoretical_max_mbps": 0,
            "efficiency_percent": 0,
        }),
        "ports": results.get("ports", []),
        "metrics": results.get("metrics", {}),
    }


@router.post("/load-test/{session_id}/stop")
@limiter.limit("10/minute")
async def stop_load_test(
    request: Request,
    session_id: str,
):
    """Stop load test.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Final results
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

    # Stop all iperf3 processes
    iperf3_runner.stop_all()

    try:
        await agent_client.stop_all_iperf3_servers()
    except AgentClientError:
        pass

    results = session_manager.stop_session()

    return {
        "session_id": session_id,
        "status": "stopped",
        "results": results.get("results", {}),
    }
