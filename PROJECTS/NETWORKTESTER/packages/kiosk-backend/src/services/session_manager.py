"""Test session state management."""

import asyncio
import logging
import secrets
import time
from datetime import datetime
from typing import Optional, Any, Callable, Coroutine

logger = logging.getLogger(__name__)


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
    """

    def __init__(self):
        """Initialize session manager."""
        self._current_session: Optional[TestSession] = None
        self._session_history: list[TestSession] = []
        self._max_history = 100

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

    def create_session(
        self,
        session_type: str,
        config: dict[str, Any],
        prefix: str = "test",
    ) -> TestSession:
        """Create a new test session.

        Args:
            session_type: Type of test
            config: Test configuration
            prefix: ID prefix

        Returns:
            TestSession: New session

        Raises:
            SessionExistsError: If a session is already running
        """
        if self.has_active_session:
            raise SessionExistsError(
                f"Session {self._current_session.session_id} is already running"
            )

        session_id = self.generate_session_id(prefix)
        session = TestSession(session_id, session_type, config)
        self._current_session = session

        return session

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

    def complete_session(self, results: dict[str, Any]) -> None:
        """Complete the current session.

        Args:
            results: Test results
        """
        if self._current_session is None:
            return

        self._current_session.complete(results)
        self._archive_session()

    def fail_session(self, error: str) -> None:
        """Fail the current session.

        Args:
            error: Error message
        """
        if self._current_session is None:
            return

        self._current_session.fail(error)
        self._archive_session()

    def stop_session(self) -> Optional[dict[str, Any]]:
        """Stop the current session.

        Returns:
            dict: Session results or None
        """
        if self._current_session is None:
            return None

        self._current_session.stop()
        results = self._current_session.to_dict()
        self._archive_session()
        return results

    def _archive_session(self) -> None:
        """Archive current session to history."""
        if self._current_session is not None:
            self._session_history.insert(0, self._current_session)
            if len(self._session_history) > self._max_history:
                self._session_history = self._session_history[: self._max_history]
            self._current_session = None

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
