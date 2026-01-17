"""Configuration for Mock Agent API behavior."""

from dataclasses import dataclass, field


@dataclass
class MockAgentConfig:
    """Configuration for Mock Agent API behavior."""

    # Response timing
    base_latency_ms: int = 10
    latency_variance_ms: int = 5

    # Failure injection
    failure_rate: float = 0.0  # 0.0 to 1.0
    timeout_rate: float = 0.0

    # Scenario presets
    scenario: str = "happy_path"

    # iperf3 simulation
    base_throughput_mbps: int = 940
    throughput_variance_mbps: int = 20
    jitter_ms: float = 0.5
    packet_loss_percent: float = 0.0


SCENARIOS = {
    "happy_path": MockAgentConfig(
        base_throughput_mbps=940,
        packet_loss_percent=0.0,
        failure_rate=0.0,
    ),
    "degraded": MockAgentConfig(
        base_throughput_mbps=750,
        jitter_ms=2.5,
        packet_loss_percent=0.5,
        failure_rate=0.1,
    ),
    "failing": MockAgentConfig(
        base_throughput_mbps=400,
        jitter_ms=10.0,
        packet_loss_percent=5.0,
        failure_rate=0.3,
    ),
    "offline": MockAgentConfig(
        failure_rate=1.0,
        timeout_rate=1.0,
    ),
}


# Global config instance
_config: MockAgentConfig = MockAgentConfig()


def get_config() -> MockAgentConfig:
    """Get current mock config."""
    return _config


def set_config(config: MockAgentConfig) -> None:
    """Set mock config."""
    global _config
    _config = config


def set_scenario(scenario_name: str) -> None:
    """Set config from scenario preset."""
    if scenario_name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario_name}")
    set_config(SCENARIOS[scenario_name])
