"""Global error handling middleware."""

import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from ..models.errors import create_error_response, INTERNAL_ERROR, VALIDATION_ERROR

logger = logging.getLogger(__name__)


def setup_error_handlers(app: FastAPI):
    """Configure global error handlers for the FastAPI app.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions with standard error format."""
        # If detail is already a dict (from our error responses), use it
        if isinstance(exc.detail, dict):
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.detail,
            )

        # Otherwise, wrap in standard format
        error = create_error_response(
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=error.model_dump(),
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request: Request, exc: ValidationError):
        """Handle Pydantic validation errors."""
        errors = exc.errors()
        error = create_error_response(
            code=VALIDATION_ERROR,
            message="Request validation failed",
            details={"errors": errors},
        )
        return JSONResponse(
            status_code=422,
            content=error.model_dump(),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions."""
        logger.exception(f"Unhandled exception: {exc}")

        error = create_error_response(
            code=INTERNAL_ERROR,
            message="An internal server error occurred",
        )
        return JSONResponse(
            status_code=500,
            content=error.model_dump(),
        )

    logger.info("Error handlers configured")
