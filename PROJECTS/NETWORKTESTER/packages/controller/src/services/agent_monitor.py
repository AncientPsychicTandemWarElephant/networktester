"""Agent connection monitoring and test recovery.

Monitors connectivity to the Agent Pi and handles recovery from
connection loss during active tests.
"""

import asyncio
import sqlite3
import json
import logging
from datetime import datetime
from typing import Optional, Callable, Awaitable, List, Dict, Any

logger = logging.getLogger(__name__)


class AgentConnectionMonitor:
    """Monitor and recover from Agent connection loss.

    Features:
    - Periodic health check polling
    - Automatic reconnection with exponential backoff
    - Callbacks for connection state changes
    - Maximum reconnection attempt limiting
    """

    def __init__(
        self,
        agent_url: str,
        check_interval: float = 5.0,
        max_reconnect_attempts: int = 10,
        backoff_base: float = 1.0,
        backoff_max: float = 30.0
    ):
        """Initialize connection monitor.

        Args:
            agent_url: Base URL of Agent API (e.g., "http://10.42.0.51:8080")
            check_interval: Seconds between health checks (default: 5.0)
            max_reconnect_attempts: Max reconnection attempts before giving up (default: 10)
            backoff_base: Base delay for exponential backoff in seconds (default: 1.0)
            backoff_max: Maximum backoff delay in seconds (default: 30.0)
        """
        self.agent_url = agent_url.rstrip("/")
        self.check_interval = check_interval
        self.max_reconnect_attempts = max_reconnect_attempts
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max

        self.connected = False
        self.last_seen: Optional[datetime] = None
        self.reconnect_attempts = 0
        self.on_connect: Optional[Callable[[], Awaitable[None]]] = None
        self.on_disconnect: Optional[Callable[[], Awaitable[None]]] = None
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """Start connection monitoring.

        Runs in background until stop() is called.
        """
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info(f"Started monitoring Agent at {self.agent_url}")

    async def _monitor_loop(self):
        """Main monitoring loop."""
        try:
            import aiohttp
        except ImportError:
            logger.error("aiohttp not installed, cannot monitor Agent")
            return

        while self._running:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{self.agent_url}/api/v1/health",
                        timeout=aiohttp.ClientTimeout(total=3)
                    ) as resp:
                        if resp.status == 200:
                            await self._handle_connected()
                        else:
                            await self._handle_disconnected(f"HTTP {resp.status}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                await self._handle_disconnected(str(e))

            await asyncio.sleep(self.check_interval)

    def stop(self):
        """Stop connection monitoring."""
        self._running = False
        if self._task:
            self._task.cancel()
        logger.info("Stopped Agent monitoring")

    async def _handle_connected(self):
        """Handle successful connection."""
        was_disconnected = not self.connected

        if was_disconnected:
            logger.info("Agent connection established")
            self.connected = True
            self.reconnect_attempts = 0
            if self.on_connect:
                try:
                    await self.on_connect()
                except Exception as e:
                    logger.error(f"on_connect callback failed: {e}")

        self.last_seen = datetime.utcnow()

    async def _handle_disconnected(self, reason: str):
        """Handle connection loss."""
        was_connected = self.connected

        if was_connected:
            logger.warning(f"Agent connection lost: {reason}")
            self.connected = False
            if self.on_disconnect:
                try:
                    await self.on_disconnect()
                except Exception as e:
                    logger.error(f"on_disconnect callback failed: {e}")

        self.reconnect_attempts += 1

        if self.reconnect_attempts <= self.max_reconnect_attempts:
            # Exponential backoff
            delay = min(
                self.backoff_base * (2 ** (self.reconnect_attempts - 1)),
                self.backoff_max
            )
            logger.info(f"Reconnect attempt {self.reconnect_attempts}/{self.max_reconnect_attempts} in {delay:.1f}s")
        else:
            logger.error("Max reconnection attempts reached - Agent offline")

    def get_status(self) -> Dict[str, Any]:
        """Get current connection status.

        Returns:
            dict: Connection status information
        """
        return {
            "connected": self.connected,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "reconnect_attempts": self.reconnect_attempts,
            "agent_url": self.agent_url,
        }


class TestRecoveryManager:
    """Recover incomplete tests after connection loss.

    Handles tests that were interrupted due to Agent disconnection,
    marking them as failed and preserving any partial results.
    """

    # Tests older than this are considered abandoned
    ABANDONMENT_THRESHOLD_SECONDS = 300  # 5 minutes

    def __init__(self, db_path: str, agent_url: str):
        """Initialize test recovery manager.

        Args:
            db_path: Path to SQLite database
            agent_url: Base URL of Agent API
        """
        self.db_path = db_path
        self.agent_url = agent_url

    async def check_incomplete_tests(self) -> List[Dict[str, Any]]:
        """Find tests that were interrupted.

        Returns:
            list: List of incomplete test run dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT id, test_type, started_at, config_json
                FROM test_runs
                WHERE status = 'running'
                ORDER BY started_at DESC
            """)
            return [
                {
                    "id": row["id"],
                    "test_type": row["test_type"],
                    "started_at": row["started_at"],
                    "config": json.loads(row["config_json"]),
                }
                for row in cursor.fetchall()
            ]

    async def mark_test_failed(self, test_id: int, reason: str):
        """Mark an incomplete test as failed.

        Updates the test status and marks pending ports as skipped.

        Args:
            test_id: Test run ID
            reason: Failure reason description
        """
        with sqlite3.connect(self.db_path) as conn:
            # Update test run status
            conn.execute("""
                UPDATE test_runs
                SET status = 'failed',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
            """, (test_id,))

            # Update pending ports
            conn.execute("""
                UPDATE port_results
                SET result = 'skipped',
                    failure_reason = ?
                WHERE test_run_id = ? AND result = 'pending'
            """, (reason, test_id))

            conn.commit()

        logger.info(f"Marked test {test_id} as failed: {reason}")

    async def recover_on_reconnect(self):
        """Handle test recovery when Agent reconnects.

        Checks for incomplete tests and marks old ones as failed.
        Recent tests may be resumable depending on implementation.
        """
        incomplete = await self.check_incomplete_tests()

        if not incomplete:
            logger.debug("No incomplete tests to recover")
            return

        for test in incomplete:
            # Parse start time
            try:
                started = datetime.fromisoformat(test["started_at"])
            except (ValueError, TypeError):
                started = datetime.min

            age_seconds = (datetime.utcnow() - started).total_seconds()

            if age_seconds > self.ABANDONMENT_THRESHOLD_SECONDS:
                # Test is old enough to be considered abandoned
                await self.mark_test_failed(
                    test["id"],
                    "Connection lost during test"
                )
                logger.info(f"Recovered abandoned test {test['id']} ({test['test_type']})")
            else:
                # Recent test - could potentially be resumed
                logger.warning(
                    f"Test {test['id']} was interrupted but may be resumable "
                    f"(age: {age_seconds:.0f}s)"
                )

    async def cleanup_stale_tests(self):
        """Mark all stale running tests as failed.

        Called on startup to clean up any tests left in 'running' state
        from a previous crash.
        """
        incomplete = await self.check_incomplete_tests()

        for test in incomplete:
            await self.mark_test_failed(
                test["id"],
                "System restart - test was interrupted"
            )

        if incomplete:
            logger.info(f"Cleaned up {len(incomplete)} stale tests on startup")
