"""Configuration for Mock Agent API behavior."""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class MockAgentConfig:
    """Configuration for Mock Agent API behavior.

    Attributes:
        base_latency_ms: Base response latency in milliseconds
        latency_variance_ms: Random variance added to latency
        failure_rate: Probability of request failure (0.0 to 1.0)
        timeout_rate: Probability of timeout (0.0 to 1.0)
        scenario: Preset scenario name
        base_throughput_mbps: Base iperf3 throughput in Mbps
        throughput_variance_mbps: Random variance for throughput
        jitter_ms: UDP jitter in milliseconds
        packet_loss_percent: UDP packet loss percentage
    """

    # Response timing
    base_latency_ms: int = 10
    latency_variance_ms: int = 5

    # Failure injection
    failure_rate: float = 0.0  # 0.0 to 1.0
    timeout_rate: float = 0.0

    # Scenario preset name
    scenario: str = "happy_path"

    # iperf3 simulation parameters
    base_throughput_mbps: int = 940
    throughput_variance_mbps: int = 20
    jitter_ms: float = 0.5
    packet_loss_percent: float = 0.0


# Preset scenarios for different test conditions
SCENARIOS: Dict[str, MockAgentConfig] = {
    "happy_path": MockAgentConfig(
        scenario="happy_path",
        base_throughput_mbps=940,
        throughput_variance_mbps=20,
        packet_loss_percent=0.0,
        jitter_ms=0.5,
        failure_rate=0.0,
    ),
    "degraded": MockAgentConfig(
        scenario="degraded",
        base_throughput_mbps=750,
        throughput_variance_mbps=50,
        jitter_ms=2.5,
        packet_loss_percent=0.5,
        failure_rate=0.1,
    ),
    "failing": MockAgentConfig(
        scenario="failing",
        base_throughput_mbps=400,
        throughput_variance_mbps=100,
        jitter_ms=10.0,
        packet_loss_percent=5.0,
        failure_rate=0.3,
    ),
    "offline": MockAgentConfig(
        scenario="offline",
        failure_rate=1.0,
        timeout_rate=1.0,
    ),
}


def get_scenario(name: str) -> MockAgentConfig:
    """Get a scenario configuration by name.

    Args:
        name: Scenario name (happy_path, degraded, failing, offline)

    Returns:
        MockAgentConfig for the specified scenario

    Raises:
        KeyError: If scenario name is not found
    """
    if name not in SCENARIOS:
        raise KeyError(f"Unknown scenario: {name}. Available: {list(SCENARIOS.keys())}")
    return SCENARIOS[name]
