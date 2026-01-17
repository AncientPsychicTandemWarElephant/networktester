"""iperf3 process management service."""

import asyncio
import json
import logging
import shutil
import signal
import socket
import subprocess
import statistics
import time
import uuid
from typing import Optional, Dict, List, Any, Tuple

logger = logging.getLogger(__name__)


class Iperf3ParseError(Exception):
    """Raised when iperf3 output cannot be parsed."""
    pass


class Iperf3ExecutionError(Exception):
    """Raised when iperf3 process fails."""
    pass


class Iperf3Service:
    """Manages iperf3 server processes.

    Handles starting, stopping, and monitoring iperf3 servers
    on ports 5201-5210 for multi-stream testing.
    """

    PORT_RANGE_START = 5201
    PORT_RANGE_END = 5210

    def __init__(self):
        """Initialize iperf3 service."""
        self._servers: Dict[int, subprocess.Popen] = {}
        self._iperf3_path: Optional[str] = None
        # SOW-055: One-shot server tracking
        self._oneshot_servers: Dict[str, Dict[str, Any]] = {}

    def is_iperf3_installed(self) -> bool:
        """Check if iperf3 is installed and accessible.

        Returns:
            bool: True if iperf3 is available
        """
        self._iperf3_path = shutil.which("iperf3")
        return self._iperf3_path is not None

    def get_iperf3_path(self) -> str:
        """Get path to iperf3 binary.

        Returns:
            str: Path to iperf3 binary

        Raises:
            Iperf3ExecutionError: If iperf3 not installed
        """
        if self._iperf3_path is None:
            self._iperf3_path = shutil.which("iperf3")
        if self._iperf3_path is None:
            raise Iperf3ExecutionError("iperf3 not installed")
        return self._iperf3_path

    def start_server(self, port: int) -> Tuple[bool, Optional[int]]:
        """Start iperf3 server on specified port.

        Args:
            port: Port number (5201-5210)

        Returns:
            Tuple[bool, Optional[int]]: (success, pid)

        Raises:
            Iperf3ExecutionError: If iperf3 not installed
            ValueError: If port out of range or already in use
        """
        if port < self.PORT_RANGE_START or port > self.PORT_RANGE_END:
            raise ValueError(f"Port must be between {self.PORT_RANGE_START} and {self.PORT_RANGE_END}")

        # Check if port is already in use (either by us or another process)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.5)
        try:
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            if result == 0:
                raise ValueError(f"Port {port} already in use (iperf3 or another service)")
        except socket.error:
            pass  # Port not in use, good to proceed

        iperf3_path = self.get_iperf3_path()

        try:
            # Start iperf3 server in daemon mode
            # Note: -D flag causes the parent process to fork and exit immediately
            # with exit code 0 if the daemon started successfully
            process = subprocess.Popen(
                [iperf3_path, "-s", "-p", str(port), "-D"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            # Wait for the parent process to exit (it forks the daemon)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                raise Iperf3ExecutionError("iperf3 daemon start timed out")

            # Check exit code - 0 means daemon spawned successfully
            if process.returncode != 0:
                stderr = process.stderr.read().decode() if process.stderr else ""
                raise Iperf3ExecutionError(f"iperf3 server failed to start (exit {process.returncode}): {stderr}")

            # Verify the port is actually listening by checking with socket
            time.sleep(0.1)
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                if result != 0:
                    raise Iperf3ExecutionError(f"iperf3 daemon started but port {port} not listening")
            except socket.error as e:
                raise Iperf3ExecutionError(f"Failed to verify iperf3 server on port {port}: {e}")

            # Note: With -D flag, we can't track the daemon PID directly
            # Store a placeholder - the daemon is managed by the OS
            self._servers[port] = process  # Keep for tracking purposes
            logger.info(f"Started iperf3 daemon on port {port}")
            return True, None  # PID not available with daemon mode

        except FileNotFoundError:
            raise Iperf3ExecutionError("iperf3 not found")

    def stop_server(self, port: int) -> bool:
        """Stop iperf3 server on specified port.

        Args:
            port: Port number

        Returns:
            bool: True if server was stopped
        """
        # Remove from tracking dict
        if port in self._servers:
            del self._servers[port]

        # Use fuser to kill the process listening on this port
        # This works for daemon processes where we don't have the PID
        try:
            result = subprocess.run(
                ["fuser", "-k", f"{port}/tcp"],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                logger.info(f"Stopped iperf3 server on port {port}")
                return True
            else:
                # fuser returns 1 if nothing found on port
                logger.debug(f"No process found on port {port}")
                return False
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout stopping server on port {port}")
            return False
        except FileNotFoundError:
            # fuser not available, try pkill with port matching (less reliable)
            try:
                subprocess.run(["pkill", "-f", f"iperf3.*-p.*{port}"], timeout=5)
                logger.info(f"Stopped iperf3 server on port {port} via pkill")
                return True
            except Exception as e:
                logger.warning(f"Failed to stop server on port {port}: {e}")
                return False

    def stop_all_servers(self) -> int:
        """Stop all running iperf3 servers.

        Returns:
            int: Number of servers stopped
        """
        ports_to_stop = list(self._servers.keys())
        stopped = 0
        for port in ports_to_stop:
            if self.stop_server(port):
                stopped += 1
        return stopped

    def start_multi_servers(self, ports: List[int]) -> List[Dict[str, Any]]:
        """Start multiple iperf3 servers.

        Args:
            ports: List of ports to start

        Returns:
            List[Dict]: List of server info dicts
        """
        results = []
        for port in ports:
            try:
                success, pid = self.start_server(port)
                if success:
                    results.append({"port": port, "pid": pid})
            except (ValueError, Iperf3ExecutionError) as e:
                logger.warning(f"Failed to start server on port {port}: {e}")
        return results

    def get_server_status(self) -> Dict[str, Any]:
        """Get status of all iperf3 servers.

        Returns:
            Dict: Server status information
        """
        servers = []
        for port in range(self.PORT_RANGE_START, self.PORT_RANGE_END + 1):
            if port in self._servers:
                process = self._servers[port]
                running = process.poll() is None
                servers.append({
                    "port": port,
                    "running": running,
                    "pid": process.pid if running else None,
                    "active_connections": 0,  # Would need netstat to get this
                })
            else:
                servers.append({
                    "port": port,
                    "running": False,
                    "pid": None,
                    "active_connections": 0,
                })

        available = [
            port for port in range(self.PORT_RANGE_START, self.PORT_RANGE_END + 1)
            if port not in self._servers or self._servers[port].poll() is not None
        ]

        return {
            "servers": [s for s in servers if s["running"]],
            "available_ports": available,
        }

    def get_running_pid(self, port: int) -> Optional[int]:
        """Get PID of running server on port.

        Args:
            port: Port number

        Returns:
            Optional[int]: PID if running, None otherwise
        """
        if port in self._servers:
            process = self._servers[port]
            if process.poll() is None:
                return process.pid
        return None

    # =========================================================================
    # SOW-055: One-Shot Server Mode for RX Metrics Capture
    # =========================================================================

    async def start_server_oneshot(self, port: int, duration: int) -> Tuple[bool, str]:
        """Start iperf3 server in one-shot mode that captures JSON output.

        Unlike daemon mode, one-shot mode:
        - Accepts exactly one connection then exits
        - Captures JSON output to stdout for RX metrics

        Args:
            port: Port to listen on (5201-5210)
            duration: Expected test duration (for timeout calculation)

        Returns:
            (success, server_id) - server_id to retrieve results later

        Raises:
            Iperf3ExecutionError: If iperf3 not installed
            ValueError: If port out of range
        """
        if port < self.PORT_RANGE_START or port > self.PORT_RANGE_END:
            raise ValueError(f"Port must be between {self.PORT_RANGE_START} and {self.PORT_RANGE_END}")

        iperf3_path = self.get_iperf3_path()

        # First, kill any existing server on this port
        self.stop_server(port)
        await asyncio.sleep(0.1)

        # Generate unique server ID
        server_id = str(uuid.uuid4())

        # Start iperf3 server in one-shot mode with JSON output
        cmd = [
            iperf3_path, "-s", "-p", str(port),
            "--one-off",  # Accept one connection then exit
            "-J",         # JSON output to stdout
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            # Store process for later retrieval
            self._oneshot_servers[server_id] = {
                "port": port,
                "process": process,
                "duration": duration,
                "start_time": time.time(),
                "timeout": duration + 10,  # Extra buffer for connection setup
            }

            # SOW-067: Wait for server to bind to port before returning
            # This prevents race conditions where client connects before server is ready
            await asyncio.sleep(0.3)

            # Verify process is still running (didn't immediately exit with error)
            if process.returncode is not None:
                stderr = await process.stderr.read()
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                raise Iperf3ExecutionError(f"Server exited immediately: {error_msg}")

            logger.info(f"Started one-shot iperf3 server on port {port} (id={server_id[:8]})")
            return True, server_id

        except FileNotFoundError:
            raise Iperf3ExecutionError("iperf3 not found")
        except Exception as e:
            logger.error(f"Failed to start one-shot server on port {port}: {e}")
            raise Iperf3ExecutionError(f"Failed to start one-shot server: {e}")

    async def get_server_results(self, server_id: str, timeout: Optional[float] = None) -> Dict[str, Any]:
        """Wait for one-shot server to complete and return JSON results.

        Args:
            server_id: Server ID from start_server_oneshot()
            timeout: Optional timeout override (default uses duration + 10s)

        Returns:
            {
                "intervals": [...],
                "total_bytes": N,
                "avg_throughput_mbps": N,
                "duration_seconds": N
            }

        Raises:
            KeyError: If server_id not found
            asyncio.TimeoutError: If server didn't complete in time
            Iperf3ParseError: If JSON output invalid
        """
        if server_id not in self._oneshot_servers:
            raise KeyError(f"One-shot server {server_id} not found")

        server_info = self._oneshot_servers[server_id]
        process = server_info["process"]
        wait_timeout = timeout if timeout else server_info["timeout"]

        try:
            # Wait for process to complete
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=wait_timeout
            )

            stdout_text = stdout.decode("utf-8", errors="replace").strip()
            stderr_text = stderr.decode("utf-8", errors="replace").strip()

            if process.returncode != 0:
                logger.warning(f"One-shot server exited with code {process.returncode}: {stderr_text}")
                # Even with non-zero exit, try to parse output (partial results)

            if not stdout_text:
                logger.warning(f"One-shot server returned empty output (port {server_info['port']})")
                return self._empty_server_result()

            try:
                json_output = json.loads(stdout_text)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse one-shot server JSON: {e}")
                logger.debug(f"Raw output: {stdout_text[:500]}")
                raise Iperf3ParseError(f"Invalid JSON from one-shot server: {e}")

            return self._parse_server_json(json_output)

        except asyncio.TimeoutError:
            logger.warning(f"One-shot server {server_id[:8]} timed out after {wait_timeout}s")
            process.kill()
            raise

        finally:
            # Cleanup
            if server_id in self._oneshot_servers:
                del self._oneshot_servers[server_id]

    def _empty_server_result(self) -> Dict[str, Any]:
        """Return empty result structure when no data received."""
        return {
            "intervals": [],
            "total_bytes": 0,
            "avg_throughput_mbps": 0.0,
            "duration_seconds": 0.0,
        }

    def _parse_server_json(self, json_output: Dict[str, Any]) -> Dict[str, Any]:
        """Parse iperf3 server JSON output into RX metrics.

        Args:
            json_output: Parsed JSON from iperf3 server

        Returns:
            Normalized result with intervals and totals
        """
        if "error" in json_output:
            logger.warning(f"iperf3 server reported error: {json_output['error']}")
            return self._empty_server_result()

        # Extract intervals for per-second metrics
        intervals = []
        raw_intervals = json_output.get("intervals", [])

        for interval in raw_intervals:
            if "sum" in interval:
                sum_data = interval["sum"]
                intervals.append({
                    "start": sum_data.get("start", 0),
                    "end": sum_data.get("end", 0),
                    "throughput_mbps": sum_data.get("bits_per_second", 0) / 1_000_000,
                    "bytes": sum_data.get("bytes", 0),
                })

        # Extract totals from 'end' section
        end_data = json_output.get("end", {})

        # Server reports received data (RX)
        if "sum_received" in end_data:
            sum_received = end_data["sum_received"]
            total_bytes = sum_received.get("bytes", 0)
            avg_throughput_bps = sum_received.get("bits_per_second", 0)
            duration = sum_received.get("seconds", 0)
        elif "sum" in end_data:
            # UDP result structure
            sum_data = end_data["sum"]
            total_bytes = sum_data.get("bytes", 0)
            avg_throughput_bps = sum_data.get("bits_per_second", 0)
            duration = sum_data.get("seconds", 0)
        else:
            # Fallback: calculate from intervals
            total_bytes = sum(i["bytes"] for i in intervals)
            duration = intervals[-1]["end"] if intervals else 0
            avg_throughput_bps = (total_bytes * 8 / duration) if duration > 0 else 0

        return {
            "intervals": intervals,
            "total_bytes": total_bytes,
            "avg_throughput_mbps": avg_throughput_bps / 1_000_000,
            "duration_seconds": duration,
        }

    def get_oneshot_server_info(self, server_id: str) -> Optional[Dict[str, Any]]:
        """Get info about a running one-shot server.

        Args:
            server_id: Server ID

        Returns:
            Server info dict or None if not found
        """
        if server_id not in self._oneshot_servers:
            return None

        server_info = self._oneshot_servers[server_id]
        process = server_info["process"]

        return {
            "server_id": server_id,
            "port": server_info["port"],
            "running": process.returncode is None,
            "elapsed": time.time() - server_info["start_time"],
            "timeout": server_info["timeout"],
        }

    async def cleanup_oneshot_servers(self) -> int:
        """Cleanup any orphaned one-shot servers that exceeded timeout.

        Returns:
            Number of servers cleaned up
        """
        cleaned = 0
        current_time = time.time()
        to_remove = []

        for server_id, server_info in self._oneshot_servers.items():
            elapsed = current_time - server_info["start_time"]
            if elapsed > server_info["timeout"]:
                logger.warning(f"Cleaning up orphaned one-shot server {server_id[:8]} (elapsed={elapsed:.1f}s)")
                process = server_info["process"]
                if process.returncode is None:
                    process.kill()
                to_remove.append(server_id)
                cleaned += 1

        for server_id in to_remove:
            del self._oneshot_servers[server_id]

        return cleaned

    @staticmethod
    def parse_tcp_result(json_output: dict) -> dict:
        """Parse TCP iperf3 JSON output.

        Args:
            json_output: Parsed JSON from iperf3

        Returns:
            dict: Parsed test result

        Raises:
            Iperf3ParseError: If required fields missing
        """
        if "error" in json_output:
            raise Iperf3ParseError(json_output["error"])

        if "end" not in json_output:
            raise Iperf3ParseError("Missing 'end' section in iperf3 output")

        end = json_output["end"]

        # Extract throughput (prefer received for accuracy)
        if "sum_received" in end:
            throughput_bps = end["sum_received"]["bits_per_second"]
            duration = end["sum_received"].get("seconds", 0)
        elif "sum_sent" in end:
            throughput_bps = end["sum_sent"]["bits_per_second"]
            duration = end["sum_sent"].get("seconds", 0)
        else:
            raise Iperf3ParseError("Missing throughput data")

        # Extract retransmits (TCP only)
        retransmits = end.get("sum_sent", {}).get("retransmits", 0)

        # Calculate throughput variance from intervals
        intervals = json_output.get("intervals", [])
        interval_throughputs = [
            i["sum"]["bits_per_second"]
            for i in intervals
            if "sum" in i and "bits_per_second" in i["sum"]
        ]

        if len(interval_throughputs) > 1:
            throughput_stdev = statistics.stdev(interval_throughputs)
            throughput_jitter_percent = (throughput_stdev / throughput_bps) * 100 if throughput_bps > 0 else 0
        else:
            throughput_jitter_percent = 0.0

        return {
            "throughput_bps": int(throughput_bps),
            "throughput_mbps": throughput_bps / 1_000_000,
            "retransmits": retransmits,
            "duration_seconds": duration,
            "interval_count": len(intervals),
            "throughput_variance_percent": throughput_jitter_percent,
        }

    @staticmethod
    def parse_udp_result(json_output: dict) -> dict:
        """Parse UDP iperf3 JSON output.

        Args:
            json_output: Parsed JSON from iperf3

        Returns:
            dict: Parsed test result

        Raises:
            Iperf3ParseError: If required fields missing
        """
        if "error" in json_output:
            raise Iperf3ParseError(json_output["error"])

        if "end" not in json_output:
            raise Iperf3ParseError("Missing 'end' section in iperf3 output")

        end = json_output["end"]

        if "sum" not in end:
            raise Iperf3ParseError("Missing 'sum' section for UDP result")

        udp_sum = end["sum"]

        required_fields = ["jitter_ms", "lost_packets", "packets", "bits_per_second"]
        for field in required_fields:
            if field not in udp_sum:
                raise Iperf3ParseError(f"Missing required UDP field: {field}")

        total_packets = udp_sum["packets"]
        lost_packets = udp_sum["lost_packets"]
        loss_percent = (lost_packets / total_packets * 100) if total_packets > 0 else 0.0

        return {
            "throughput_bps": int(udp_sum["bits_per_second"]),
            "throughput_mbps": udp_sum["bits_per_second"] / 1_000_000,
            "jitter_ms": udp_sum["jitter_ms"],
            "lost_packets": lost_packets,
            "total_packets": total_packets,
            "loss_percent": loss_percent,
            "duration_seconds": udp_sum.get("seconds", 0),
        }


# Singleton instance
_iperf3_service: Optional[Iperf3Service] = None


def get_iperf3_service() -> Iperf3Service:
    """Get global iperf3 service instance.

    Returns:
        Iperf3Service: Singleton service instance
    """
    global _iperf3_service
    if _iperf3_service is None:
        _iperf3_service = Iperf3Service()
    return _iperf3_service
