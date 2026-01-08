"""Test lifecycle manager with graceful interruption."""

import asyncio
import logging
import sqlite3
import subprocess
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Any

import aiohttp

from .config_service import get_config_service

logger = logging.getLogger(__name__)

# Database path
DB_PATH = "/var/lib/networktester/results.db"


class TestState(str, Enum):
    """Test execution states."""

    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# Valid state transitions
VALID_TRANSITIONS: dict[TestState, list[TestState]] = {
    TestState.IDLE: [TestState.STARTING],
    TestState.STARTING: [TestState.RUNNING, TestState.FAILED],
    TestState.RUNNING: [TestState.STOPPING, TestState.COMPLETED, TestState.FAILED],
    TestState.STOPPING: [TestState.CANCELLED, TestState.FAILED],
    TestState.COMPLETED: [TestState.IDLE],
    TestState.FAILED: [TestState.IDLE],
    TestState.CANCELLED: [TestState.IDLE],
}


def can_transition(from_state: TestState, to_state: TestState) -> bool:
    """Check if a state transition is valid.

    Args:
        from_state: Current state
        to_state: Target state

    Returns:
        bool: True if transition is valid
    """
    valid = VALID_TRANSITIONS.get(from_state, [])
    return to_state in valid


@dataclass
class PartialResults:
    """Partial test results collected on interruption."""

    test_id: int
    ports_completed: int
    ports_pending: int
    elapsed_seconds: float
    last_throughput_mbps: Optional[float] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "test_id": self.test_id,
            "ports_completed": self.ports_completed,
            "ports_pending": self.ports_pending,
            "elapsed_seconds": round(self.elapsed_seconds, 2),
            "last_throughput_mbps": self.last_throughput_mbps,
        }


class TestManager:
    """Manages test lifecycle with graceful interruption.

    Handles:
    - State machine for test execution
    - Graceful stop with partial result collection
    - Emergency stop with process termination
    - Database updates for test status
    """

    def __init__(self):
        """Initialize test manager."""
        self._active_test_id: Optional[int] = None
        self._current_state = TestState.IDLE

    @property
    def is_active(self) -> bool:
        """Check if a test is currently active."""
        return self._current_state in (TestState.STARTING, TestState.RUNNING, TestState.STOPPING)

    @property
    def current_state(self) -> TestState:
        """Get current test state."""
        return self._current_state

    def transition_to(self, new_state: TestState) -> bool:
        """Attempt to transition to a new state.

        Args:
            new_state: Target state

        Returns:
            bool: True if transition succeeded
        """
        if can_transition(self._current_state, new_state):
            logger.info(f"Test state: {self._current_state.value} -> {new_state.value}")
            self._current_state = new_state
            return True
        else:
            logger.warning(
                f"Invalid state transition: {self._current_state.value} -> {new_state.value}"
            )
            return False

    async def start_test(self, test_id: int) -> bool:
        """Start a test session.

        Args:
            test_id: Test run ID

        Returns:
            bool: True if started successfully
        """
        if not self.transition_to(TestState.STARTING):
            return False

        self._active_test_id = test_id

        # Update database
        try:
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "UPDATE test_runs SET status = 'starting' WHERE id = ?",
                    (test_id,),
                )
        except Exception as e:
            logger.error(f"Failed to update test status: {e}")
            self.transition_to(TestState.FAILED)
            return False

        # Transition to running
        self.transition_to(TestState.RUNNING)

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE test_runs SET status = 'running' WHERE id = ?",
                (test_id,),
            )

        return True

    async def stop_test(
        self,
        test_id: Optional[int] = None,
        reason: str = "User requested",
    ) -> dict[str, Any]:
        """Gracefully stop a running test.

        Args:
            test_id: Test run ID (uses active test if not provided)
            reason: Reason for stopping

        Returns:
            dict: Stop result with partial results
        """
        test_id = test_id or self._active_test_id

        if not test_id:
            return {"success": False, "error": "No active test"}

        if not self.transition_to(TestState.STOPPING):
            return {"success": False, "error": "Cannot stop from current state"}

        # 1. Update state to 'stopping'
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE test_runs SET status = 'stopping' WHERE id = ?",
                (test_id,),
            )

        # 2. Stop iperf3 processes gracefully (SIGTERM first)
        try:
            subprocess.run(["pkill", "-15", "iperf3"], timeout=2)
            await asyncio.sleep(1)  # Give processes time to clean up
        except subprocess.TimeoutExpired:
            pass
        except Exception as e:
            logger.warning(f"Graceful iperf3 stop failed: {e}")

        # 3. Force kill if still running
        try:
            subprocess.run(["pkill", "-9", "iperf3"], timeout=1)
        except Exception:
            pass

        # 4. Collect partial results
        partial_results = await self._collect_partial_results(test_id)

        # 5. Update database
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                UPDATE test_runs
                SET status = 'cancelled',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
                """,
                (test_id,),
            )

            # Update pending ports with failure reason
            conn.execute(
                """
                UPDATE port_results
                SET result = 'skipped',
                    failure_reason = ?
                WHERE test_run_id = ? AND result = 'pending'
                """,
                (reason, test_id),
            )

        # 6. Notify Agent to stop
        await self._notify_agent_stop()

        # 7. Transition to cancelled
        self.transition_to(TestState.CANCELLED)
        self._active_test_id = None

        return {
            "success": True,
            "test_id": test_id,
            "status": "cancelled",
            "partial_results": partial_results.to_dict() if partial_results else None,
            "reason": reason,
        }

    async def complete_test(self, test_id: Optional[int] = None) -> bool:
        """Mark a test as completed.

        Args:
            test_id: Test run ID

        Returns:
            bool: True if completed successfully
        """
        test_id = test_id or self._active_test_id

        if not test_id:
            return False

        if not self.transition_to(TestState.COMPLETED):
            return False

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                UPDATE test_runs
                SET status = 'completed',
                    completed_at = datetime('now')
                WHERE id = ?
                """,
                (test_id,),
            )

        self._active_test_id = None
        return True

    async def fail_test(self, test_id: Optional[int] = None, error: str = "") -> bool:
        """Mark a test as failed.

        Args:
            test_id: Test run ID
            error: Error message

        Returns:
            bool: True if updated successfully
        """
        test_id = test_id or self._active_test_id

        if not test_id:
            return False

        self.transition_to(TestState.FAILED)

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                UPDATE test_runs
                SET status = 'failed',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
                """,
                (test_id,),
            )

        self._active_test_id = None
        return True

    def reset(self) -> None:
        """Reset to idle state."""
        self._current_state = TestState.IDLE
        self._active_test_id = None

    async def _collect_partial_results(self, test_id: int) -> Optional[PartialResults]:
        """Collect partial results from interrupted test.

        Args:
            test_id: Test run ID

        Returns:
            PartialResults or None
        """
        try:
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row

                # Get test info
                test = conn.execute(
                    "SELECT started_at FROM test_runs WHERE id = ?",
                    (test_id,),
                ).fetchone()

                if not test:
                    return None

                # Calculate elapsed time
                started = datetime.fromisoformat(test["started_at"])
                elapsed = (datetime.utcnow() - started).total_seconds()

                # Count port results
                stats = conn.execute(
                    """
                    SELECT
                        COUNT(CASE WHEN result IN ('pass', 'fail') THEN 1 END) as completed,
                        COUNT(CASE WHEN result = 'pending' THEN 1 END) as pending,
                        MAX(throughput_mbps) as last_throughput
                    FROM port_results
                    WHERE test_run_id = ?
                    """,
                    (test_id,),
                ).fetchone()

                return PartialResults(
                    test_id=test_id,
                    ports_completed=stats["completed"] or 0,
                    ports_pending=stats["pending"] or 0,
                    elapsed_seconds=elapsed,
                    last_throughput_mbps=stats["last_throughput"],
                )

        except Exception as e:
            logger.error(f"Error collecting partial results: {e}")
            return None

    async def _notify_agent_stop(self) -> bool:
        """Notify Agent to stop all iperf3 processes.

        Returns:
            bool: True if Agent acknowledged
        """
        try:
            config = get_config_service()
            agent_url = f"http://{config.get_agent_ip()}:8080"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{agent_url}/api/v1/iperf3/stop-all",
                    timeout=aiohttp.ClientTimeout(total=2),
                ) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.warning(f"Failed to notify Agent: {e}")
            return False


# Singleton instance
_test_manager: Optional[TestManager] = None


def get_test_manager() -> TestManager:
    """Get global test manager instance.

    Returns:
        TestManager: Singleton instance
    """
    global _test_manager
    if _test_manager is None:
        _test_manager = TestManager()
    return _test_manager
