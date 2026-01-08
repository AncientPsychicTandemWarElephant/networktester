"""Mock Agent API for testing without physical hardware."""

from .config import MockAgentConfig, SCENARIOS
from .app import app, configure_mock
from .iperf3_simulator import generate_iperf3_result, generate_iperf3_error

__all__ = [
    "MockAgentConfig",
    "SCENARIOS",
    "app",
    "configure_mock",
    "generate_iperf3_result",
    "generate_iperf3_error",
]
