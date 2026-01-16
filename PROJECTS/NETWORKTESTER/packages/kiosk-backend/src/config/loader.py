"""Network configuration loader with environment variable support.

SOW-094: Externalize Hardcoded Configuration

Provides centralized access to network configuration values with:
- Environment variable overrides
- YAML file loading (optional)
- Sensible defaults for development

Environment Variables:
    AGENT_IP: Override agent IP address (default: 10.42.0.51)
    AGENT_PORT: Override agent port (default: 8080)
    CONTROLLER_IP: Override controller IP address (default: 10.42.0.50)
    NETWORK_CONFIG: Path to custom YAML config file
"""

import os
import logging
from functools import lru_cache
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Default values for development
DEFAULT_AGENT_IP = "10.42.0.51"
DEFAULT_AGENT_PORT = 8080
DEFAULT_CONTROLLER_IP = "10.42.0.50"


class AgentConfig(BaseModel):
    """Agent connection configuration."""

    ip: str = Field(default=DEFAULT_AGENT_IP, description="Agent IP address")
    port: int = Field(default=DEFAULT_AGENT_PORT, description="Agent HTTP port")
    timeout_seconds: int = Field(default=5, description="Connection timeout")


class PortConfig(BaseModel):
    """Port/interface configuration."""

    interface: str = Field(..., description="Network interface name")
    ip: str = Field(..., description="IP address for this port")
    namespace: Optional[str] = Field(None, description="Network namespace")
    enabled: bool = Field(True, description="Whether port is enabled")


class ControllerConfig(BaseModel):
    """Controller configuration."""

    ip: str = Field(default=DEFAULT_CONTROLLER_IP, description="Controller IP")
    ports: dict[str, PortConfig] = Field(default_factory=dict)


class NetworkConfig(BaseModel):
    """Complete network configuration."""

    agent: AgentConfig = Field(default_factory=AgentConfig)
    controller: ControllerConfig = Field(default_factory=ControllerConfig)


def _load_from_yaml(config_path: Path) -> Optional[dict]:
    """Load configuration from YAML file.

    Args:
        config_path: Path to YAML config file

    Returns:
        dict or None if file doesn't exist or fails to parse
    """
    if not config_path.exists():
        return None

    try:
        import yaml

        with open(config_path) as f:
            data = yaml.safe_load(f)
            return data.get("network", data)
    except ImportError:
        logger.warning("PyYAML not installed, skipping YAML config loading")
        return None
    except Exception as e:
        logger.warning(f"Failed to load YAML config from {config_path}: {e}")
        return None


@lru_cache(maxsize=1)
def load_network_config() -> NetworkConfig:
    """Load network configuration.

    Priority order:
    1. Environment variables (highest priority)
    2. YAML config file (if NETWORK_CONFIG env var set or default exists)
    3. Default values (lowest priority)

    Returns:
        NetworkConfig: Complete network configuration
    """
    # Start with defaults
    agent_ip = DEFAULT_AGENT_IP
    agent_port = DEFAULT_AGENT_PORT
    controller_ip = DEFAULT_CONTROLLER_IP
    controller_ports: dict[str, PortConfig] = {}

    # Try loading from YAML
    config_path = Path(os.getenv("NETWORK_CONFIG", "config/network.yaml"))
    yaml_data = _load_from_yaml(config_path)

    if yaml_data:
        if "agent" in yaml_data:
            agent_data = yaml_data["agent"]
            agent_ip = agent_data.get("ip", agent_ip)
            agent_port = agent_data.get("port", agent_port)

        if "controller" in yaml_data:
            ctrl_data = yaml_data["controller"]
            controller_ip = ctrl_data.get("ip", controller_ip)

            if "ports" in ctrl_data:
                for port_name, port_data in ctrl_data["ports"].items():
                    controller_ports[port_name] = PortConfig(**port_data)

    # Override with environment variables (highest priority)
    agent_ip = os.getenv("AGENT_IP", agent_ip)
    agent_port = int(os.getenv("AGENT_PORT", str(agent_port)))
    controller_ip = os.getenv("CONTROLLER_IP", controller_ip)

    return NetworkConfig(
        agent=AgentConfig(ip=agent_ip, port=agent_port),
        controller=ControllerConfig(ip=controller_ip, ports=controller_ports),
    )


def get_agent_ip() -> str:
    """Get the Agent IP address.

    Can be overridden with AGENT_IP environment variable.

    Returns:
        str: Agent IP address
    """
    return load_network_config().agent.ip


def get_agent_port() -> int:
    """Get the Agent HTTP port.

    Can be overridden with AGENT_PORT environment variable.

    Returns:
        int: Agent port number
    """
    return load_network_config().agent.port


def get_agent_url() -> str:
    """Get the complete Agent base URL.

    Returns:
        str: Agent URL (e.g., http://10.42.0.51:8080)
    """
    config = load_network_config().agent
    return f"http://{config.ip}:{config.port}"


def get_controller_ip() -> str:
    """Get the Controller IP address.

    Can be overridden with CONTROLLER_IP environment variable.

    Returns:
        str: Controller IP address
    """
    return load_network_config().controller.ip


def get_port_config(port_name: str) -> Optional[PortConfig]:
    """Get configuration for a specific port.

    Args:
        port_name: Port name (e.g., "port1", "tether")

    Returns:
        PortConfig or None if not configured
    """
    return load_network_config().controller.ports.get(port_name)


def clear_config_cache() -> None:
    """Clear the cached configuration.

    Call this after changing environment variables to reload config.
    """
    load_network_config.cache_clear()
