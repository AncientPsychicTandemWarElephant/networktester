"""Configuration module for network tester.

SOW-094: Centralized configuration with environment variable support.
"""

from .loader import (
    get_agent_ip,
    get_agent_port,
    get_agent_url,
    get_controller_ip,
    NetworkConfig,
    AgentConfig,
    load_network_config,
)

__all__ = [
    "get_agent_ip",
    "get_agent_port",
    "get_agent_url",
    "get_controller_ip",
    "NetworkConfig",
    "AgentConfig",
    "load_network_config",
]
