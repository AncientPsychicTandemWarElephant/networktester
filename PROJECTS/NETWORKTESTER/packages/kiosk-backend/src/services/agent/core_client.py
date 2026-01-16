"""
SOW-102: Core agent client.

Handles core connectivity, health, and system operations.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from .base_client import BaseAgentClient, AgentClientError


class CoreAgentClient(BaseAgentClient):
    """Core agent connectivity and health operations."""

    _last_health_check: Optional[datetime] = None
    _cached_health: Optional[Dict[str, Any]] = None
    HEALTH_CACHE_TTL = 5.0  # seconds

    async def ping(self) -> bool:
        """Check if agent is reachable."""
        try:
            response = await self._get("/ping")
            return response.status_code == 200
        except AgentClientError:
            return False

    async def get_health(self, use_cache: bool = True) -> Dict[str, Any]:
        """Get agent health status with optional caching."""
        now = datetime.now()

        if use_cache and self._cached_health and self._last_health_check:
            elapsed = (now - self._last_health_check).total_seconds()
            if elapsed < self.HEALTH_CACHE_TTL:
                return self._cached_health

        response = await self._get("/health")
        self._cached_health = response.json()
        self._last_health_check = now
        return self._cached_health

    async def get_system_info(self) -> Dict[str, Any]:
        """Get agent system information."""
        response = await self._get("/system/info")
        return response.json()

    async def reset(self) -> Dict[str, Any]:
        """Reset agent state."""
        response = await self._post("/reset")
        return response.json()

    async def get_status(self) -> Dict[str, Any]:
        """Get agent overall status."""
        response = await self._get("/status")
        return response.json()

    async def check_connectivity(self, target_ip: str) -> Dict[str, Any]:
        """Check connectivity to a target IP."""
        response = await self._post("/connectivity/check", json={"target": target_ip})
        return response.json()
