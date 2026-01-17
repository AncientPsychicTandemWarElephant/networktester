"""Middleware package."""

from .rate_limit import limiter, rate_limit_exceeded_handler
from .error_handler import global_exception_handler, CORS_HEADERS
from .body_size_limit import BodySizeLimitMiddleware, MAX_REQUEST_BODY_SIZE

__all__ = [
    "limiter",
    "rate_limit_exceeded_handler",
    "global_exception_handler",
    "BodySizeLimitMiddleware",
    "MAX_REQUEST_BODY_SIZE",
    # SOW-080 REQ-A5: Export CORS_HEADERS for consistent error handling
    "CORS_HEADERS",
]
