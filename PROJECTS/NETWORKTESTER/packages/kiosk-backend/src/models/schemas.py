"""Pydantic models for API requests and responses."""

from enum import Enum
from typing import Optional, Literal, Any
from pydantic import BaseModel, Field, ConfigDict


def to_camel(string: str) -> str:
    """Convert snake_case to camelCase."""
    components = string.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


class CamelCaseModel(BaseModel):
    """Base model that serializes to camelCase."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


# SOW-034: Test Method enum
class TestMethod(str, Enum):
    """Test execution method."""
    CONTINUOUS = "continuous"
    EVENT_CHUNKED = "event-chunked"


# Production Test Models
class ProductionTestStartRequest(BaseModel):
    """Request to start a production test."""

    ports: list[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of ports to test",
    )
    test_duration_seconds: int = Field(10, ge=1, le=300)
    throughput_threshold_mbps: int = Field(900, ge=1, le=10000)


class PortResult(CamelCaseModel):
    """Result for a single port test."""

    port: str
    status: Literal["pass", "fail", "pending", "skipped"]
    throughput_mbps: Optional[float] = None
    link: Optional[Literal["up", "down"]] = None
    speed: Optional[str] = None


class ProductionTestStatusResponse(CamelCaseModel):
    """Production test status response."""

    session_id: str
    status: Literal["started", "running", "completed", "failed", "stopped"]
    current_port: Optional[str] = None
    current_port_index: Optional[int] = None
    total_ports: int
    elapsed_seconds: float = 0
    ports_completed: list[PortResult] = []
    current_metrics: Optional[dict[str, Any]] = None
    overall_pass: Optional[bool] = None


# Load Test Models
class BandwidthTarget(BaseModel):
    """Bandwidth target configuration."""

    mode: Literal["maximum", "fixed"] = "maximum"
    value_mbps: Optional[int] = None


class LoadTestStartRequest(BaseModel):
    """Request to start a load test."""

    traffic_type: Literal["tcp", "udp", "bidirectional"] = "udp"
    duration_seconds: int = Field(120, ge=1, le=7200)
    bandwidth_target: BandwidthTarget = Field(default_factory=lambda: BandwidthTarget(mode="maximum"))
    parallel_streams: int = Field(4, ge=1, le=10)
    ports: list[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of ports to test",
    )
    traffic_pattern: Literal["constant", "burst", "ramp"] = "constant"
    # SOW-034: Test method and event support
    test_method: TestMethod = TestMethod.CONTINUOUS
    events: Optional[list[dict[str, Any]]] = None  # Timeline events for event-chunked
    channel_configs: Optional[list[dict[str, Any]]] = None  # Per-channel traffic types
    thresholds: Optional[dict[str, Any]] = None  # Threshold configuration


class PortMetrics(CamelCaseModel):
    """Metrics for a single port during load test."""

    port: str
    throughput_mbps: float
    status: Literal["healthy", "degraded", "failed"]


class AggregateMetrics(CamelCaseModel):
    """Aggregate metrics for load test."""

    throughput_mbps: float
    theoretical_max_mbps: float
    efficiency_percent: float


class LoadTestMetricsResponse(BaseModel):
    """Load test metrics response."""

    session_id: str
    status: Literal["started", "running", "completed", "failed", "stopped"]
    elapsed_seconds: float
    total_seconds: int
    aggregate: AggregateMetrics
    ports: list[PortMetrics]
    metrics: dict[str, Any]


# Interference Test Models
class InterferenceStartRequest(BaseModel):
    """Request to start interference test."""

    level_percent: int = Field(0, ge=0, le=100)
    traffic_type: Literal["tcp", "udp"] = "udp"
    link_speed_mbps: int = Field(1000, ge=1, le=10000)


class InterferenceLevelRequest(BaseModel):
    """Request to adjust interference level."""

    level_percent: int = Field(..., ge=0, le=100)


class InterferenceFeedbackRequest(BaseModel):
    """Request to log operator feedback.

    SOW-049: Updated to match frontend FeedbackType (shared.ts:100-108)
    """

    type: Literal[
        # Positive feedback
        "all_good",
        # Warning-level feedback (degraded but usable)
        "video_choppy",
        "ctrl_lag",
        "audio_issues",
        # Critical-level feedback (unusable)
        "video_frozen",
        "ctrl_lost",
        "lost_conn",
        # Custom feedback
        "custom",
        # Legacy types (kept for backwards compatibility)
        "audio_dropout",
        "complete_loss",
        "latency_spike",
    ]
    custom_text: Optional[str] = None


class InterferenceFeedbackEvent(BaseModel):
    """A feedback event record."""

    timestamp: str
    type: str
    level_at_time: int
    custom_text: Optional[str] = None


class InterferenceSummary(BaseModel):
    """Summary of interference test."""

    max_level_reached: int
    first_warning_level: Optional[int] = None
    first_critical_level: Optional[int] = None
    headroom_percent: Optional[int] = None


# Config Models
class ConfigUpdateRequest(BaseModel):
    """Request to update configuration."""

    agent_ip: Optional[str] = None
    agent_port: Optional[int] = None
    default_test_duration: Optional[int] = None
    default_threshold_mbps: Optional[int] = None


class PresetCreateRequest(BaseModel):
    """Request to create a test preset."""

    name: str = Field(..., min_length=1, max_length=50)
    test_type: Literal["production", "load", "interference"]
    config: dict[str, Any]
