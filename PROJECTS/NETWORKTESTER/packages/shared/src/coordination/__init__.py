"""Test coordination protocol package."""

from .constants import (
    SessionState,
    ConnectionState,
    TestDirection,
    TestType,
    DEFAULT_AGENT_URL,
    DEFAULT_AGENT_IP,
    DEFAULT_IPERF3_PORT,
    TIMEOUTS,
    RETRY_CONFIG,
    RECONNECTION_CONFIG,
    TEST_THRESHOLDS,
)
from .errors import (
    ErrorCode,
    ERROR_RECOVERY,
    CoordinationError,
    CoordinationException,
    create_error,
    agent_unreachable_error,
    session_not_found_error,
    session_timeout_error,
    invalid_config_error,
)
from .protocol import (
    TestConfig,
    SessionInfo,
    CurrentMetrics,
    TestStatus,
    ClientResults,
    MetricResult,
    TestResults,
    FinalResults,
)

__all__ = [
    # Constants
    "SessionState",
    "ConnectionState",
    "TestDirection",
    "TestType",
    "DEFAULT_AGENT_URL",
    "DEFAULT_AGENT_IP",
    "DEFAULT_IPERF3_PORT",
    "TIMEOUTS",
    "RETRY_CONFIG",
    "RECONNECTION_CONFIG",
    "TEST_THRESHOLDS",
    # Errors
    "ErrorCode",
    "ERROR_RECOVERY",
    "CoordinationError",
    "CoordinationException",
    "create_error",
    "agent_unreachable_error",
    "session_not_found_error",
    "session_timeout_error",
    "invalid_config_error",
    # Protocol
    "TestConfig",
    "SessionInfo",
    "CurrentMetrics",
    "TestStatus",
    "ClientResults",
    "MetricResult",
    "TestResults",
    "FinalResults",
]
