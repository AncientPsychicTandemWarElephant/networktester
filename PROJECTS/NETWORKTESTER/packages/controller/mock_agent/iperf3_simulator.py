"""iperf3 result simulation for testing."""

import random
import time
from datetime import datetime
from typing import Dict, Any, Optional

from .config import MockAgentConfig


def generate_iperf3_result(
    config: Optional[MockAgentConfig] = None,
    duration_seconds: int = 10,
    parallel_streams: int = 1,
    protocol: str = "tcp",
) -> Dict[str, Any]:
    """Generate realistic iperf3 JSON output.

    Args:
        config: Mock configuration for throughput/jitter parameters
        duration_seconds: Test duration in seconds
        parallel_streams: Number of parallel streams
        protocol: Protocol type ("tcp" or "udp")

    Returns:
        Dictionary matching iperf3 JSON output format
    """
    if config is None:
        config = MockAgentConfig()

    # Calculate throughput with variance
    throughput_bps = (
        config.base_throughput_mbps
        + random.randint(-config.throughput_variance_mbps, config.throughput_variance_mbps)
    ) * 1_000_000

    # Generate interval data
    intervals = []
    for i in range(duration_seconds):
        # Add some realistic variance to each interval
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

    # Build result structure
    result: Dict[str, Any] = {
        "start": {
            "test_start": {
                "protocol": protocol.upper(),
                "num_streams": parallel_streams,
                "blksize": 131072,
                "duration": duration_seconds,
            },
            "timestamp": {
                "time": datetime.utcnow().isoformat() + "Z",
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
        packets_sent = duration_seconds * 100  # Approximate packets
        lost_packets = int(packets_sent * config.packet_loss_percent / 100)
        result["end"]["sum"] = {
            "jitter_ms": config.jitter_ms + random.random() * 0.5,
            "lost_packets": lost_packets,
            "packets": packets_sent,
            "lost_percent": config.packet_loss_percent,
        }

    return result


def generate_iperf3_error(error_type: str = "connection_refused") -> Dict[str, str]:
    """Generate iperf3 error output.

    Args:
        error_type: Type of error to simulate

    Returns:
        Dictionary with error message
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
        "busy": {
            "error": "error - the server is busy running a test. try again later"
        },
    }
    return errors.get(error_type, errors["connection_refused"])


def generate_multi_stream_result(
    config: Optional[MockAgentConfig] = None,
    duration_seconds: int = 10,
    num_streams: int = 3,
    protocol: str = "tcp",
) -> Dict[str, Any]:
    """Generate iperf3 result for multi-stream testing.

    Args:
        config: Mock configuration
        duration_seconds: Test duration
        num_streams: Number of parallel streams
        protocol: Protocol type

    Returns:
        Dictionary with multi-stream iperf3 result
    """
    if config is None:
        config = MockAgentConfig()

    # Per-stream throughput is divided
    stream_throughput_mbps = config.base_throughput_mbps // num_streams

    streams = []
    for stream_id in range(num_streams):
        stream_bps = (
            stream_throughput_mbps
            + random.randint(-10, 10)
        ) * 1_000_000

        streams.append({
            "socket": stream_id + 5,
            "start": 0,
            "end": float(duration_seconds),
            "seconds": float(duration_seconds),
            "bytes": int(stream_bps * duration_seconds / 8),
            "bits_per_second": stream_bps,
            "retransmits": random.randint(0, 10) if protocol == "tcp" else 0,
        })

    total_bps = sum(s["bits_per_second"] for s in streams)

    result = generate_iperf3_result(config, duration_seconds, num_streams, protocol)
    result["end"]["streams"] = streams
    result["end"]["sum_sent"]["bits_per_second"] = total_bps
    result["end"]["sum_received"]["bits_per_second"] = total_bps * 0.99

    return result
