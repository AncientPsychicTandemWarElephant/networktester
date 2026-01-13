"""iperf3 client execution service."""

import asyncio
import json
import logging
import re
import shutil
import subprocess
import time
from typing import Optional, Any, Callable, Awaitable, Union

logger = logging.getLogger(__name__)


# =============================================================================
# SOW-051: Real-time Streaming Support
# =============================================================================

# Type alias for interval callback - supports both sync and async
IntervalCallback = Callable[[dict[str, Any]], Union[Awaitable[None], None]]

# TCP text format: "[  5]   0.00-1.00   sec   112 MBytes   941 Mbits/sec    0   3.01 MBytes"
TCP_INTERVAL_PATTERN = re.compile(
    r'\[\s*\d+\]\s+'                          # Stream ID: [  5]
    r'(\d+\.?\d*)-(\d+\.?\d*)\s+sec\s+'       # Interval: 0.00-1.00 sec
    r'[\d.]+\s+[KMG]?Bytes\s+'                # Transfer: 112 MBytes
    r'([\d.]+)\s+([KMG]?)bits/sec'            # Bitrate: 941 Mbits/sec
)

# UDP text format: "[  5]   0.00-1.00   sec   112 MBytes   941 Mbits/sec  0.023 ms  0/1000 (0%)"
UDP_INTERVAL_PATTERN = re.compile(
    r'\[\s*\d+\]\s+'                          # Stream ID: [  5]
    r'(\d+\.?\d*)-(\d+\.?\d*)\s+sec\s+'       # Interval: 0.00-1.00 sec
    r'[\d.]+\s+[KMG]?Bytes\s+'                # Transfer: 112 MBytes
    r'([\d.]+)\s+([KMG]?)bits/sec\s+'         # Bitrate: 941 Mbits/sec
    r'([\d.]+)\s+ms\s+'                       # Jitter: 0.023 ms
    r'(\d+)/(\d+)'                            # Lost/Total packets: 0/1000
)


def parse_json_stream_line(line: str) -> Optional[dict[str, Any]]:
    """Parse a single line from iperf3 --json-stream output.

    The --json-stream output emits one JSON object per line:
    - Start object: {"start": {...}}
    - Interval objects: {"intervals": [{"sum": {"bits_per_second": ...}}]}
    - End object: {"end": {...}}

    Args:
        line: A single line from iperf3 stdout

    Returns:
        Parsed interval data or None if not an interval line
    """
    line = line.strip()
    if not line:
        return None

    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        logger.debug(f"Non-JSON line from iperf3: {line[:100]}")
        return None

    # Extract interval data if present
    if "intervals" in data:
        intervals = data["intervals"]
        if intervals and len(intervals) > 0:
            interval = intervals[0]
            sum_data = interval.get("sum", {})

            result = {
                "start": sum_data.get("start", 0),
                "end": sum_data.get("end", 0),
                "throughput_mbps": round(sum_data.get("bits_per_second", 0) / 1_000_000, 2),
                "bytes": sum_data.get("bytes", 0),
                "retransmits": sum_data.get("retransmits"),  # TCP only
                "jitter_ms": sum_data.get("jitter_ms"),      # UDP only
                "lost_packets": sum_data.get("lost_packets"),  # UDP only
                "packets": sum_data.get("packets"),          # UDP only
            }
            return result

    return None


def parse_text_interval_line(line: str, is_udp: bool = False) -> Optional[dict[str, Any]]:
    """Parse a single iperf3 text interval output line.

    Args:
        line: A single line from iperf3 stdout
        is_udp: True if UDP test (different output format)

    Returns:
        Parsed interval data or None if not an interval line
    """
    multipliers = {'': 1e-6, 'K': 1e-3, 'M': 1, 'G': 1000}

    if is_udp:
        match = UDP_INTERVAL_PATTERN.search(line)
        if match:
            value = float(match.group(3))
            unit = match.group(4)
            throughput_mbps = value * multipliers.get(unit, 1)

            return {
                "start": float(match.group(1)),
                "end": float(match.group(2)),
                "throughput_mbps": round(throughput_mbps, 2),
                "jitter_ms": float(match.group(5)),
                "lost_packets": int(match.group(6)),
                "packets": int(match.group(7)),
            }
    else:
        match = TCP_INTERVAL_PATTERN.search(line)
        if match:
            value = float(match.group(3))
            unit = match.group(4)
            throughput_mbps = value * multipliers.get(unit, 1)

            return {
                "start": float(match.group(1)),
                "end": float(match.group(2)),
                "throughput_mbps": round(throughput_mbps, 2),
            }

    return None


async def check_json_stream_support(iperf3_path: str) -> bool:
    """Check if iperf3 supports --json-stream option.

    Args:
        iperf3_path: Path to iperf3 binary

    Returns:
        True if --json-stream is supported
    """
    try:
        process = await asyncio.create_subprocess_exec(
            iperf3_path, "--help",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        return b"--json-stream" in stdout
    except Exception:
        return False


class Iperf3RunnerError(Exception):
    """Raised when iperf3 client execution fails."""

    pass


class Iperf3Runner:
    """Runs iperf3 client tests against Agent.

    Handles running iperf3 client in specific network namespaces
    to test through USB-ETH adapters.
    """

    def __init__(self):
        """Initialize iperf3 runner."""
        self._iperf3_path: Optional[str] = None
        self._running_processes: dict[str, subprocess.Popen] = {}

    def is_iperf3_installed(self) -> bool:
        """Check if iperf3 is installed.

        Returns:
            bool: True if iperf3 is available
        """
        self._iperf3_path = shutil.which("iperf3")
        return self._iperf3_path is not None

    def get_iperf3_path(self) -> str:
        """Get path to iperf3 binary.

        Returns:
            str: Path to iperf3

        Raises:
            Iperf3RunnerError: If iperf3 not installed
        """
        if self._iperf3_path is None:
            self._iperf3_path = shutil.which("iperf3")
        if self._iperf3_path is None:
            raise Iperf3RunnerError("iperf3 not installed")
        return self._iperf3_path

    async def run_tcp_test(
        self,
        server_ip: str,
        port: int = 5201,
        duration: int = 10,
        parallel: int = 1,
        reverse: bool = False,
        bidirectional: bool = False,
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
    ) -> dict[str, Any]:
        """Run a TCP throughput test.

        Args:
            server_ip: Agent IP address
            port: iperf3 server port
            duration: Test duration in seconds
            parallel: Number of parallel streams
            reverse: True for download (server to client)
            bidirectional: True for simultaneous upload/download
            namespace: Network namespace to run in
            bind_ip: IP address to bind client to

        Returns:
            dict: Parsed test results

        Raises:
            Iperf3RunnerError: If test fails
        """
        iperf3_path = self.get_iperf3_path()

        cmd = [iperf3_path, "-c", server_ip, "-p", str(port)]
        cmd.extend(["-t", str(duration)])
        cmd.extend(["-P", str(parallel)])
        cmd.append("-J")  # JSON output
        cmd.extend(["-i", "1"])  # 1-second interval reporting for variance visibility

        if bidirectional:
            cmd.append("--bidir")
        elif reverse:
            cmd.append("-R")

        if bind_ip:
            cmd.extend(["-B", bind_ip])

        # Wrap in sudo ip netns exec if namespace specified (requires passwordless sudo)
        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        logger.info(f"Running TCP test: {' '.join(cmd)}")

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                # iperf3 may output error in JSON to stdout, or plain text to stderr
                error_msg = "Unknown error"
                if stdout:
                    try:
                        json_out = json.loads(stdout.decode())
                        if "error" in json_out:
                            error_msg = json_out["error"]
                    except json.JSONDecodeError:
                        # Not JSON, check stderr
                        error_msg = stderr.decode().strip() if stderr else stdout.decode().strip()
                elif stderr:
                    error_msg = stderr.decode().strip()
                raise Iperf3RunnerError(f"iperf3 failed: {error_msg}")

            result = json.loads(stdout.decode())
            return self._parse_tcp_result(result)

        except json.JSONDecodeError as e:
            raise Iperf3RunnerError(f"Failed to parse iperf3 output: {e}")
        except Exception as e:
            raise Iperf3RunnerError(f"iperf3 execution failed: {e}")

    async def run_udp_test(
        self,
        server_ip: str,
        port: int = 5201,
        duration: int = 10,
        bandwidth: str = "1G",
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
    ) -> dict[str, Any]:
        """Run a UDP test.

        Args:
            server_ip: Agent IP address
            port: iperf3 server port
            duration: Test duration in seconds
            bandwidth: Target bandwidth (e.g., "1G", "500M")
            namespace: Network namespace to run in
            bind_ip: IP address to bind client to

        Returns:
            dict: Parsed test results

        Raises:
            Iperf3RunnerError: If test fails
        """
        iperf3_path = self.get_iperf3_path()

        cmd = [iperf3_path, "-c", server_ip, "-p", str(port)]
        cmd.append("-u")  # UDP mode
        cmd.extend(["-t", str(duration)])
        cmd.extend(["-b", bandwidth])
        cmd.append("-J")  # JSON output
        cmd.extend(["-i", "1"])  # 1-second interval reporting for variance visibility

        if bind_ip:
            cmd.extend(["-B", bind_ip])

        # Wrap in sudo ip netns exec if namespace specified (requires passwordless sudo)
        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        logger.info(f"Running UDP test: {' '.join(cmd)}")

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                # iperf3 may output error in JSON to stdout, or plain text to stderr
                error_msg = "Unknown error"
                if stdout:
                    try:
                        json_out = json.loads(stdout.decode())
                        if "error" in json_out:
                            error_msg = json_out["error"]
                    except json.JSONDecodeError:
                        # Not JSON, check stderr
                        error_msg = stderr.decode().strip() if stderr else stdout.decode().strip()
                elif stderr:
                    error_msg = stderr.decode().strip()
                raise Iperf3RunnerError(f"iperf3 UDP test failed: {error_msg}")

            result = json.loads(stdout.decode())
            return self._parse_udp_result(result)

        except json.JSONDecodeError as e:
            raise Iperf3RunnerError(f"Failed to parse iperf3 output: {e}")
        except Exception as e:
            raise Iperf3RunnerError(f"iperf3 execution failed: {e}")

    # =========================================================================
    # SOW-051: Streaming Test Methods
    # =========================================================================

    async def run_tcp_test_streaming(
        self,
        server_ip: str,
        port: int = 5201,
        duration: int = 10,
        parallel: int = 1,
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
        on_interval: Optional[IntervalCallback] = None,
    ) -> dict[str, Any]:
        """Run TCP throughput test with real-time interval streaming.

        Attempts --json-stream first, falls back to text parsing if unavailable.

        Args:
            server_ip: iperf3 server IP
            port: iperf3 server port
            duration: Test duration in seconds
            parallel: Number of parallel streams
            namespace: Network namespace (optional)
            bind_ip: Bind address (optional)
            on_interval: Callback for each interval (called with throughput data)

        Returns:
            dict with throughput_mbps, intervals, min_mbps, max_mbps
        """
        iperf3_path = self.get_iperf3_path()

        # Try --json-stream first
        use_json_stream = await check_json_stream_support(iperf3_path)

        if use_json_stream:
            cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
                   "-t", str(duration), "-P", str(parallel),
                   "-i", "1", "--json-stream"]
            parser = parse_json_stream_line
        else:
            # Fallback to text parsing
            cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
                   "-t", str(duration), "-P", str(parallel), "-i", "1"]
            parser = lambda line: parse_text_interval_line(line, is_udp=False)

        if bind_ip:
            cmd.extend(["-B", bind_ip])

        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        logger.info(f"Running TCP streaming test: {' '.join(cmd)}")

        intervals = []

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            async for line in process.stdout:
                line_str = line.decode('utf-8', errors='ignore')
                interval = parser(line_str)

                if interval:
                    intervals.append(interval)
                    if on_interval:
                        # Support both sync and async callbacks
                        result = on_interval(interval)
                        if asyncio.iscoroutine(result):
                            await result

            await process.wait()

            if process.returncode != 0:
                stderr = await process.stderr.read()
                raise Iperf3RunnerError(f"iperf3 failed: {stderr.decode()}")

        except Iperf3RunnerError:
            raise
        except Exception as e:
            logger.error(f"Streaming test failed: {e}")
            raise Iperf3RunnerError(f"Streaming test failed: {e}")

        # Calculate final results
        if intervals:
            throughputs = [i['throughput_mbps'] for i in intervals]
            return {
                'throughput_mbps': round(sum(throughputs) / len(throughputs), 2),
                'intervals': intervals,
                'min_mbps': round(min(throughputs), 2),
                'max_mbps': round(max(throughputs), 2),
            }

        return {'throughput_mbps': 0, 'intervals': [], 'error': 'No intervals captured'}

    async def run_udp_test_streaming(
        self,
        server_ip: str,
        port: int = 5201,
        duration: int = 10,
        bandwidth: str = "1G",
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
        on_interval: Optional[IntervalCallback] = None,
    ) -> dict[str, Any]:
        """Run UDP test with real-time interval streaming.

        Similar to TCP but includes jitter and packet loss metrics.

        Args:
            server_ip: iperf3 server IP
            port: iperf3 server port
            duration: Test duration in seconds
            bandwidth: Target bandwidth (e.g., "1G", "500M")
            namespace: Network namespace (optional)
            bind_ip: Bind address (optional)
            on_interval: Callback for each interval

        Returns:
            dict with throughput_mbps, jitter_ms, loss_percent, intervals
        """
        iperf3_path = self.get_iperf3_path()

        use_json_stream = await check_json_stream_support(iperf3_path)

        if use_json_stream:
            cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
                   "-u", "-t", str(duration), "-b", bandwidth,
                   "-i", "1", "--json-stream"]
            parser = parse_json_stream_line
        else:
            cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
                   "-u", "-t", str(duration), "-b", bandwidth, "-i", "1"]
            parser = lambda line: parse_text_interval_line(line, is_udp=True)

        if bind_ip:
            cmd.extend(["-B", bind_ip])

        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        logger.info(f"Running UDP streaming test: {' '.join(cmd)}")

        intervals = []

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            async for line in process.stdout:
                line_str = line.decode('utf-8', errors='ignore')
                interval = parser(line_str)

                if interval:
                    intervals.append(interval)
                    if on_interval:
                        result = on_interval(interval)
                        if asyncio.iscoroutine(result):
                            await result

            await process.wait()

            if process.returncode != 0:
                stderr = await process.stderr.read()
                raise Iperf3RunnerError(f"iperf3 failed: {stderr.decode()}")

        except Iperf3RunnerError:
            raise
        except Exception as e:
            logger.error(f"Streaming UDP test failed: {e}")
            raise Iperf3RunnerError(f"Streaming UDP test failed: {e}")

        # Calculate final results including UDP-specific metrics
        if intervals:
            throughputs = [i['throughput_mbps'] for i in intervals]
            jitters = [i.get('jitter_ms', 0) for i in intervals if i.get('jitter_ms') is not None]
            total_lost = sum(i.get('lost_packets', 0) for i in intervals)
            total_packets = sum(i.get('packets', 0) for i in intervals)

            return {
                'throughput_mbps': round(sum(throughputs) / len(throughputs), 2),
                'min_mbps': round(min(throughputs), 2),
                'max_mbps': round(max(throughputs), 2),
                'jitter_ms': round(sum(jitters) / len(jitters), 3) if jitters else 0,
                'loss_percent': round(total_lost / total_packets * 100, 2) if total_packets > 0 else 0,
                'lost_packets': total_lost,
                'total_packets': total_packets,
                'intervals': intervals,
            }

        return {'throughput_mbps': 0, 'intervals': [], 'error': 'No intervals captured'}

    async def run_tcp_test_with_fallback(
        self,
        server_ip: str,
        port: int = 5201,
        duration: int = 10,
        parallel: int = 1,
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
        on_interval: Optional[IntervalCallback] = None,
    ) -> dict[str, Any]:
        """Run TCP test with streaming, falling back to blocking mode on failure.

        Args:
            Same as run_tcp_test_streaming

        Returns:
            Test results dict
        """
        try:
            return await self.run_tcp_test_streaming(
                server_ip=server_ip,
                port=port,
                duration=duration,
                parallel=parallel,
                namespace=namespace,
                bind_ip=bind_ip,
                on_interval=on_interval,
            )
        except Iperf3RunnerError as e:
            logger.warning(f"Streaming test failed, falling back to blocking mode: {e}")

            # Fall back to existing blocking JSON method
            return await self.run_tcp_test(
                server_ip=server_ip,
                port=port,
                duration=duration,
                parallel=parallel,
                namespace=namespace,
                bind_ip=bind_ip,
            )

    # =========================================================================
    # Continuous streaming (for interference testing)
    # =========================================================================

    def start_continuous_udp(
        self,
        server_ip: str,
        port: int = 5201,
        bandwidth: str = "0",
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
        test_id: Optional[str] = None,
    ) -> str:
        """Start a continuous UDP stream (for interference testing).

        This is a synchronous method that starts a background process.
        The process runs independently and can be stopped with stop_continuous().

        Args:
            server_ip: Agent IP address
            port: iperf3 server port
            bandwidth: Target bandwidth
            namespace: Network namespace
            bind_ip: Bind IP address
            test_id: Optional identifier for the test

        Returns:
            str: Process identifier

        Raises:
            Iperf3RunnerError: If start fails
        """
        iperf3_path = self.get_iperf3_path()

        cmd = [iperf3_path, "-c", server_ip, "-p", str(port)]
        cmd.append("-u")
        cmd.extend(["-t", "0"])  # Infinite duration
        cmd.extend(["-b", bandwidth])

        if bind_ip:
            cmd.extend(["-B", bind_ip])

        # Wrap in sudo ip netns exec if namespace specified (requires passwordless sudo)
        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        process_id = test_id or f"continuous_{port}"

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self._running_processes[process_id] = process
            logger.info(f"Started continuous UDP stream: {process_id}")
            return process_id

        except Exception as e:
            raise Iperf3RunnerError(f"Failed to start continuous UDP: {e}")

    def stop_continuous(self, process_id: str) -> bool:
        """Stop a continuous iperf3 stream.

        Args:
            process_id: Process identifier

        Returns:
            bool: True if stopped
        """
        if process_id not in self._running_processes:
            return False

        process = self._running_processes[process_id]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

        del self._running_processes[process_id]
        logger.info(f"Stopped continuous stream: {process_id}")
        return True

    def stop_all(self) -> int:
        """Stop all running iperf3 processes.

        Returns:
            int: Number of processes stopped
        """
        stopped = 0
        for process_id in list(self._running_processes.keys()):
            if self.stop_continuous(process_id):
                stopped += 1
        return stopped

    @staticmethod
    def _parse_tcp_result(json_output: dict) -> dict[str, Any]:
        """Parse TCP iperf3 JSON output.

        Args:
            json_output: Parsed JSON from iperf3

        Returns:
            dict: Parsed test result

        Raises:
            Iperf3RunnerError: If parsing fails
        """
        if "error" in json_output:
            raise Iperf3RunnerError(json_output["error"])

        if "end" not in json_output:
            raise Iperf3RunnerError("Missing 'end' section in iperf3 output")

        end = json_output["end"]

        # Extract throughput
        if "sum_received" in end:
            throughput_bps = end["sum_received"]["bits_per_second"]
            duration = end["sum_received"].get("seconds", 0)
        elif "sum_sent" in end:
            throughput_bps = end["sum_sent"]["bits_per_second"]
            duration = end["sum_sent"].get("seconds", 0)
        else:
            raise Iperf3RunnerError("Missing throughput data")

        retransmits = end.get("sum_sent", {}).get("retransmits", 0)

        # Extract per-interval data for variance visibility
        intervals = []
        for interval in json_output.get("intervals", []):
            # Get sum data for this interval (combines all streams)
            interval_sum = interval.get("sum", {})
            interval_bps = interval_sum.get("bits_per_second", 0)
            intervals.append({
                "start": interval_sum.get("start", 0),
                "end": interval_sum.get("end", 0),
                "throughput_mbps": round(interval_bps / 1_000_000, 2),
            })

        return {
            "throughput_bps": int(throughput_bps),
            "throughput_mbps": throughput_bps / 1_000_000,
            "retransmits": retransmits,
            "duration_seconds": duration,
            "intervals": intervals,  # Per-second throughput readings
        }

    @staticmethod
    def _parse_udp_result(json_output: dict) -> dict[str, Any]:
        """Parse UDP iperf3 JSON output.

        Args:
            json_output: Parsed JSON from iperf3

        Returns:
            dict: Parsed test result

        Raises:
            Iperf3RunnerError: If parsing fails
        """
        if "error" in json_output:
            raise Iperf3RunnerError(json_output["error"])

        if "end" not in json_output:
            raise Iperf3RunnerError("Missing 'end' section in iperf3 output")

        end = json_output["end"]

        if "sum" not in end:
            raise Iperf3RunnerError("Missing 'sum' section for UDP result")

        udp_sum = end["sum"]

        total_packets = udp_sum.get("packets", 0)
        lost_packets = udp_sum.get("lost_packets", 0)
        loss_percent = (lost_packets / total_packets * 100) if total_packets > 0 else 0.0

        # Extract per-interval data for variance visibility
        intervals = []
        for interval in json_output.get("intervals", []):
            # Get sum data for this interval (combines all streams)
            interval_sum = interval.get("sum", {})
            interval_bps = interval_sum.get("bits_per_second", 0)
            intervals.append({
                "start": interval_sum.get("start", 0),
                "end": interval_sum.get("end", 0),
                "throughput_mbps": round(interval_bps / 1_000_000, 2),
            })

        return {
            "throughput_bps": int(udp_sum.get("bits_per_second", 0)),
            "throughput_mbps": udp_sum.get("bits_per_second", 0) / 1_000_000,
            "jitter_ms": udp_sum.get("jitter_ms", 0),
            "lost_packets": lost_packets,
            "total_packets": total_packets,
            "loss_percent": loss_percent,
            "duration_seconds": udp_sum.get("seconds", 0),
            "intervals": intervals,  # Per-second throughput readings
        }


# Singleton instance
_iperf3_runner: Optional[Iperf3Runner] = None


def get_iperf3_runner() -> Iperf3Runner:
    """Get global iperf3 runner instance.

    Returns:
        Iperf3Runner: Singleton instance
    """
    global _iperf3_runner
    if _iperf3_runner is None:
        _iperf3_runner = Iperf3Runner()
    return _iperf3_runner
