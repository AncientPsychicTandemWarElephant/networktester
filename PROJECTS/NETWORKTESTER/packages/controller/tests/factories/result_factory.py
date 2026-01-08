"""Factory for generating mock test result data."""

import random
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PortTestResult:
    """Result for a single port test.

    Attributes:
        port_name: Name of the port (tether, port1-5)
        link_up: Whether link is established
        speed_gbps: Link speed in Gbps
        throughput_mbps: Measured throughput in Mbps
        passed: Whether test passed
        failure_reason: Reason for failure if applicable
    """
    port_name: str
    link_up: bool
    speed_gbps: float
    throughput_mbps: float
    passed: bool
    failure_reason: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "port_name": self.port_name,
            "link_up": self.link_up,
            "speed_gbps": self.speed_gbps,
            "throughput_mbps": self.throughput_mbps,
            "passed": self.passed,
            "failure_reason": self.failure_reason,
        }


class TestResultFactory:
    """Generate test result data for various scenarios.

    Provides preset scenarios for production tests with different
    pass/fail conditions.
    """

    # Standard Brix module ports
    PORTS = ["tether", "port1", "port2", "port3", "port4", "port5"]

    # Throughput threshold for pass/fail
    THROUGHPUT_THRESHOLD_MBPS = 900

    @classmethod
    def all_pass(cls) -> List[PortTestResult]:
        """Generate all ports passing.

        Returns:
            List of PortTestResult with all ports passing
        """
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
    def one_fail_link(cls) -> List[PortTestResult]:
        """Generate one port with link down.

        Returns:
            List of PortTestResult with one link failure
        """
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)  # Not tether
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
    def one_fail_throughput(cls) -> List[PortTestResult]:
        """Generate one port with low throughput.

        Returns:
            List of PortTestResult with one throughput failure
        """
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)
        low_throughput = round(random.uniform(700, 850), 1)
        results[fail_idx] = PortTestResult(
            port_name=results[fail_idx].port_name,
            link_up=True,
            speed_gbps=1.0,
            throughput_mbps=low_throughput,
            passed=False,
            failure_reason=f"Throughput {low_throughput} Mbps below threshold {cls.THROUGHPUT_THRESHOLD_MBPS} Mbps",
        )
        return results

    @classmethod
    def tether_fail(cls) -> List[PortTestResult]:
        """Generate tether port failure (critical).

        Returns:
            List of PortTestResult with tether failed
        """
        results = cls.all_pass()
        results[0] = PortTestResult(
            port_name="tether",
            link_up=False,
            speed_gbps=0,
            throughput_mbps=0,
            passed=False,
            failure_reason="Tether link down - check fiber connection",
        )
        return results

    @classmethod
    def multiple_fail(cls, fail_count: int = 3) -> List[PortTestResult]:
        """Generate multiple ports failing.

        Args:
            fail_count: Number of ports to fail

        Returns:
            List of PortTestResult with multiple failures
        """
        results = cls.all_pass()
        fail_count = min(fail_count, len(results))
        fail_indices = random.sample(range(len(results)), fail_count)

        for i in fail_indices:
            if random.random() < 0.5:
                # Link down
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=False,
                    speed_gbps=0,
                    throughput_mbps=0,
                    passed=False,
                    failure_reason="Link down",
                )
            else:
                # Speed/throughput degraded
                low_throughput = round(random.uniform(50, 200), 1)
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=True,
                    speed_gbps=0.1,
                    throughput_mbps=low_throughput,
                    passed=False,
                    failure_reason="Speed/throughput degraded",
                )

        return results

    @classmethod
    def in_progress(cls, completed_count: int = 2) -> List[PortTestResult]:
        """Generate partial results (test in progress).

        Args:
            completed_count: Number of ports already tested

        Returns:
            List of PortTestResult with some pending
        """
        results = []
        for i, port in enumerate(cls.PORTS):
            if i < completed_count:
                results.append(PortTestResult(
                    port_name=port,
                    link_up=True,
                    speed_gbps=1.0,
                    throughput_mbps=round(random.uniform(935, 950), 1),
                    passed=True,
                    failure_reason=None,
                ))
            else:
                results.append(PortTestResult(
                    port_name=port,
                    link_up=False,
                    speed_gbps=0,
                    throughput_mbps=0,
                    passed=False,
                    failure_reason="Pending",
                ))
        return results

    @classmethod
    def all_fail(cls) -> List[PortTestResult]:
        """Generate all ports failing.

        Returns:
            List of PortTestResult with all ports failed
        """
        return [
            PortTestResult(
                port_name=port,
                link_up=False,
                speed_gbps=0,
                throughput_mbps=0,
                passed=False,
                failure_reason="Link down",
            )
            for port in cls.PORTS
        ]
