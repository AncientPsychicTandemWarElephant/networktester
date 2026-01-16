"""
SOW-102: Base agent client class.

Provides shared HTTP client functionality for all domain clients.
"""

from abc import ABC
from typing import Optional, Any
import httpx
import os


class AgentClientError(Exception):
    """Exception raised for agent client errors."""
    pass


def get_agent_url() -> str:
    """Get agent URL from environment or default."""
    return os.environ.get("AGENT_URL", "http://10.42.0.51:8080")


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

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
