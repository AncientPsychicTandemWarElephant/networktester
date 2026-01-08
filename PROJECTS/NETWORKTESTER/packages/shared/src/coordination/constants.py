"""Constants for test coordination protocol."""

from enum import Enum


class SessionState(str, Enum):
    """Test session states."""

    PENDING = "pending"
    WAITING = "waiting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    INTERRUPTED = "interrupted"


class ConnectionState(str, Enum):
    """Agent connection states."""

    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"
    OFFLINE = "offline"


class TestDirection(str, Enum):
    """Test traffic direction."""

    DOWNLOAD = "download"
    UPLOAD = "upload"
    BIDIRECTIONAL = "bidirectional"


class TestType(str, Enum):
    """Test types."""

    THROUGHPUT = "throughput"
    LATENCY = "latency"
    JITTER = "jitter"
    PACKET_LOSS = "packet_loss"
    COMPREHENSIVE = "comprehensive"


# Default values
DEFAULT_AGENT_URL = "http://10.42.0.51:8080"
DEFAULT_AGENT_IP = "10.42.0.51"
DEFAULT_IPERF3_PORT = 5201

# Timeout configuration (milliseconds unless noted)
TIMEOUTS = {
    "health_check_ms": 5000,
    "session_creation_ms": 10000,
    "client_wait_seconds": 30,
    "test_duration_default_seconds": 10,
    "test_duration_max_seconds": 300,
    "results_fetch_ms": 10000,
    "status_poll_interval_ms": 1000,
}

# Retry configuration
RETRY_CONFIG = {
    "max_retries": 3,
    "retry_delays_seconds": [1, 2, 5],
    "timeout_multiplier": 1.5,
    "retriable_errors": [
        "AGENT_UNREACHABLE",
        "CLIENT_DISCONNECT",
        "SESSION_TIMEOUT",
    ],
}

# Reconnection configuration
RECONNECTION_CONFIG = {
    "health_check_interval_ms": 5000,
    "health_check_timeout_ms": 3000,
    "disconnect_threshold": 3,
    "reconnect_attempts": 10,
    "reconnect_backoff_base_ms": 1000,
    "reconnect_backoff_max_ms": 30000,
    "reconnect_backoff_multiplier": 2.0,
}

# Test thresholds (production test pass/fail criteria)
TEST_THRESHOLDS = {
    "throughput_mbps": 900,
    "latency_max_ms": 5.0,
    "jitter_max_ms": 2.0,
    "packet_loss_max_percent": 0.1,
}
