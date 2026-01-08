"""Port checking utilities for device detection."""

import asyncio
import logging
import re
import time
from typing import Optional

from .models import PortStatus, PortCheckResult

logger = logging.getLogger(__name__)


async def ping_device(ip: str, timeout_ms: int = 1000) -> tuple[bool, Optional[float]]:
    """Ping a device and return status and latency.

    Uses system ping command for reliability.

    Args:
        ip: IP address to ping
        timeout_ms: Timeout in milliseconds

    Returns:
        tuple: (success, latency_ms)
    """
    timeout_sec = max(1, timeout_ms // 1000)

    try:
        proc = await asyncio.create_subprocess_exec(
            "ping", "-c", "1", "-W", str(timeout_sec), ip,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, _ = await asyncio.wait_for(
            proc.communicate(),
            timeout=timeout_ms / 1000 + 1,
        )

        if proc.returncode != 0:
            return False, None

        # Parse latency from ping output
        output = stdout.decode()
        latency = _parse_ping_latency(output)

        return True, latency

    except asyncio.TimeoutError:
        logger.debug(f"Ping timeout for {ip}")
        return False, None
    except Exception as e:
        logger.debug(f"Ping failed for {ip}: {e}")
        return False, None


def _parse_ping_latency(output: str) -> Optional[float]:
    """Parse latency from ping output.

    Args:
        output: ping command stdout

    Returns:
        float: Latency in ms or None
    """
    # Look for "time=X.XX ms" pattern
    match = re.search(r"time[=<](\d+\.?\d*)\s*ms", output)
    if match:
        return float(match.group(1))

    # Alternative format: "rtt min/avg/max/mdev = X.XXX/Y.YYY/..."
    match = re.search(r"rtt\s+.+\s*=\s*[\d.]+/([\d.]+)/", output)
    if match:
        return float(match.group(1))

    return None


async def check_tcp_port(
    ip: str,
    port: int,
    timeout_ms: int = 1000,
) -> PortCheckResult:
    """Check if a TCP port is open.

    Args:
        ip: Target IP address
        port: Port number
        timeout_ms: Timeout in milliseconds

    Returns:
        PortCheckResult: Port check result
    """
    start = time.time()

    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port),
            timeout=timeout_ms / 1000,
        )

        latency_ms = (time.time() - start) * 1000

        writer.close()
        await writer.wait_closed()

        return PortCheckResult(
            port=port,
            protocol="tcp",
            status=PortStatus.OPEN,
            latency_ms=latency_ms,
        )

    except asyncio.TimeoutError:
        return PortCheckResult(
            port=port,
            protocol="tcp",
            status=PortStatus.TIMEOUT,
        )
    except ConnectionRefusedError:
        return PortCheckResult(
            port=port,
            protocol="tcp",
            status=PortStatus.CLOSED,
        )
    except OSError as e:
        logger.debug(f"TCP port check failed for {ip}:{port}: {e}")
        return PortCheckResult(
            port=port,
            protocol="tcp",
            status=PortStatus.ERROR,
        )


async def check_udp_port(
    ip: str,
    port: int,
    timeout_ms: int = 1000,
) -> PortCheckResult:
    """Check if a UDP port is responsive.

    Note: UDP port checking is unreliable as UDP is connectionless.
    This sends a probe and checks for ICMP unreachable response.

    Args:
        ip: Target IP address
        port: Port number
        timeout_ms: Timeout in milliseconds

    Returns:
        PortCheckResult: Port check result
    """
    start = time.time()

    try:
        # Create UDP socket
        transport, protocol = await asyncio.wait_for(
            asyncio.get_event_loop().create_datagram_endpoint(
                asyncio.DatagramProtocol,
                remote_addr=(ip, port),
            ),
            timeout=timeout_ms / 1000,
        )

        # Send empty probe
        transport.sendto(b"")

        # Wait briefly for ICMP response
        await asyncio.sleep(0.1)

        latency_ms = (time.time() - start) * 1000

        transport.close()

        # If we get here without exception, port may be open
        # (UDP is connectionless, so this is not definitive)
        return PortCheckResult(
            port=port,
            protocol="udp",
            status=PortStatus.OPEN,
            latency_ms=latency_ms,
        )

    except asyncio.TimeoutError:
        return PortCheckResult(
            port=port,
            protocol="udp",
            status=PortStatus.TIMEOUT,
        )
    except OSError as e:
        # Connection refused usually means port is closed
        if "Connection refused" in str(e) or "ICMP" in str(e):
            return PortCheckResult(
                port=port,
                protocol="udp",
                status=PortStatus.CLOSED,
            )
        logger.debug(f"UDP port check failed for {ip}:{port}: {e}")
        return PortCheckResult(
            port=port,
            protocol="udp",
            status=PortStatus.ERROR,
        )


async def check_port(
    ip: str,
    port_spec: str,
    timeout_ms: int = 1000,
) -> PortCheckResult:
    """Check a port based on spec string.

    Args:
        ip: Target IP address
        port_spec: Port specification (e.g., "tcp:554", "udp:2368")
        timeout_ms: Timeout in milliseconds

    Returns:
        PortCheckResult: Port check result
    """
    if ":" not in port_spec:
        # Default to TCP
        protocol = "tcp"
        port = int(port_spec)
    else:
        protocol, port_str = port_spec.split(":", 1)
        port = int(port_str)

    if protocol == "tcp":
        return await check_tcp_port(ip, port, timeout_ms)
    elif protocol == "udp":
        return await check_udp_port(ip, port, timeout_ms)
    else:
        return PortCheckResult(
            port=port,
            protocol=protocol,
            status=PortStatus.ERROR,
        )
