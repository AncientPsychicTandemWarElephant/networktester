"""Emergency stop API routes."""

import asyncio
import logging
import sqlite3
from typing import Optional

from fastapi import APIRouter, Request
import aiohttp

from ..services.config_service import get_config_service
from ..middleware import limiter

router = APIRouter()
logger = logging.getLogger(__name__)

# Database path
DB_PATH = "/var/lib/networktester/results.db"


@router.post("/emergency-stop")
async def emergency_stop(request: Request):
    """Immediately halt all test activity.

    This endpoint:
    1. Kills all local iperf3 processes immediately
    2. Sends stop signal to Agent
    3. Updates database with cancelled status

    No rate limiting - must always be available.

    Returns:
        dict: Stop execution results
    """
    results = {
        "local_killed": False,
        "agent_stopped": False,
        "database_updated": False,
        "errors": [],
    }

    # 1. Kill local iperf3 processes immediately (SIGKILL for speed)
    try:
        proc = await asyncio.create_subprocess_exec(
            "pkill", "-9", "iperf3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.wait(), timeout=1.0)
        results["local_killed"] = True
        logger.info("Emergency stop: Killed local iperf3 processes")
    except asyncio.TimeoutError:
        results["errors"].append("Timeout killing local iperf3")
    except Exception as e:
        results["errors"].append(f"Local kill failed: {e}")
        logger.error(f"Emergency stop local kill error: {e}")

    # 2. Send stop to Agent (with very short timeout - don't wait)
    try:
        config = get_config_service()
        agent_url = f"http://{config.get_agent_ip()}:8080"

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{agent_url}/api/v1/iperf3/stop-all",
                timeout=aiohttp.ClientTimeout(total=1),
            ) as resp:
                results["agent_stopped"] = resp.status == 200
                logger.info(f"Emergency stop: Agent response {resp.status}")
    except asyncio.TimeoutError:
        # Agent might be busy or unreachable - that's OK
        results["errors"].append("Agent stop timed out")
        logger.warning("Emergency stop: Agent stop timed out")
    except Exception as e:
        results["errors"].append(f"Agent stop failed: {e}")
        logger.warning(f"Emergency stop agent error: {e}")

    # 3. Update any running tests in database
    try:
        with sqlite3.connect(DB_PATH) as conn:
            # Mark running tests as cancelled with fail result
            cursor = conn.execute("""
                UPDATE test_runs
                SET status = 'cancelled',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE status IN ('running', 'starting', 'pending')
            """)
            tests_cancelled = cursor.rowcount

            # Mark pending port results as skipped with reason
            cursor = conn.execute("""
                UPDATE port_results
                SET result = 'skipped',
                    failure_reason = 'Emergency stop'
                WHERE result = 'pending'
            """)
            ports_skipped = cursor.rowcount

            results["database_updated"] = True
            results["tests_cancelled"] = tests_cancelled
            results["ports_skipped"] = ports_skipped

            logger.info(
                f"Emergency stop: Updated {tests_cancelled} tests, "
                f"{ports_skipped} port results"
            )
    except Exception as e:
        results["errors"].append(f"Database update failed: {e}")
        logger.error(f"Emergency stop database error: {e}")

    # Always return success for emergency stop - best effort
    return {
        "success": True,
        "message": "Emergency stop executed",
        "details": results,
    }


@router.get("/emergency-stop/status")
@limiter.limit("60/minute")
async def get_estop_status(request: Request):
    """Check if any tests are currently running.

    Returns:
        dict: Current test activity status
    """
    is_active = False
    running_tests = []

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT id, test_type, started_at
                FROM test_runs
                WHERE status IN ('running', 'starting')
                ORDER BY started_at DESC
            """).fetchall()

            for row in rows:
                running_tests.append({
                    "id": row["id"],
                    "test_type": row["test_type"],
                    "started_at": row["started_at"],
                })

            is_active = len(running_tests) > 0

    except Exception as e:
        logger.error(f"Error checking test status: {e}")

    # Also check for running iperf3 processes
    iperf3_running = False
    try:
        proc = await asyncio.create_subprocess_exec(
            "pgrep", "iperf3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=2.0)
        iperf3_running = proc.returncode == 0
    except Exception:
        pass

    return {
        "is_active": is_active or iperf3_running,
        "running_tests": running_tests,
        "iperf3_processes_running": iperf3_running,
    }
