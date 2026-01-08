"""Test session management service."""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, Any, Literal

from .iperf3_service import get_iperf3_service

logger = logging.getLogger(__name__)


@dataclass
class TestSession:
    """Represents an active test session."""

    session_id: str
    test_type: Literal["throughput", "latency", "bidirectional"]
    duration_seconds: int
    direction: Literal["download", "upload"]
    parallel_streams: int
    target_bandwidth: Optional[str]
    port: int
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_metrics: Dict[str, Any] = field(default_factory=dict)
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SessionService:
    """Manages test sessions.

    Tracks active and completed test sessions, coordinates with
    iperf3 service for test execution.
    """

    # Default thresholds
    DEFAULT_THROUGHPUT_THRESHOLD_MBPS = 900
    DEFAULT_LATENCY_THRESHOLD_MS = 5
    DEFAULT_JITTER_THRESHOLD_MS = 2
    DEFAULT_PACKET_LOSS_THRESHOLD_PERCENT = 0.1

    def __init__(self):
        """Initialize session service."""
        self._sessions: Dict[str, TestSession] = {}
        self._last_results: Optional[Dict[str, Any]] = None

        # Configurable thresholds
        self.throughput_threshold_mbps = self.DEFAULT_THROUGHPUT_THRESHOLD_MBPS
        self.latency_threshold_ms = self.DEFAULT_LATENCY_THRESHOLD_MS
        self.jitter_threshold_ms = self.DEFAULT_JITTER_THRESHOLD_MS
        self.packet_loss_threshold_percent = self.DEFAULT_PACKET_LOSS_THRESHOLD_PERCENT

    def create_session(
        self,
        test_type: str,
        duration_seconds: int,
        direction: str = "download",
        parallel_streams: int = 1,
        target_bandwidth: Optional[str] = None,
        port: int = 5201,
    ) -> TestSession:
        """Create a new test session.

        Args:
            test_type: Type of test (throughput, latency, bidirectional)
            duration_seconds: Test duration
            direction: Traffic direction
            parallel_streams: Number of parallel streams
            target_bandwidth: Target bandwidth (e.g., '100M')
            port: iperf3 server port

        Returns:
            TestSession: Created session
        """
        session_id = str(uuid.uuid4())[:8]

        session = TestSession(
            session_id=session_id,
            test_type=test_type,
            duration_seconds=duration_seconds,
            direction=direction,
            parallel_streams=parallel_streams,
            target_bandwidth=target_bandwidth,
            port=port,
        )

        self._sessions[session_id] = session
        logger.info(f"Created test session {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[TestSession]:
        """Get a test session by ID.

        Args:
            session_id: Session identifier

        Returns:
            Optional[TestSession]: Session if found
        """
        return self._sessions.get(session_id)

    def start_session(self, session_id: str) -> bool:
        """Start a test session.

        Starts the iperf3 server for the session.

        Args:
            session_id: Session identifier

        Returns:
            bool: True if started successfully
        """
        session = self._sessions.get(session_id)
        if not session:
            return False

        if session.status != "pending":
            return False

        # Start iperf3 server
        iperf3_service = get_iperf3_service()
        try:
            success, pid = iperf3_service.start_server(session.port)
            if success:
                session.status = "running"
                session.started_at = datetime.utcnow()
                logger.info(f"Started session {session_id} on port {session.port}")
                return True
        except Exception as e:
            session.status = "failed"
            session.error = str(e)
            logger.error(f"Failed to start session {session_id}: {e}")

        return False

    def stop_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Stop a test session and get results.

        Args:
            session_id: Session identifier

        Returns:
            Optional[Dict]: Test results
        """
        session = self._sessions.get(session_id)
        if not session:
            return None

        # Stop iperf3 server
        iperf3_service = get_iperf3_service()
        iperf3_service.stop_server(session.port)

        session.completed_at = datetime.utcnow()

        if session.status == "running":
            session.status = "completed"
            session.results = self._generate_results(session)
            self._last_results = session.results
        else:
            session.status = "failed"

        logger.info(f"Stopped session {session_id}, status: {session.status}")
        return session.results

    def get_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session status.

        Args:
            session_id: Session identifier

        Returns:
            Optional[Dict]: Session status
        """
        session = self._sessions.get(session_id)
        if not session:
            return None

        elapsed = 0.0
        if session.started_at:
            if session.completed_at:
                elapsed = (session.completed_at - session.started_at).total_seconds()
            else:
                elapsed = (datetime.utcnow() - session.started_at).total_seconds()

        return {
            "session_id": session.session_id,
            "status": session.status,
            "elapsed_seconds": round(elapsed, 2),
            "total_seconds": session.duration_seconds,
            "current_metrics": session.current_metrics or None,
        }

    def get_last_results(self) -> Optional[Dict[str, Any]]:
        """Get results from last completed test.

        Returns:
            Optional[Dict]: Last test results
        """
        return self._last_results

    def update_metrics(self, session_id: str, throughput_mbps: float, retransmits: int = 0):
        """Update current metrics for a session.

        Args:
            session_id: Session identifier
            throughput_mbps: Current throughput
            retransmits: Current retransmit count
        """
        session = self._sessions.get(session_id)
        if session:
            session.current_metrics = {
                "throughput_mbps": throughput_mbps,
                "retransmits": retransmits,
            }

    def _generate_results(self, session: TestSession) -> Dict[str, Any]:
        """Generate test results.

        In a real implementation, this would parse iperf3 output.
        For now, it returns placeholder results.

        Args:
            session: Test session

        Returns:
            Dict: Test results
        """
        # Calculate duration
        duration = 0.0
        if session.started_at and session.completed_at:
            duration = (session.completed_at - session.started_at).total_seconds()

        # Use current metrics if available
        throughput_mbps = session.current_metrics.get("throughput_mbps", 0.0)
        retransmits = session.current_metrics.get("retransmits", 0)

        # Calculate pass/fail based on thresholds
        throughput_passed = throughput_mbps >= self.throughput_threshold_mbps

        return {
            "throughput": {
                "bits_per_second": int(throughput_mbps * 1_000_000),
                "mbps": round(throughput_mbps, 1),
                "pass": throughput_passed,
                "threshold_mbps": self.throughput_threshold_mbps,
            },
            "latency": None,  # Would be populated for latency tests
            "packet_loss": None,  # Would be populated for UDP tests
            "retransmits": retransmits,
            "duration_seconds": round(duration, 2),
        }

    def cleanup_old_sessions(self, max_age_seconds: int = 3600):
        """Remove old completed sessions.

        Args:
            max_age_seconds: Maximum age in seconds
        """
        now = datetime.utcnow()
        to_remove = []

        for session_id, session in self._sessions.items():
            if session.completed_at:
                age = (now - session.completed_at).total_seconds()
                if age > max_age_seconds:
                    to_remove.append(session_id)

        for session_id in to_remove:
            del self._sessions[session_id]

        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old sessions")


# Singleton instance
_session_service: Optional[SessionService] = None


def get_session_service() -> SessionService:
    """Get global session service instance.

    Returns:
        SessionService: Singleton service instance
    """
    global _session_service
    if _session_service is None:
        _session_service = SessionService()
    return _session_service
