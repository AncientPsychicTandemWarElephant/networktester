"""Error codes and response models for Agent API."""

from typing import Optional, Dict, Any
from pydantic import BaseModel


# Error codes
PORT_IN_USE = "PORT_IN_USE"
SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
IPERF3_NOT_INSTALLED = "IPERF3_NOT_INSTALLED"
TEST_TIMEOUT = "TEST_TIMEOUT"
VALIDATION_ERROR = "VALIDATION_ERROR"
CONNECTION_REFUSED = "CONNECTION_REFUSED"
BIND_FAILED = "BIND_FAILED"
INTERRUPTED = "INTERRUPTED"
INTERNAL_ERROR = "INTERNAL_ERROR"


class ErrorDetail(BaseModel):
    """Standard error detail structure."""

    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    retry_after_seconds: Optional[int] = None


class ErrorResponse(BaseModel):
    """Standard error response wrapper."""

    error: ErrorDetail


def create_error_response(
    code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
    retry_after_seconds: Optional[int] = None,
) -> ErrorResponse:
    """Create a standard error response.

    Args:
        code: Error code string
        message: Human-readable error message
        details: Optional additional details
        retry_after_seconds: Optional retry delay hint

    Returns:
        ErrorResponse: Formatted error response
    """
    return ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            retry_after_seconds=retry_after_seconds,
        )
    )


# Common error patterns from iperf3 output
ERROR_PATTERNS = {
    "unable to connect": CONNECTION_REFUSED,
    "Connection refused": CONNECTION_REFUSED,
    "timed out": TEST_TIMEOUT,
    "Address already in use": PORT_IN_USE,
    "unable to bind": BIND_FAILED,
    "test timed out": TEST_TIMEOUT,
    "interrupt": INTERRUPTED,
}


def detect_error_type(error_message: str) -> str:
    """Detect error type from iperf3 error message.

    Args:
        error_message: Error string from iperf3

    Returns:
        str: Detected error code
    """
    lower_msg = error_message.lower()
    for pattern, code in ERROR_PATTERNS.items():
        if pattern.lower() in lower_msg:
            return code
    return INTERNAL_ERROR
