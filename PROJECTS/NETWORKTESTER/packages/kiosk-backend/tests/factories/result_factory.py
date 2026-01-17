"""Test result data factory for testing."""

import random
from dataclasses import dataclass
from typing import Optional


@dataclass
class PortTestResult:
    """Port test result for testing."""

    port_name: str
    link_up: bool
    speed_gbps: float
    throughput_mbps: float
    passed: bool
    failure_reason: Optional[str]


class TestResultFactory:
    """Generate test result data."""

    PORTS = ["tether", "port1", "port2", "port3", "port4", "port5"]

    @classmethod
    def all_pass(cls) -> list[PortTestResult]:
        """All ports passing."""
        return [
            PortTestResult(
                port_name=port,
                link_up=True,
                speed_gbps=1.0,
                throughput_mbps=round(random.uniform(935, 950), 1),
                passed=True,
                failure_reason=None,
            )
            for port in cls.PORTS
        ]

    @classmethod
    def one_fail_link(cls) -> list[PortTestResult]:
        """One port with link down."""
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)
        results[fail_idx] = PortTestResult(
            port_name=results[fail_idx].port_name,
            link_up=False,
            speed_gbps=0,
            throughput_mbps=0,
            passed=False,
            failure_reason="Link down",
        )
        return results

    @classmethod
    def one_fail_throughput(cls) -> list[PortTestResult]:
        """One port with low throughput."""
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)
        results[fail_idx] = PortTestResult(
            port_name=results[fail_idx].port_name,
            link_up=True,
            speed_gbps=1.0,
            throughput_mbps=round(random.uniform(700, 850), 1),
            passed=False,
            failure_reason="Throughput below threshold",
        )
        return results

    @classmethod
    def multiple_fail(cls, fail_count: int = 3) -> list[PortTestResult]:
        """Multiple ports failing."""
        results = cls.all_pass()
        fail_indices = random.sample(range(len(results)), min(fail_count, len(results)))
        for i in fail_indices:
            if random.random() < 0.5:
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=False,
                    speed_gbps=0,
                    throughput_mbps=0,
                    passed=False,
                    failure_reason="Link down",
                )
            else:
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=True,
                    speed_gbps=0.1,
                    throughput_mbps=round(random.uniform(50, 200), 1),
                    passed=False,
                    failure_reason="Speed/throughput degraded",
                )
        return results
