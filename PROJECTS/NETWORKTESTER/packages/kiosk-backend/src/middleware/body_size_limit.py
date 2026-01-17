"""Request body size limit middleware.

SOW-038 § 1.1: MAX_REQUEST_BODY_SIZE = 64KB
"""

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# SOW-038 § 1.1: 64KB max request body
MAX_REQUEST_BODY_SIZE = 65536  # 64KB

# SOW-080 REQ-A4: CORS headers for error responses
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce request body size limits.

    Rejects requests with bodies larger than MAX_REQUEST_BODY_SIZE.
    """

    def __init__(self, app, max_size: int = MAX_REQUEST_BODY_SIZE):
        """Initialize middleware.

        Args:
            app: FastAPI application
            max_size: Maximum body size in bytes (default 64KB)
        """
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        """Process the request.

        Args:
            request: Incoming request
            call_next: Next middleware in chain

        Returns:
            Response
        """
        # Only check body size for methods that have bodies
        if request.method in ("POST", "PUT", "PATCH"):
            content_length = request.headers.get("content-length")

            if content_length:
                try:
                    length = int(content_length)
                    if length > self.max_size:
                        # SOW-080 REQ-A4: Include CORS headers in error response
                        return JSONResponse(
                            status_code=413,
                            content={
                                "error": {
                                    "code": "PAYLOAD_TOO_LARGE",
                                    "message": f"Request body too large. Maximum size is {self.max_size} bytes ({self.max_size // 1024}KB)",
                                    "details": {
                                        "content_length": length,
                                        "limit": self.max_size,
                                    }
                                }
                            },
                            headers=CORS_HEADERS,
                        )
                except ValueError:
                    pass  # Invalid content-length, let it through for other validation

        return await call_next(request)
