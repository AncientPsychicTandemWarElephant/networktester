"""Error definitions for test coordination."""

from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum


class ErrorCode(str, Enum):
    """Standard error codes."""

    AGENT_UNREACHABLE = "AGENT_UNREACHABLE"
    IPERF3_NOT_RUNNING = "IPERF3_NOT_RUNNING"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    SESSION_TIMEOUT = "SESSION_TIMEOUT"
    CLIENT_DISCONNECT = "CLIENT_DISCONNECT"
    INVALID_CONFIG = "INVALID_CONFIG"
    TEST_FAILED = "TEST_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# Error recovery actions
ERROR_RECOVERY = {
    ErrorCode.AGENT_UNREACHABLE: "Check network connectivity and retry",
    ErrorCode.IPERF3_NOT_RUNNING: "Auto-start iperf3 server",
    ErrorCode.SESSION_NOT_FOUND: "Create new session",
    ErrorCode.SESSION_TIMEOUT: "Auto-retry or fail",
    ErrorCode.CLIENT_DISCONNECT: "Auto-retry",
    ErrorCode.INVALID_CONFIG: "Fix configuration and retry",
    ErrorCode.TEST_FAILED: "Review results and retry",
    ErrorCode.INTERNAL_ERROR: "Contact support",
}


@dataclass
class CoordinationError:
    """Standard error response structure."""

    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    retry_after_seconds: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to API response format."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
                "retry_after_seconds": self.retry_after_seconds,
            }
        }


class CoordinationException(Exception):
    """Exception for coordination errors."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        details: Optional[dict[str, Any]] = None,
        retry_after_seconds: Optional[int] = None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.retry_after_seconds = retry_after_seconds

    def to_error(self) -> CoordinationError:
        """Convert to CoordinationError."""
        return CoordinationError(
            code=self.code.value,
            message=self.message,
            details=self.details,
            retry_after_seconds=self.retry_after_seconds,
        )


def create_error(
    code: ErrorCode,
    message: str,
    details: Optional[dict[str, Any]] = None,
    retry_after_seconds: Optional[int] = None,
) -> CoordinationError:
    """Create a standard error response."""
    return CoordinationError(
        code=code.value,
        message=message,
        details=details or {},
        retry_after_seconds=retry_after_seconds,
    )


def agent_unreachable_error(
    agent_ip: str,
    last_seen: Optional[str] = None,
    attempts: int = 3,
    timeout_ms: int = 5000,
) -> CoordinationError:
    """Create an agent unreachable error."""
    return create_error(
        code=ErrorCode.AGENT_UNREACHABLE,
        message=f"Could not connect to Agent Pi at {agent_ip}",
        details={
            "agent_ip": agent_ip,
            "last_seen": last_seen,
            "attempts": attempts,
            "timeout_ms": timeout_ms,
        },
        retry_after_seconds=10,
    )


def session_not_found_error(session_id: str) -> CoordinationError:
    """Create a session not found error."""
    return create_error(
        code=ErrorCode.SESSION_NOT_FOUND,
        message=f"Session {session_id} not found",
        details={"session_id": session_id},
    )


def session_timeout_error(
    session_id: str,
    timeout_seconds: int,
) -> CoordinationError:
    """Create a session timeout error."""
    return create_error(
        code=ErrorCode.SESSION_TIMEOUT,
        message=f"Session {session_id} timed out after {timeout_seconds}s",
        details={
            "session_id": session_id,
            "timeout_seconds": timeout_seconds,
        },
        retry_after_seconds=5,
    )


def invalid_config_error(field: str, message: str) -> CoordinationError:
    """Create an invalid config error."""
    return create_error(
        code=ErrorCode.INVALID_CONFIG,
        message=f"Invalid configuration: {message}",
        details={"field": field},
    )
