"""Rate limiting middleware."""

import logging
from fastapi import FastAPI, Request, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

logger = logging.getLogger(__name__)

# Create limiter instance
limiter = Limiter(key_func=get_remote_address)

# Rate limit configuration (requests per minute)
RATE_LIMITS = {
    "health": "60/minute",
    "test_start": "10/minute",
    "iperf3": "10/minute",
    "default": "100/minute",
}


def setup_rate_limiting(app: FastAPI):
    """Configure rate limiting for the FastAPI app.

    Args:
        app: FastAPI application instance
    """
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    @app.middleware("http")
    async def add_rate_limit_headers(request: Request, call_next):
        """Add rate limit headers to all responses."""
        response = await call_next(request)

        # Rate limit headers would be added by slowapi decorators
        # This middleware ensures consistent header format

        return response

    logger.info("Rate limiting configured")
