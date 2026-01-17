"""Pydantic schemas for Agent API requests and responses."""

from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field


# === Test Endpoint Schemas ===


class TestStartRequest(BaseModel):
    """Request body for starting a test session."""

    test_type: Literal["throughput", "latency", "bidirectional"]
    duration_seconds: int = Field(..., ge=1, le=7200, description="Test duration 1-7200 seconds (up to 2hr)")
    direction: Literal["download", "upload"] = "download"
    parallel_streams: int = Field(1, ge=1, le=10, description="Parallel streams 1-10")
    target_bandwidth: Optional[str] = Field(None, description="Target bandwidth e.g. '100M', '1G'")
    port: int = Field(5201, ge=5201, le=5210, description="iperf3 port 5201-5210")


class TestStartResponse(BaseModel):
    """Response for test session start."""

    session_id: str
    status: Literal["started"]
    iperf3_server_port: int
    message: str


class CurrentMetrics(BaseModel):
    """Current test metrics."""

    throughput_mbps: float
    retransmits: int = 0


class TestStatusResponse(BaseModel):
    """Response for test session status."""

    session_id: str
    status: Literal["pending", "running", "completed", "failed"]
    elapsed_seconds: float
    total_seconds: int
    current_metrics: Optional[CurrentMetrics] = None


class ThroughputResult(BaseModel):
    """Throughput test result."""

    bits_per_second: int
    mbps: float
    passed: bool = Field(alias="pass")
    threshold_mbps: int

    class Config:
        populate_by_name = True


class LatencyResult(BaseModel):
    """Latency test result."""

    min_ms: float
    avg_ms: float
    max_ms: float
    jitter_ms: float
    passed: bool = Field(alias="pass")
    threshold_ms: float

    class Config:
        populate_by_name = True


class PacketLossResult(BaseModel):
    """Packet loss result."""

    lost_packets: int
    total_packets: int
    loss_percent: float
    passed: bool = Field(alias="pass")
    threshold_percent: float

    class Config:
        populate_by_name = True


class TestResults(BaseModel):
    """Complete test results."""

    throughput: ThroughputResult
    latency: Optional[LatencyResult] = None
    packet_loss: Optional[PacketLossResult] = None
    retransmits: int = 0
    duration_seconds: float


class TestStopResponse(BaseModel):
    """Response for test session stop."""

    session_id: str
    status: Literal["completed", "failed"]
    results: Optional[TestResults] = None


# === iperf3 Endpoint Schemas ===


class Iperf3StartRequest(BaseModel):
    """Request to start iperf3 server."""

    port: int = Field(5201, ge=5201, le=5210)


class Iperf3StartResponse(BaseModel):
    """Response for iperf3 server start."""

    status: Literal["started"]
    port: int
    pid: int


class Iperf3StopRequest(BaseModel):
    """Request to stop iperf3 server."""

    port: int = Field(5201, ge=5201, le=5210)


class Iperf3StopResponse(BaseModel):
    """Response for iperf3 server stop."""

    status: Literal["stopped"]
    port: int


class Iperf3StartMultiRequest(BaseModel):
    """Request to start multiple iperf3 servers."""

    ports: List[int] = Field(..., min_length=1, max_length=10)


class Iperf3ServerInfo(BaseModel):
    """Information about a running iperf3 server."""

    port: int
    pid: int


class Iperf3StartMultiResponse(BaseModel):
    """Response for multi-server start."""

    status: Literal["started"]
    servers: List[Iperf3ServerInfo]


class Iperf3StopAllResponse(BaseModel):
    """Response for stopping all servers."""

    status: Literal["stopped"]
    stopped_count: int


# === Health Endpoint Schemas ===


class Iperf3ServerStatus(BaseModel):
    """Status of a single iperf3 server."""

    port: int
    running: bool
    pid: Optional[int] = None
    active_connections: int = 0


class Iperf3Status(BaseModel):
    """Overall iperf3 status."""

    servers: List[Iperf3ServerStatus]
    available_ports: List[int]


class InterfaceStatus(BaseModel):
    """Network interface status."""

    status: Literal["up", "down", "unknown"]
    ip: Optional[str] = None
    speed: Optional[str] = None


class AgentInfo(BaseModel):
    """Agent system information."""

    hostname: str
    ip: str
    uptime_seconds: int
    cpu_percent: float
    memory_percent: float
    disk_percent: float


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy", "degraded", "unhealthy"]
    api_version: str
    timestamp: datetime
    agent: AgentInfo
    iperf3: Iperf3Status
    interfaces: Dict[str, InterfaceStatus]


# === Parsed Test Result Models ===


class TcpTestResult(BaseModel):
    """Parsed TCP test result."""

    throughput_bps: int
    throughput_mbps: float
    retransmits: int = 0
    duration_seconds: float
    interval_count: int = 0
    throughput_variance_percent: float = 0.0


class UdpTestResult(BaseModel):
    """Parsed UDP test result."""

    throughput_bps: int
    throughput_mbps: float
    jitter_ms: float
    lost_packets: int
    total_packets: int
    loss_percent: float
    duration_seconds: float
