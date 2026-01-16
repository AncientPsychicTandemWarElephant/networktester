"""Test coordination between Kiosk and Agent."""

import asyncio
import json
import logging
import secrets
import time
from datetime import datetime
from typing import Optional, Any

import aiohttp

from .agent_client import AgentClient, AgentClientError
from ..models.errors import create_error_response
# SOW-094: Import centralized config
from ..config.loader import DEFAULT_AGENT_IP, get_agent_url

# Import from shared coordination module
import sys
sys.path.insert(0, "../../../shared/src")
try:
    from coordination import (
        TestConfig,
        SessionInfo,
        TestStatus,
        ClientResults,
        FinalResults,
        TestResults,
        MetricResult,
        SessionState,
        TIMEOUTS,
        RETRY_CONFIG,
        TEST_THRESHOLDS,
        ErrorCode,
        CoordinationException,
    )
except ImportError:
    # Fallback inline definitions if shared module not available
    from dataclasses import dataclass, field
    from enum import Enum

    class SessionState(str, Enum):
        PENDING = "pending"
        RUNNING = "running"
        COMPLETED = "completed"
        FAILED = "failed"

    @dataclass
    class TestConfig:
        test_type: str = "throughput"
        duration_seconds: int = 10
        direction: str = "download"
        parallel_streams: int = 1
        target_bandwidth: Optional[int] = None
        interface: str = "eth0"
        retry_on_fail: bool = True
        def to_dict(self): return self.__dict__

    @dataclass
    class SessionInfo:
        session_id: str
        status: str
        iperf3_port: int = 5201
        agent_ip: str = DEFAULT_AGENT_IP  # SOW-094: Use config default
        timeout_seconds: int = 120
        created_at: datetime = field(default_factory=datetime.utcnow)

    TIMEOUTS = {"test_duration_default_seconds": 10}
    RETRY_CONFIG = {"max_retries": 3, "retry_delays_seconds": [1, 2, 5]}
    TEST_THRESHOLDS = {"throughput_mbps": 900, "jitter_max_ms": 2.0, "packet_loss_max_percent": 0.1}
    ErrorCode = type("ErrorCode", (), {"TEST_FAILED": "TEST_FAILED"})

logger = logging.getLogger(__name__)


class IperfError(Exception):
    """Error running iperf3."""

    pass


class TestCoordinator:
    """Coordinates tests between Kiosk and Agent."""

    def __init__(
        self,
        agent_url: str = None,
        agent_client: Optional[AgentClient] = None,
    ):
        """Initialize test coordinator.

        SOW-094: Uses centralized config for default URL.

        Args:
            agent_url: URL of the Agent API (default from config)
            agent_client: Optional existing AgentClient instance
        """
        if agent_url is None:
            agent_url = get_agent_url()
        self.agent_url = agent_url
        self.agent_client = agent_client
        self.session: Optional[SessionInfo] = None
        self._active_test_task: Optional[asyncio.Task] = None

    async def run_synthetic_test(
        self,
        config: TestConfig,
        on_progress: Optional[callable] = None,
    ) -> dict[str, Any]:
        """Run a complete synthetic load test.

        Args:
            config: Test configuration
            on_progress: Optional callback for progress updates

        Returns:
            dict: Final test results
        """
        retry_count = 0
        last_error = None

        while retry_count <= RETRY_CONFIG.get("max_retries", 3):
            try:
                return await self._run_test_attempt(config, on_progress)
            except (AgentClientError, IperfError, asyncio.TimeoutError) as e:
                last_error = e
                retry_count += 1

                if retry_count <= RETRY_CONFIG.get("max_retries", 3) and config.retry_on_fail:
                    delay = RETRY_CONFIG.get("retry_delays_seconds", [1, 2, 5])[
                        min(retry_count - 1, len(RETRY_CONFIG.get("retry_delays_seconds", [1])) - 1)
                    ]
                    logger.warning(f"Test failed, retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    break

        raise IperfError(f"Test failed after {retry_count} attempts: {last_error}")

    async def _run_test_attempt(
        self,
        config: TestConfig,
        on_progress: Optional[callable] = None,
    ) -> dict[str, Any]:
        """Run a single test attempt.

        Args:
            config: Test configuration
            on_progress: Optional progress callback

        Returns:
            dict: Test results
        """
        # 1. Start session on agent
        session = await self._start_session(config)
        self.session = session

        try:
            # 2. Run iperf3 client with progress polling
            client_result = await self._run_iperf3_client(
                host=session.agent_ip,
                port=session.iperf3_port,
                duration=config.duration_seconds,
                direction=config.direction,
                parallel_streams=config.parallel_streams,
                on_progress=on_progress,
            )

            # 3. Stop session and get merged results
            result = await self._stop_session(session.session_id, client_result)

            return result

        except Exception as e:
            await self._abort_session(session.session_id, str(e))
            raise

    async def _start_session(self, config: TestConfig) -> SessionInfo:
        """Start test session on Agent.

        Args:
            config: Test configuration

        Returns:
            SessionInfo: Session information
        """
        timeout = aiohttp.ClientTimeout(
            total=TIMEOUTS.get("session_creation_ms", 10000) / 1000
        )

        async with aiohttp.ClientSession(timeout=timeout) as http:
            resp = await http.post(
                f"{self.agent_url}/api/v1/test/start",
                json=config.to_dict() if hasattr(config, "to_dict") else config.__dict__,
            )
            resp.raise_for_status()
            data = await resp.json()

            # SOW-094: Use config default for agent IP
            return SessionInfo(
                session_id=data["session_id"],
                status=data.get("status", "pending"),
                iperf3_port=data.get("iperf3_port", 5201),
                agent_ip=data.get("agent_ip", DEFAULT_AGENT_IP),
                timeout_seconds=data.get("timeout_seconds", 120),
                created_at=datetime.utcnow(),
            )

    async def _run_iperf3_client(
        self,
        host: str,
        port: int,
        duration: int,
        direction: str,
        parallel_streams: int = 1,
        on_progress: Optional[callable] = None,
    ) -> dict[str, Any]:
        """Run iperf3 client and parse results.

        Args:
            host: Target host IP
            port: Target port
            duration: Test duration in seconds
            direction: "download" or "upload"
            parallel_streams: Number of parallel streams
            on_progress: Optional progress callback

        Returns:
            dict: Parsed iperf3 results
        """
        args = [
            "iperf3",
            "-c", host,
            "-p", str(port),
            "-t", str(duration),
            "-P", str(parallel_streams),
            "-J",  # JSON output
        ]

        if direction == "upload":
            args.append("-R")  # Reverse mode for upload

        logger.info(f"Running iperf3: {' '.join(args)}")

        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        # Poll for progress while waiting
        start_time = time.time()
        while True:
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=1.0,
                )
                break
            except asyncio.TimeoutError:
                # Report progress
                elapsed = time.time() - start_time
                if on_progress:
                    await on_progress({
                        "elapsed_seconds": elapsed,
                        "total_seconds": duration,
                        "percent_complete": min(100, int(elapsed / duration * 100)),
                    })

        if proc.returncode != 0:
            raise IperfError(f"iperf3 failed (exit {proc.returncode}): {stderr.decode()}")

        try:
            return json.loads(stdout.decode())
        except json.JSONDecodeError as e:
            raise IperfError(f"Failed to parse iperf3 output: {e}")

    async def _stop_session(
        self,
        session_id: str,
        client_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Stop session and get merged results.

        Args:
            session_id: Session ID
            client_result: Results from iperf3 client

        Returns:
            dict: Final merged results
        """
        timeout = aiohttp.ClientTimeout(
            total=TIMEOUTS.get("results_fetch_ms", 10000) / 1000
        )

        # Parse client results
        parsed_client = self._parse_iperf3_results(client_result)

        async with aiohttp.ClientSession(timeout=timeout) as http:
            resp = await http.post(
                f"{self.agent_url}/api/v1/test/{session_id}/stop",
                json={"client_results": parsed_client},
            )

            if resp.status == 404:
                # Session not found on agent - use client results only
                logger.warning(f"Session {session_id} not found on Agent, using client results only")
                return self._evaluate_results(parsed_client)

            resp.raise_for_status()
            return await resp.json()

    async def _abort_session(self, session_id: str, reason: str) -> None:
        """Abort a session due to error.

        Args:
            session_id: Session ID
            reason: Abort reason
        """
        try:
            async with aiohttp.ClientSession() as http:
                await http.post(
                    f"{self.agent_url}/api/v1/test/{session_id}/abort",
                    json={"reason": reason},
                    timeout=aiohttp.ClientTimeout(total=5),
                )
        except Exception as e:
            logger.warning(f"Failed to abort session {session_id}: {e}")

        self.session = None

    async def get_test_status(self, session_id: str) -> dict[str, Any]:
        """Get current status of a test.

        Args:
            session_id: Session ID

        Returns:
            dict: Test status
        """
        async with aiohttp.ClientSession() as http:
            resp = await http.get(
                f"{self.agent_url}/api/v1/test/{session_id}/status",
                timeout=aiohttp.ClientTimeout(total=5),
            )
            resp.raise_for_status()
            return await resp.json()

    def _parse_iperf3_results(self, data: dict[str, Any]) -> dict[str, Any]:
        """Parse iperf3 JSON output into standard format.

        Args:
            data: Raw iperf3 JSON

        Returns:
            dict: Parsed results
        """
        end = data.get("end", {})
        sum_sent = end.get("sum_sent", {})
        sum_received = end.get("sum_received", {})

        # Use received stats for download, sent for upload
        throughput_bps = sum_received.get("bits_per_second", sum_sent.get("bits_per_second", 0))
        retransmits = sum_sent.get("retransmits", 0)

        # UDP stats
        lost = sum_received.get("lost_packets", 0)
        total = sum_received.get("packets", 0)
        jitter = sum_received.get("jitter_ms", 0.0)

        # Duration
        duration = 0.0
        streams = end.get("streams", [])
        if streams:
            sender = streams[0].get("sender", {})
            duration = sender.get("seconds", 0.0)

        return {
            "throughput_bps": int(throughput_bps),
            "retransmits": retransmits,
            "lost_packets": lost,
            "total_packets": total,
            "jitter_ms": jitter,
            "duration_seconds": duration,
        }

    def _evaluate_results(self, results: dict[str, Any]) -> dict[str, Any]:
        """Evaluate test results against thresholds.

        Args:
            results: Parsed test results

        Returns:
            dict: Results with pass/fail evaluation
        """
        throughput_mbps = results.get("throughput_bps", 0) / 1_000_000
        jitter_ms = results.get("jitter_ms", 0)
        lost = results.get("lost_packets", 0)
        total = results.get("total_packets", 1)  # Avoid division by zero
        loss_percent = (lost / total * 100) if total > 0 else 0

        # Evaluate against thresholds
        throughput_pass = throughput_mbps >= TEST_THRESHOLDS.get("throughput_mbps", 900)
        jitter_pass = jitter_ms <= TEST_THRESHOLDS.get("jitter_max_ms", 2.0)
        loss_pass = loss_percent <= TEST_THRESHOLDS.get("packet_loss_max_percent", 0.1)

        overall_pass = throughput_pass and jitter_pass and loss_pass

        return {
            "session_id": self.session.session_id if self.session else "unknown",
            "status": "completed",
            "completed_at": datetime.utcnow().isoformat() + "Z",
            "duration_actual_seconds": results.get("duration_seconds", 0),
            "results": {
                "throughput": {
                    "measured_mbps": round(throughput_mbps, 2),
                    "threshold_mbps": TEST_THRESHOLDS.get("throughput_mbps", 900),
                    "pass": throughput_pass,
                },
                "jitter": {
                    "measured_ms": round(jitter_ms, 3),
                    "threshold_ms": TEST_THRESHOLDS.get("jitter_max_ms", 2.0),
                    "pass": jitter_pass,
                },
                "packet_loss": {
                    "lost_packets": lost,
                    "total_packets": total,
                    "loss_percent": round(loss_percent, 3),
                    "threshold_percent": TEST_THRESHOLDS.get("packet_loss_max_percent", 0.1),
                    "pass": loss_pass,
                },
                "overall_pass": overall_pass,
            },
        }


# Singleton instance
_test_coordinator: Optional[TestCoordinator] = None


def get_test_coordinator() -> TestCoordinator:
    """Get global test coordinator instance.

    Returns:
        TestCoordinator: Singleton instance
    """
    global _test_coordinator
    if _test_coordinator is None:
        _test_coordinator = TestCoordinator()
    return _test_coordinator
