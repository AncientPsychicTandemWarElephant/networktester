"""Test session state management."""

import asyncio
import logging
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Any, Callable, Coroutine

logger = logging.getLogger(__name__)


# =============================================================================
# SOW-051: Live metrics support for real-time streaming
# =============================================================================


class SessionExistsError(Exception):
    """Raised when trying to start a session while one is already running."""

    pass


class SessionNotFoundError(Exception):
    """Raised when session is not found."""

    pass


class TestSession:
    """Represents a test session."""

    def __init__(
        self,
        session_id: str,
        session_type: str,
        config: dict[str, Any],
    ):
        """Initialize test session.

        Args:
            session_id: Unique session identifier
            session_type: Type of test (production, load, interference)
            config: Test configuration
        """
        self.session_id = session_id
        self.session_type = session_type
        self.config = config
        self.status = "created"
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.results: dict[str, Any] = {}
        self.progress: dict[str, Any] = {}
        self.events: list[dict[str, Any]] = []
        self._task: Optional[asyncio.Task] = None

        # SOW-051: Live metrics for real-time streaming updates
        self._live_metrics: dict[str, dict[str, Any]] = {}  # port -> latest metrics
        self._live_metrics_lock = asyncio.Lock()

    @property
    def elapsed_seconds(self) -> float:
        """Get elapsed time in seconds."""
        if self.started_at is None:
            return 0.0
        end_time = self.completed_at or datetime.utcnow()
        return (end_time - self.started_at).total_seconds()

    def start(self) -> None:
        """Mark session as started."""
        self.status = "running"
        self.started_at = datetime.utcnow()

    def complete(self, results: dict[str, Any]) -> None:
        """Mark session as completed.

        Args:
            results: Test results
        """
        self.status = "completed"
        self.completed_at = datetime.utcnow()
        self.results = results

    def fail(self, error: str) -> None:
        """Mark session as failed.

        Args:
            error: Error message
        """
        self.status = "failed"
        self.completed_at = datetime.utcnow()
        self.results["error"] = error

    def stop(self) -> None:
        """Mark session as stopped."""
        self.status = "stopped"
        self.completed_at = datetime.utcnow()
        if self._task and not self._task.done():
            self._task.cancel()

    def add_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Add an event to the session log.

        Args:
            event_type: Type of event
            data: Event data
        """
        self.events.append({
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "type": event_type,
            **data,
        })

    def update_progress(self, progress: dict[str, Any]) -> None:
        """Update session progress.

        Args:
            progress: Progress data
        """
        self.progress.update(progress)

    # =========================================================================
    # SOW-051: Live metrics methods for real-time streaming
    # =========================================================================

    async def update_live_metrics(self, port: str, metrics: dict[str, Any]) -> None:
        """Update live metrics for a port (async version).

        Thread-safe update within asyncio context.

        Args:
            port: Port identifier (e.g., "port1")
            metrics: Metrics dict with throughputMbps, timestamp, etc.
        """
        async with self._live_metrics_lock:
            self._live_metrics[port] = {
                **metrics,
                "updated_at": time.time(),
            }

    def update_live_metrics_sync(self, port: str, metrics: dict[str, Any]) -> None:
        """Update live metrics for a port (synchronous version).

        Note: Should only be called from within the same event loop.
        Use this in non-async callbacks within the asyncio context.

        Args:
            port: Port identifier
            metrics: Metrics dict
        """
        self._live_metrics[port] = {
            **metrics,
            "updated_at": time.time(),
        }

    def get_live_metrics(self) -> list[dict[str, Any]]:
        """Get current live metrics for all ports.

        Returns:
            List of metrics dicts with port field included
        """
        return [
            {"port": port, **metrics}
            for port, metrics in self._live_metrics.items()
        ]

    def clear_live_metrics(self) -> None:
        """Clear all live metrics (called on test/segment completion)."""
        self._live_metrics.clear()

    def to_dict(self) -> dict[str, Any]:
        """Convert session to dictionary.

        Returns:
            dict: Session data
        """
        return {
            "session_id": self.session_id,
            "session_type": self.session_type,
            "status": self.status,
            "config": self.config,
            "created_at": self.created_at.isoformat() + "Z",
            "started_at": self.started_at.isoformat() + "Z" if self.started_at else None,
            "completed_at": self.completed_at.isoformat() + "Z" if self.completed_at else None,
            "elapsed_seconds": self.elapsed_seconds,
            "progress": self.progress,
            "results": self.results,
            "events": self.events,
        }


class SessionManager:
    """Manages test sessions.

    Ensures only one test runs at a time and tracks
    session state.

    SOW-093: Thread-safe session operations with asyncio.Lock
    """

    # Session timeout configuration
    SESSION_TIMEOUT_SECONDS = 30  # Time before pending session times out
    MAX_SESSION_DURATION_SECONDS = 7200  # 2 hours max duration
    # SOW-038 § 3.1: Session cleanup configuration
    MAX_STORED_SESSIONS = 100
    SESSION_MAX_AGE_HOURS = 24

    def __init__(self):
        """Initialize session manager."""
        self._current_session: Optional[TestSession] = None
        self._session_history: list[TestSession] = []
        self._max_history = self.MAX_STORED_SESSIONS
        self._watchdog_task: Optional[asyncio.Task] = None
        # SOW-093: Lock for thread-safe session operations
        self._session_lock = asyncio.Lock()

    @property
    def has_active_session(self) -> bool:
        """Check if there is an active session."""
        return (
            self._current_session is not None
            and self._current_session.status in ("created", "running")
        )

    @property
    def current_session(self) -> Optional[TestSession]:
        """Get current session."""
        return self._current_session

    def generate_session_id(self, prefix: str) -> str:
        """Generate a unique session ID.

        Args:
            prefix: Session type prefix (prod, load, int)

        Returns:
            str: Unique session ID
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        suffix = secrets.token_hex(3)
        return f"{prefix}_{timestamp}_{suffix}"

    async def create_session(
        self,
        session_type: str,
        config: dict[str, Any],
        prefix: str = "test",
    ) -> TestSession:
        """Create a new test session.

        SOW-093: Thread-safe with asyncio.Lock

        Args:
            session_type: Type of test
            config: Test configuration
            prefix: ID prefix

        Returns:
            TestSession: New session

        Raises:
            SessionExistsError: If a session is already running
        """
        async with self._session_lock:
            if self.has_active_session:
                raise SessionExistsError(
                    f"Session {self._current_session.session_id} is already running"
                )

            session_id = self.generate_session_id(prefix)
            session = TestSession(session_id, session_type, config)
            self._current_session = session

            # Start the session watchdog for timeout handling
            self._start_watchdog(session_id)

            return session

    def _start_watchdog(self, session_id: str) -> None:
        """Start the session timeout watchdog.

        Args:
            session_id: Session to watch
        """
        # Cancel any existing watchdog
        if self._watchdog_task and not self._watchdog_task.done():
            self._watchdog_task.cancel()

        self._watchdog_task = asyncio.create_task(
            self._session_watchdog(session_id)
        )

    async def _session_watchdog(self, session_id: str) -> None:
        """Watch for session timeout.

        Auto-fails sessions that:
        - Never start (pending too long)
        - Run too long (max duration exceeded)

        Args:
            session_id: Session to monitor
        """
        try:
            # First wait for session to start (or timeout)
            await asyncio.sleep(self.SESSION_TIMEOUT_SECONDS)

            session = self.get_session(session_id)
            if session and session.status == "created":
                logger.warning(f"Session {session_id} timed out waiting to start")
                session.status = "timeout"
                session.results["error"] = "Session timed out waiting to start"
                self._archive_session()
                return

            # If running, check for max duration
            while session and session.status == "running":
                if session.elapsed_seconds > self.MAX_SESSION_DURATION_SECONDS:
                    logger.warning(
                        f"Session {session_id} exceeded max duration, stopping"
                    )
                    session.fail("Session exceeded maximum duration")
                    self._archive_session()
                    return

                await asyncio.sleep(60)  # Check every minute
                session = self.get_session(session_id)

        except asyncio.CancelledError:
            pass  # Watchdog cancelled, session completed normally
        except Exception as e:
            logger.error(f"Watchdog error for session {session_id}: {e}")

    def start_session(
        self,
        task_func: Optional[Callable[[], Coroutine[Any, Any, None]]] = None,
    ) -> bool:
        """Start the current session.

        Args:
            task_func: Optional async function to run as background task

        Returns:
            bool: True if started
        """
        if self._current_session is None:
            return False

        self._current_session.start()

        if task_func:
            self._current_session._task = asyncio.create_task(task_func())

        return True

    def get_session(self, session_id: str) -> Optional[TestSession]:
        """Get a session by ID.

        Args:
            session_id: Session identifier

        Returns:
            TestSession: Session or None
        """
        if (
            self._current_session is not None
            and self._current_session.session_id == session_id
        ):
            return self._current_session

        for session in self._session_history:
            if session.session_id == session_id:
                return session

        return None

    async def complete_session(self, results: dict[str, Any]) -> None:
        """Complete the current session.

        SOW-093: Thread-safe with asyncio.Lock

        Args:
            results: Test results
        """
        async with self._session_lock:
            if self._current_session is None:
                return

            self._current_session.complete(results)
            self._archive_session()

    async def fail_session(self, error: str) -> None:
        """Fail the current session.

        SOW-093: Thread-safe with asyncio.Lock

        Args:
            error: Error message
        """
        async with self._session_lock:
            if self._current_session is None:
                return

            self._current_session.fail(error)
            self._archive_session()

    async def stop_session(self) -> Optional[dict[str, Any]]:
        """Stop the current session.

        SOW-093: Thread-safe with asyncio.Lock

        Returns:
            dict: Session results or None
        """
        async with self._session_lock:
            if self._current_session is None:
                return None

            self._current_session.stop()
            results = self._current_session.to_dict()
            self._archive_session()
            return results

    def _archive_session(self) -> None:
        """Archive current session to history."""
        if self._current_session is not None:
            # Cancel the watchdog when session is archived
            if self._watchdog_task and not self._watchdog_task.done():
                self._watchdog_task.cancel()
                self._watchdog_task = None

            self._session_history.insert(0, self._current_session)
            self._current_session = None

        # SOW-038 § 3.1: Clean up old sessions
        self._cleanup_old_sessions()

    def _cleanup_old_sessions(self) -> None:
        """Remove sessions that exceed max count or max age.

        SOW-038 § 3.1: Session Cleanup
        - Max stored sessions: 100
        - Max session age: 24 hours
        """
        now = datetime.utcnow()
        max_age = timedelta(hours=self.SESSION_MAX_AGE_HOURS)

        # Filter out sessions older than max age
        self._session_history = [
            session for session in self._session_history
            if (now - session.created_at) < max_age
        ]

        # Enforce max session count
        if len(self._session_history) > self._max_history:
            self._session_history = self._session_history[: self._max_history]

    def get_last_results(self) -> Optional[dict[str, Any]]:
        """Get results from last completed session.

        Returns:
            dict: Results or None
        """
        for session in self._session_history:
            if session.status == "completed":
                return session.results
        return None


# Singleton instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get global session manager instance.

    Returns:
        SessionManager: Singleton instance
    """
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
