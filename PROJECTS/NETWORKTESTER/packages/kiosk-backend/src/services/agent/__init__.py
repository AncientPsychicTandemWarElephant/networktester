"""
SOW-102: Agent client package.

Provides domain-specific clients for agent operations.

Usage:
    # Option A: Use unified facade
    from services.agent import get_agent_client
    client = get_agent_client()
    await client.iperf3.start_server(port=5201)

    # Option B: Use specific domain client
    from services.agent import Iperf3Client
    iperf3 = Iperf3Client()
    await iperf3.start_server(port=5201)
"""

# Base and exceptions
from .base_client import (
    BaseAgentClient,
    AgentClientError,
    get_agent_url,
    retry_with_backoff,  # SOW-106 R8
)

# Domain clients
from .core_client import CoreAgentClient
from .iperf3_client import Iperf3Client
from .video_client import VideoClient, VideoProfile
from .serial_client import SerialClient

# Unified facade
from .client import (
    AgentClient,
    get_agent_client,
    close_agent_client,
)

__all__ = [
    # Base
    "BaseAgentClient",
    "AgentClientError",
    "get_agent_url",
    "retry_with_backoff",  # SOW-106 R8
    # Domain clients
    "CoreAgentClient",
    "Iperf3Client",
    "VideoClient",
    "VideoProfile",
    "SerialClient",
    # Unified facade
    "AgentClient",
    "get_agent_client",
    "close_agent_client",
]
