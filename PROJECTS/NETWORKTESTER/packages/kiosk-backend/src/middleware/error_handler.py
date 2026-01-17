"""Global error handling middleware."""

import logging
from fastapi import Request
from fastapi.responses import JSONResponse

from ..models.errors import create_error_response, INTERNAL_ERROR

logger = logging.getLogger(__name__)

# SOW-080 REQ-A2: CORS headers for error responses
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}


async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle uncaught exceptions globally.

    Args:
        request: HTTP request
        exc: Exception that was raised

    Returns:
        JSONResponse: Error response with CORS headers
    """
    logger.exception(f"Unhandled exception: {exc}")

    error = create_error_response(
        INTERNAL_ERROR,
        "An internal error occurred. Please try again later.",
        {"path": str(request.url.path)},
    )

    # SOW-080 REQ-A2: Include CORS headers in error response
    return JSONResponse(
        status_code=500,
        content=error.model_dump(),
        headers=CORS_HEADERS,
    )
