"""Mock Agent API for testing."""

from .config import MockAgentConfig, SCENARIOS
from .iperf3_simulator import generate_iperf3_result, generate_iperf3_error

__all__ = [
    "MockAgentConfig",
    "SCENARIOS",
    "generate_iperf3_result",
    "generate_iperf3_error",
]
