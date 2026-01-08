"""iperf3 process management service."""

import json
import logging
import shutil
import signal
import subprocess
import statistics
import time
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

        if port in self._servers and self._servers[port].poll() is None:
            raise ValueError(f"iperf3 server already running on port {port}")

        iperf3_path = self.get_iperf3_path()

        try:
            # Start iperf3 server in daemon mode
            process = subprocess.Popen(
                [iperf3_path, "-s", "-p", str(port), "-D"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            # Give it a moment to start
            time.sleep(0.1)

            # Check if process started successfully
            if process.poll() is not None:
                stderr = process.stderr.read().decode() if process.stderr else ""
                raise Iperf3ExecutionError(f"iperf3 server failed to start: {stderr}")

            self._servers[port] = process
            logger.info(f"Started iperf3 server on port {port}, PID {process.pid}")
            return True, process.pid

        except FileNotFoundError:
            raise Iperf3ExecutionError("iperf3 not found")

    def stop_server(self, port: int) -> bool:
        """Stop iperf3 server on specified port.

        Args:
            port: Port number

        Returns:
            bool: True if server was stopped
        """
        if port not in self._servers:
            return False

        process = self._servers[port]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

        del self._servers[port]
        logger.info(f"Stopped iperf3 server on port {port}")
        return True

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
