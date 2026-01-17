"""iperf3 output simulation for testing."""

import random
import time
from datetime import datetime
from typing import Optional

from .config import get_config


def generate_iperf3_result(
    duration_seconds: int = 10,
    parallel_streams: int = 1,
    protocol: str = "tcp",
    config: Optional["MockAgentConfig"] = None,
) -> dict:
    """Generate realistic iperf3 JSON output.

    Args:
        duration_seconds: Test duration
        parallel_streams: Number of parallel streams
        protocol: tcp or udp
        config: Optional config override

    Returns:
        dict: iperf3 JSON output structure
    """
    cfg = config or get_config()

    throughput_bps = (
        cfg.base_throughput_mbps
        + random.randint(-cfg.throughput_variance_mbps, cfg.throughput_variance_mbps)
    ) * 1_000_000

    # Generate interval data
    intervals = []
    for i in range(duration_seconds):
        interval_throughput = throughput_bps * (0.95 + random.random() * 0.1)
        intervals.append({
            "sum": {
                "start": float(i),
                "end": float(i + 1),
                "seconds": 1.0,
                "bytes": int(interval_throughput / 8),
                "bits_per_second": interval_throughput,
                "retransmits": random.randint(0, 5) if protocol == "tcp" else 0,
            }
        })

    result = {
        "start": {
            "test_start": {
                "protocol": protocol.upper(),
                "num_streams": parallel_streams,
                "blksize": 131072,
                "duration": duration_seconds,
            },
            "timestamp": {
                "time": datetime.utcnow().isoformat(),
                "timesecs": int(time.time()),
            },
        },
        "intervals": intervals,
        "end": {
            "sum_sent": {
                "bytes": int(throughput_bps * duration_seconds / 8),
                "bits_per_second": throughput_bps,
            },
            "sum_received": {
                "bytes": int(throughput_bps * duration_seconds / 8 * 0.99),
                "bits_per_second": throughput_bps * 0.99,
            },
        },
    }

    # Add UDP-specific fields
    if protocol == "udp":
        result["end"]["sum"] = {
            "jitter_ms": cfg.jitter_ms + random.random() * 0.5,
            "lost_packets": int(duration_seconds * 100 * cfg.packet_loss_percent / 100),
            "packets": duration_seconds * 100,
            "lost_percent": cfg.packet_loss_percent,
        }

    return result


def generate_iperf3_error(error_type: str = "connection_refused") -> dict:
    """Generate iperf3 error output.

    Args:
        error_type: Type of error to simulate

    Returns:
        dict: Error response structure
    """
    errors = {
        "connection_refused": {
            "error": "error - unable to connect to server: Connection refused"
        },
        "timeout": {
            "error": "error - test timed out waiting for server response"
        },
        "interrupted": {
            "error": "error - the test was interrupted"
        },
        "bind_failed": {
            "error": "error - unable to bind: Address already in use"
        },
    }
    return errors.get(error_type, errors["connection_refused"])
