"""iperf3 execution with namespace support."""

import asyncio
import json
import logging
import shutil
from typing import Optional, Any

from .config import InterfaceConfig, load_config

logger = logging.getLogger(__name__)


class Iperf3Error(Exception):
    """Raised when iperf3 execution fails."""

    pass


def is_iperf3_installed() -> bool:
    """Check if iperf3 is installed.

    Returns:
        bool: True if iperf3 is available
    """
    return shutil.which("iperf3") is not None


def get_iperf3_path() -> str:
    """Get path to iperf3 binary.

    Returns:
        str: Path to iperf3

    Raises:
        Iperf3Error: If iperf3 not installed
    """
    path = shutil.which("iperf3")
    if path is None:
        raise Iperf3Error("iperf3 is not installed")
    return path


async def run_iperf3_in_namespace(
    namespace: Optional[str],
    target_ip: str,
    port: int = 5201,
    duration: int = 10,
    bind_ip: Optional[str] = None,
    udp: bool = False,
    bandwidth: Optional[str] = None,
    parallel: int = 1,
    reverse: bool = False,
) -> dict[str, Any]:
    """Run iperf3 client in a specific network namespace.

    Args:
        namespace: Network namespace (None for root namespace)
        target_ip: iperf3 server IP address
        port: iperf3 server port
        duration: Test duration in seconds
        bind_ip: Source IP to bind to
        udp: Use UDP instead of TCP
        bandwidth: Target bandwidth (e.g., "1G", "500M")
        parallel: Number of parallel streams
        reverse: Run in reverse mode (download)

    Returns:
        dict: Parsed iperf3 results

    Raises:
        Iperf3Error: If test fails
    """
    iperf3_path = get_iperf3_path()

    # Build iperf3 command
    cmd = [
        iperf3_path,
        "-c", target_ip,
        "-p", str(port),
        "-t", str(duration),
        "-J",  # JSON output
    ]

    if bind_ip:
        cmd.extend(["-B", bind_ip])

    if udp:
        cmd.append("-u")
        if bandwidth:
            cmd.extend(["-b", bandwidth])

    if parallel > 1:
        cmd.extend(["-P", str(parallel)])

    if reverse:
        cmd.append("-R")

    # Wrap in namespace execution if specified
    if namespace:
        cmd = ["ip", "netns", "exec", namespace] + cmd

    logger.info(f"Running iperf3: {' '.join(cmd)}")

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown error"
            raise Iperf3Error(f"iperf3 failed: {error_msg}")

        result = json.loads(stdout.decode())

        # Check for iperf3 error in JSON
        if "error" in result:
            raise Iperf3Error(result["error"])

        return result

    except json.JSONDecodeError as e:
        raise Iperf3Error(f"Failed to parse iperf3 output: {e}")
    except asyncio.TimeoutError:
        raise Iperf3Error("iperf3 timed out")
    except Exception as e:
        if isinstance(e, Iperf3Error):
            raise
        raise Iperf3Error(f"iperf3 execution failed: {e}")


async def run_multi_port_test(
    ports: list[str],
    config: Optional[InterfaceConfig] = None,
    agent_ip: Optional[str] = None,
    duration: int = 10,
    udp: bool = False,
    bandwidth: Optional[str] = None,
) -> dict[str, dict[str, Any]]:
    """Run iperf3 tests on multiple ports concurrently.

    Args:
        ports: List of logical port names (e.g., ["tether", "port1", "port2"])
        config: Interface configuration (loads default if None)
        agent_ip: Agent IP address (uses config if None)
        duration: Test duration per port
        udp: Use UDP instead of TCP
        bandwidth: Target bandwidth for UDP

    Returns:
        dict: Results keyed by port name
    """
    if config is None:
        config = load_config()

    if agent_ip is None:
        agent_ip = config.agent_ip

    tasks = []

    for i, port in enumerate(ports):
        iface_cfg = config.get_interface_for_port(port)
        if iface_cfg is None:
            logger.warning(f"No interface configured for port {port}")
            continue

        # Each port uses a different iperf3 server port
        server_port = config.iperf3_base_port + i

        task = asyncio.create_task(
            run_iperf3_in_namespace(
                namespace=iface_cfg.namespace,
                target_ip=agent_ip,
                port=server_port,
                duration=duration,
                bind_ip=iface_cfg.ip,
                udp=udp,
                bandwidth=bandwidth,
            )
        )
        tasks.append((port, task))

    # Run all tests concurrently using asyncio.gather
    if not tasks:
        return {}

    port_names = [port for port, _ in tasks]
    task_coroutines = [task for _, task in tasks]

    # gather() runs all tasks truly concurrently
    gathered_results = await asyncio.gather(*task_coroutines, return_exceptions=True)

    # Build results dict, handling exceptions
    results = {}
    for port, result in zip(port_names, gathered_results):
        if isinstance(result, Iperf3Error):
            logger.error(f"Test failed for port {port}: {result}")
            results[port] = {"error": str(result)}
        elif isinstance(result, Exception):
            logger.exception(f"Unexpected error for port {port}: {result}")
            results[port] = {"error": str(result)}
        else:
            results[port] = result

    return results


def parse_tcp_result(json_output: dict[str, Any]) -> dict[str, Any]:
    """Parse TCP iperf3 JSON output to extract key metrics.

    Args:
        json_output: Raw iperf3 JSON output

    Returns:
        dict: Parsed metrics

    Raises:
        Iperf3Error: If required data is missing
    """
    if "error" in json_output:
        raise Iperf3Error(json_output["error"])

    if "end" not in json_output:
        raise Iperf3Error("Missing 'end' section in iperf3 output")

    end = json_output["end"]

    # Get throughput from received (more accurate)
    if "sum_received" in end:
        throughput_bps = end["sum_received"]["bits_per_second"]
        duration = end["sum_received"].get("seconds", 0)
    elif "sum_sent" in end:
        throughput_bps = end["sum_sent"]["bits_per_second"]
        duration = end["sum_sent"].get("seconds", 0)
    else:
        raise Iperf3Error("Missing throughput data")

    retransmits = end.get("sum_sent", {}).get("retransmits", 0)

    return {
        "throughput_bps": int(throughput_bps),
        "throughput_mbps": throughput_bps / 1_000_000,
        "retransmits": retransmits,
        "duration_seconds": duration,
    }


def parse_udp_result(json_output: dict[str, Any]) -> dict[str, Any]:
    """Parse UDP iperf3 JSON output to extract key metrics.

    Args:
        json_output: Raw iperf3 JSON output

    Returns:
        dict: Parsed metrics

    Raises:
        Iperf3Error: If required data is missing
    """
    if "error" in json_output:
        raise Iperf3Error(json_output["error"])

    if "end" not in json_output:
        raise Iperf3Error("Missing 'end' section in iperf3 output")

    end = json_output["end"]

    if "sum" not in end:
        raise Iperf3Error("Missing 'sum' section for UDP result")

    udp_sum = end["sum"]

    total_packets = udp_sum.get("packets", 0)
    lost_packets = udp_sum.get("lost_packets", 0)
    loss_percent = (lost_packets / total_packets * 100) if total_packets > 0 else 0.0

    return {
        "throughput_bps": int(udp_sum.get("bits_per_second", 0)),
        "throughput_mbps": udp_sum.get("bits_per_second", 0) / 1_000_000,
        "jitter_ms": udp_sum.get("jitter_ms", 0),
        "lost_packets": lost_packets,
        "total_packets": total_packets,
        "loss_percent": loss_percent,
        "duration_seconds": udp_sum.get("seconds", 0),
    }
