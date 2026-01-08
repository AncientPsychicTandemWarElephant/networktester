"""Message schemas for test coordination protocol."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any

from .constants import SessionState, TestDirection, TestType


@dataclass
class TestConfig:
    """Configuration for a test run."""

    test_type: str = TestType.THROUGHPUT.value
    duration_seconds: int = 10
    direction: str = TestDirection.DOWNLOAD.value
    parallel_streams: int = 1
    target_bandwidth: Optional[int] = None
    interface: str = "eth0"
    retry_on_fail: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "test_type": self.test_type,
            "duration_seconds": self.duration_seconds,
            "direction": self.direction,
            "parallel_streams": self.parallel_streams,
            "target_bandwidth": self.target_bandwidth,
            "interface": self.interface,
            "retry_on_fail": self.retry_on_fail,
        }


@dataclass
class SessionInfo:
    """Information about a test session."""

    session_id: str
    status: str
    iperf3_port: int
    agent_ip: str
    timeout_seconds: int
    created_at: datetime

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "status": self.status,
            "iperf3_port": self.iperf3_port,
            "agent_ip": self.agent_ip,
            "timeout_seconds": self.timeout_seconds,
            "created_at": self.created_at.isoformat() + "Z",
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SessionInfo":
        """Create from dictionary."""
        created_at = data.get("created_at", "")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        return cls(
            session_id=data["session_id"],
            status=data["status"],
            iperf3_port=data.get("iperf3_port", 5201),
            agent_ip=data.get("agent_ip", "10.42.0.51"),
            timeout_seconds=data.get("timeout_seconds", 120),
            created_at=created_at,
        )


@dataclass
class CurrentMetrics:
    """Current metrics during a running test."""

    throughput_mbps: float = 0.0
    retransmits: int = 0
    streams_active: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "throughput_mbps": round(self.throughput_mbps, 2),
            "retransmits": self.retransmits,
            "streams_active": self.streams_active,
        }


@dataclass
class TestStatus:
    """Status of a test session."""

    session_id: str
    status: str
    started_at: Optional[datetime] = None
    elapsed_seconds: float = 0.0
    total_seconds: float = 0.0
    current_metrics: CurrentMetrics = field(default_factory=CurrentMetrics)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "session_id": self.session_id,
            "status": self.status,
            "started_at": self.started_at.isoformat() + "Z" if self.started_at else None,
            "elapsed_seconds": round(self.elapsed_seconds, 2),
            "total_seconds": self.total_seconds,
            "current_metrics": self.current_metrics.to_dict(),
        }
        if self.error:
            result["error"] = self.error
        return result


@dataclass
class ClientResults:
    """Results from the iperf3 client."""

    throughput_bps: int = 0
    retransmits: int = 0
    lost_packets: int = 0
    total_packets: int = 0
    jitter_ms: float = 0.0
    duration_seconds: float = 0.0
    raw_iperf3_json: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "throughput_bps": self.throughput_bps,
            "retransmits": self.retransmits,
            "lost_packets": self.lost_packets,
            "total_packets": self.total_packets,
            "jitter_ms": round(self.jitter_ms, 3),
            "duration_seconds": round(self.duration_seconds, 2),
        }
        if self.raw_iperf3_json:
            result["raw_iperf3_json"] = self.raw_iperf3_json
        return result

    @classmethod
    def from_iperf3_json(cls, data: dict[str, Any]) -> "ClientResults":
        """Parse from iperf3 JSON output."""
        end = data.get("end", {})
        sum_sent = end.get("sum_sent", {})
        sum_received = end.get("sum_received", {})
        streams = end.get("streams", [{}])

        # Use sent stats for upload, received for download
        throughput_bps = sum_received.get("bits_per_second", sum_sent.get("bits_per_second", 0))
        retransmits = sum_sent.get("retransmits", 0)

        # UDP stats
        lost = sum_received.get("lost_packets", 0)
        total = sum_received.get("packets", 0)
        jitter = sum_received.get("jitter_ms", 0.0)

        duration = end.get("test_duration", {}).get("seconds", 0.0)
        if not duration and streams:
            duration = streams[0].get("sender", {}).get("seconds", 0.0)

        return cls(
            throughput_bps=int(throughput_bps),
            retransmits=retransmits,
            lost_packets=lost,
            total_packets=total,
            jitter_ms=jitter,
            duration_seconds=duration,
        )


@dataclass
class MetricResult:
    """Result for a single metric with pass/fail."""

    measured: float
    threshold: float
    unit: str
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            f"measured_{self.unit}": round(self.measured, 3),
            f"threshold_{self.unit}": self.threshold,
            "pass": self.passed,
        }


@dataclass
class TestResults:
    """Final test results with pass/fail evaluation."""

    throughput: Optional[MetricResult] = None
    latency: Optional[dict[str, Any]] = None
    jitter: Optional[MetricResult] = None
    packet_loss: Optional[dict[str, Any]] = None
    overall_pass: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        if self.throughput:
            result["throughput"] = {
                "measured_mbps": round(self.throughput.measured, 2),
                "threshold_mbps": self.throughput.threshold,
                "pass": self.throughput.passed,
            }
        if self.latency:
            result["latency"] = self.latency
        if self.jitter:
            result["jitter"] = {
                "measured_ms": round(self.jitter.measured, 3),
                "threshold_ms": self.jitter.threshold,
                "pass": self.jitter.passed,
            }
        if self.packet_loss:
            result["packet_loss"] = self.packet_loss
        result["overall_pass"] = self.overall_pass
        return result


@dataclass
class FinalResults:
    """Complete final results response."""

    session_id: str
    status: str
    completed_at: datetime
    duration_actual_seconds: float
    results: TestResults

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "status": self.status,
            "completed_at": self.completed_at.isoformat() + "Z",
            "duration_actual_seconds": round(self.duration_actual_seconds, 2),
            "results": self.results.to_dict(),
        }
