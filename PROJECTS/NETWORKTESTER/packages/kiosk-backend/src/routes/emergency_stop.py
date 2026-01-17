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


@router.post("/system/reset")
async def system_reset(request: Request):
    """Reset the testing system to a clean state.

    Use this when tests fail with errors like "iperf3 execution failed".
    This endpoint:
    1. Kills all local iperf3 processes
    2. Sends stop signal to Agent
    3. Clears any stuck sessions
    4. Returns system ready status

    No rate limiting - must always be available for recovery.

    Returns:
        dict: Reset results and system status
    """
    from ..services import get_session_manager, get_iperf3_runner

    results = {
        "local_processes_killed": False,
        "agent_reset": False,
        "sessions_cleared": False,
        "system_ready": False,
        "errors": [],
    }

    # 1. Kill local iperf3 processes
    try:
        proc = await asyncio.create_subprocess_exec(
            "pkill", "-9", "iperf3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.wait(), timeout=2.0)
        results["local_processes_killed"] = True
        logger.info("System reset: Killed local iperf3 processes")
    except asyncio.TimeoutError:
        results["errors"].append("Timeout killing local iperf3")
    except Exception as e:
        # Process might not exist, which is fine
        results["local_processes_killed"] = True
        logger.debug(f"No local iperf3 to kill: {e}")

    # 2. Reset iperf3 runner state
    try:
        runner = get_iperf3_runner()
        runner.stop_all()
        logger.info("System reset: Cleared iperf3 runner state")
    except Exception as e:
        results["errors"].append(f"Runner reset failed: {e}")

    # 3. Send stop-all to Agent
    try:
        config = get_config_service()
        agent_url = f"http://{config.get_agent_ip()}:8080"

        async with aiohttp.ClientSession() as session:
            # Stop all iperf3 servers
            async with session.post(
                f"{agent_url}/api/v1/iperf3/stop-all",
                timeout=aiohttp.ClientTimeout(total=3),
            ) as resp:
                results["agent_reset"] = resp.status == 200
                logger.info(f"System reset: Agent iperf3 stop response {resp.status}")

    except asyncio.TimeoutError:
        results["errors"].append("Agent stop timed out (agent may be unreachable)")
        logger.warning("System reset: Agent stop timed out")
    except Exception as e:
        results["errors"].append(f"Agent stop failed: {e}")
        logger.warning(f"System reset agent error: {e}")

    # 4. Clear any stuck sessions
    try:
        session_manager = get_session_manager()

        # Force clear current session if stuck
        if session_manager._current_session is not None:
            old_session = session_manager._current_session
            logger.info(f"System reset: Clearing stuck session {old_session.session_id}")
            old_session.status = "cancelled"
            session_manager._archive_session()

        results["sessions_cleared"] = True
        logger.info("System reset: Sessions cleared")
    except Exception as e:
        results["errors"].append(f"Session clear failed: {e}")
        logger.error(f"System reset session error: {e}")

    # 5. Short delay for cleanup to complete
    await asyncio.sleep(0.5)

    # 6. Verify system is ready
    try:
        # Check no iperf3 processes running
        proc = await asyncio.create_subprocess_exec(
            "pgrep", "iperf3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.communicate(), timeout=2.0)
        no_local_iperf = proc.returncode != 0

        # Check no active session
        no_active_session = not session_manager.has_active_session

        results["system_ready"] = no_local_iperf and no_active_session
    except Exception as e:
        results["errors"].append(f"Ready check failed: {e}")
        results["system_ready"] = False

    return {
        "success": results["system_ready"] or len(results["errors"]) == 0,
        "message": "System reset complete" if results["system_ready"] else "System reset completed with warnings",
        "ready_to_test": results["system_ready"],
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
