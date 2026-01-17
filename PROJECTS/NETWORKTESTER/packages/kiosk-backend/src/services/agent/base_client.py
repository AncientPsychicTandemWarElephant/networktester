"""
SOW-102: Base agent client class.
SOW-106 R8: Agent reconnection with retry.

Provides shared HTTP client functionality for all domain clients.
"""

import asyncio
import logging
from abc import ABC
from typing import Optional, Any, TypeVar, Callable
import httpx
import os

logger = logging.getLogger(__name__)


class AgentClientError(Exception):
    """Exception raised for agent client errors."""
    pass


def get_agent_url() -> str:
    """Get agent URL from environment or default."""
    return os.environ.get("AGENT_URL", "http://10.42.0.51:8080")


# =============================================================================
# SOW-106 R8: Retry with exponential backoff
# =============================================================================

T = TypeVar('T')


async def retry_with_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    on_retry: Optional[Callable[[int, Exception], None]] = None,
    retryable_exceptions: tuple = (httpx.RequestError, httpx.HTTPStatusError),
) -> T:
    """
    Retry a function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay between retries
        on_retry: Callback for retry events (retry_num, exception)
        retryable_exceptions: Tuple of exception types to retry on

    Returns:
        Result of successful function call

    Raises:
        Last exception if all retries fail
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except retryable_exceptions as e:
            last_exception = e

            if attempt == max_retries:
                break

            delay = min(base_delay * (2 ** attempt), max_delay)
            logger.warning(
                f"Attempt {attempt + 1}/{max_retries + 1} failed: {e}. "
                f"Retrying in {delay:.1f}s..."
            )

            if on_retry:
                on_retry(attempt + 1, e)

            await asyncio.sleep(delay)

    raise last_exception


class BaseAgentClient(ABC):
    """Base class for agent client implementations."""

    def __init__(self, base_url: Optional[str] = None):
        self._base_url = base_url or get_agent_url()
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=10.0,
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any
    ) -> httpx.Response:
        """Make HTTP request with error handling."""
        client = await self._get_client()
        try:
            response = await client.request(method, path, **kwargs)
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            raise AgentClientError(
                f"HTTP {e.response.status_code}: {path}"
            ) from e
        except httpx.RequestError as e:
            raise AgentClientError(f"Request failed: {path}") from e

    async def _get(self, path: str, **kwargs: Any) -> httpx.Response:
        """Convenience method for GET requests."""
        return await self._request("GET", path, **kwargs)

    async def _post(self, path: str, **kwargs: Any) -> httpx.Response:
        """Convenience method for POST requests."""
        return await self._request("POST", path, **kwargs)

    # =========================================================================
    # SOW-106 R8: Request with retry for agent reconnection
    # =========================================================================

    async def _request_with_retry(
        self,
        method: str,
        path: str,
        max_retries: int = 3,
        on_retry: Optional[Callable[[int, Exception], None]] = None,
        **kwargs: Any
    ) -> httpx.Response:
        """Make HTTP request with automatic retry on connection errors.

        Use this for critical requests where transient failures should be retried.

        Args:
            method: HTTP method
            path: Request path
            max_retries: Maximum retry attempts (default: 3)
            on_retry: Callback for retry events
            **kwargs: Additional request arguments

        Returns:
            HTTP response

        Raises:
            AgentClientError: If all retries fail
        """
        async def make_request():
            return await self._request(method, path, **kwargs)

        try:
            return await retry_with_backoff(
                make_request,
                max_retries=max_retries,
                on_retry=on_retry,
                retryable_exceptions=(httpx.RequestError,),
            )
        except Exception as e:
            raise AgentClientError(f"Request failed after {max_retries + 1} attempts: {path}") from e

    async def _get_with_retry(
        self,
        path: str,
        max_retries: int = 3,
        **kwargs: Any
    ) -> httpx.Response:
        """GET request with retry."""
        return await self._request_with_retry("GET", path, max_retries=max_retries, **kwargs)

    async def _post_with_retry(
        self,
        path: str,
        max_retries: int = 3,
        **kwargs: Any
    ) -> httpx.Response:
        """POST request with retry."""
        return await self._request_with_retry("POST", path, max_retries=max_retries, **kwargs)

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
