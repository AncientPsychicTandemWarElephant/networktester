"""
SOW-102: Unified agent client facade.

Provides a single interface to all agent client functionality
while maintaining backwards compatibility.
"""

from typing import Optional
from .core_client import CoreAgentClient
from .iperf3_client import Iperf3Client
from .video_client import VideoClient
from .serial_client import SerialClient


class AgentClient:
    """Unified facade for agent client operations.

    Provides access to domain-specific clients through properties:
    - client.core: Core connectivity and health
    - client.iperf3: iperf3 server management
    - client.video: Video validation
    - client.serial: RS485 and Lidar simulation
    """

    def __init__(self, base_url: Optional[str] = None):
        self._base_url = base_url
        self._core = CoreAgentClient(base_url)
        self._iperf3 = Iperf3Client(base_url)
        self._video = VideoClient(base_url)
        self._serial = SerialClient(base_url)

    @property
    def core(self) -> CoreAgentClient:
        """Core connectivity and health operations."""
        return self._core

    @property
    def iperf3(self) -> Iperf3Client:
        """iperf3 server management operations."""
        return self._iperf3

    @property
    def video(self) -> VideoClient:
        """Video validation operations."""
        return self._video

    @property
    def serial(self) -> SerialClient:
        """RS485 and Lidar simulation operations."""
        return self._serial

    async def close(self) -> None:
        """Close all client connections."""
        await self._core.close()
        await self._iperf3.close()
        await self._video.close()
        await self._serial.close()

    # Convenience methods for backwards compatibility
    async def ping(self) -> bool:
        """Check if agent is reachable."""
        return await self._core.ping()

    async def get_health(self, use_cache: bool = True):
        """Get agent health status."""
        return await self._core.get_health(use_cache)

    async def reset(self):
        """Reset agent state."""
        return await self._core.reset()


# Singleton accessor (backwards compatible)
_client: Optional[AgentClient] = None


def get_agent_client(base_url: Optional[str] = None) -> AgentClient:
    """Get or create the global agent client instance.

    Args:
        base_url: Optional base URL for the agent. If not provided,
                  uses the default from environment or fallback.

    Returns:
        The global AgentClient instance.
    """
    global _client
    if _client is None:
        _client = AgentClient(base_url)
    return _client


async def close_agent_client() -> None:
    """Close the global agent client instance."""
    global _client
    if _client is not None:
        await _client.close()
        _client = None
