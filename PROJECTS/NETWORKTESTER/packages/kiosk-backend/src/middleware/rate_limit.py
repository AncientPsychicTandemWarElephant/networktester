"""Rate limiting middleware."""

import time

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse

from ..models.errors import create_error_response, RATE_LIMIT_EXCEEDED


# Create limiter with IP-based key function
limiter = Limiter(key_func=get_remote_address)


async def rate_limit_exceeded_handler(
    request: Request,
    exc: RateLimitExceeded,
) -> JSONResponse:
    """Handle rate limit exceeded errors.

    Args:
        request: HTTP request
        exc: Rate limit exception

    Returns:
        JSONResponse: Error response with retry info and CORS headers
    """
    # Parse retry-after from the exception
    retry_after = 60  # Default fallback

    # Calculate reset timestamp (current time + retry_after)
    reset_timestamp = int(time.time()) + retry_after

    error = create_error_response(
        RATE_LIMIT_EXCEEDED,
        "Rate limit exceeded. Please try again later.",
        {"limit": str(exc.detail)},
        retry_after,
    )

    # SOW-080 REQ-A3: Include CORS headers in rate limit error response
    return JSONResponse(
        status_code=429,
        content=error.model_dump(),
        headers={
            "X-RateLimit-Limit": str(exc.detail),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(reset_timestamp),
            "Retry-After": str(retry_after),
            # CORS headers
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        },
    )
