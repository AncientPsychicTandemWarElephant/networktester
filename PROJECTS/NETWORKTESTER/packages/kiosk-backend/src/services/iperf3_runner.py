"""iperf3 client execution service."""

import asyncio
import json
import logging
import shutil
import subprocess
from typing import Optional, Any

logger = logging.getLogger(__name__)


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
