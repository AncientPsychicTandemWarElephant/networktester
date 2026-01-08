"""Error codes and response models."""

from typing import Optional, Any
from pydantic import BaseModel


# Error codes
AGENT_UNREACHABLE = "AGENT_UNREACHABLE"
TEST_ALREADY_RUNNING = "TEST_ALREADY_RUNNING"
TEST_NOT_FOUND = "TEST_NOT_FOUND"
INVALID_PORT = "INVALID_PORT"
IPERF3_FAILED = "IPERF3_FAILED"
CONFIG_ERROR = "CONFIG_ERROR"
RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
VALIDATION_ERROR = "VALIDATION_ERROR"
INTERNAL_ERROR = "INTERNAL_ERROR"


class ErrorDetail(BaseModel):
    """Error detail model."""

    code: str
    message: str
    details: Optional[dict[str, Any]] = None
    retry_after_seconds: Optional[int] = None


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: ErrorDetail


def create_error_response(
    code: str,
    message: str,
    details: Optional[dict[str, Any]] = None,
    retry_after_seconds: Optional[int] = None,
) -> ErrorResponse:
    """Create a standard error response.

    Args:
        code: Error code constant
        message: Human-readable error message
        details: Optional additional details
        retry_after_seconds: Optional retry hint

    Returns:
        ErrorResponse: Standard error response object
    """
    return ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            retry_after_seconds=retry_after_seconds,
        )
    )
