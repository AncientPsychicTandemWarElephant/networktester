"""HTTP client for Agent API communication."""

import logging
import time
from typing import Optional, Any

import httpx

# SOW-094: Import centralized config
from ..config.loader import DEFAULT_AGENT_IP, DEFAULT_AGENT_PORT

logger = logging.getLogger(__name__)

# SOW-049: Video profile mapping from frontend names to Agent names
# Agent only supports: video-hd, video-4k, video-4k60
# Frontend has additional profiles that need mapping
VIDEO_PROFILE_MAP = {
    "video-hd": "video-hd",
    "video-4k": "video-4k",
    "video-4k30": "video-4k",       # 4K @ 30fps -> Agent's video-4k
    "video-4k60": "video-4k60",
    "video-1080p30": "video-hd",    # 1080p @ 30fps -> Agent's video-hd
    "video-1080p60": "video-hd",    # 1080p @ 60fps -> Agent's video-hd (closest)
    "video-720p30": "video-hd",     # 720p @ 30fps -> Agent's video-hd (closest)
}


class AgentClientError(Exception):
    """Raised when Agent API communication fails."""

    pass


class AgentClient:
    """HTTP client for communicating with the Agent API.

    Handles connection management, health checks, and API calls
    to the Agent Pi running on port 8080.
    """

    DEFAULT_TIMEOUT = 10.0
    HEALTH_CHECK_INTERVAL = 5.0

    def __init__(self, agent_ip: str = DEFAULT_AGENT_IP, agent_port: int = DEFAULT_AGENT_PORT):
        """Initialize Agent client.

        SOW-094: Uses centralized config defaults.

        Args:
            agent_ip: Agent Pi IP address (default from config)
            agent_port: Agent API port (default from config)
        """
        self._agent_ip = agent_ip
        self._agent_port = agent_port
        self._base_url = f"http://{agent_ip}:{agent_port}/api/v1"
        self._last_health_check: Optional[float] = None
        self._last_health_status: Optional[dict[str, Any]] = None
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def base_url(self) -> str:
        """Get Agent API base URL."""
        return self._base_url

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self.DEFAULT_TIMEOUT,
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def health_check(self, force: bool = False) -> dict[str, Any]:
        """Check Agent health status.

        Args:
            force: Force fresh check, ignore cache

        Returns:
            dict: Agent health status

        Raises:
            AgentClientError: If health check fails
        """
        now = time.time()

        # Return cached result if recent
        if (
            not force
            and self._last_health_check is not None
            and now - self._last_health_check < self.HEALTH_CHECK_INTERVAL
            and self._last_health_status is not None
        ):
            return self._last_health_status

        try:
            client = await self._get_client()
            response = await client.get("/health")
            response.raise_for_status()

            self._last_health_check = now
            self._last_health_status = response.json()
            return self._last_health_status

        except httpx.ConnectError as e:
            raise AgentClientError(f"Cannot connect to Agent at {self._base_url}: {e}")
        except httpx.TimeoutException:
            raise AgentClientError(f"Agent health check timed out")
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Agent returned error: {e.response.status_code}")

    async def ping(self) -> float:
        """Ping Agent and return response time in milliseconds.

        Returns:
            float: Response time in ms

        Raises:
            AgentClientError: If ping fails
        """
        start = time.time()
        try:
            client = await self._get_client()
            response = await client.get("/health")
            response.raise_for_status()
            return (time.time() - start) * 1000
        except Exception as e:
            raise AgentClientError(f"Ping failed: {e}")

    async def start_iperf3_server(self, port: int) -> dict[str, Any]:
        """Start iperf3 server on Agent.

        Args:
            port: Port number (5201-5210)

        Returns:
            dict: Server start response

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/iperf3/start",
                json={"port": port},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Failed to start iperf3 server: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to start iperf3 server: {e}")

    async def stop_iperf3_server(self, port: int) -> dict[str, Any]:
        """Stop iperf3 server on Agent.

        Args:
            port: Port number

        Returns:
            dict: Server stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/iperf3/stop",
                json={"port": port},
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop iperf3 server: {e}")

    async def stop_all_iperf3_servers(self) -> dict[str, Any]:
        """Stop all iperf3 servers on Agent.

        Returns:
            dict: Stop all response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post("/iperf3/stop-all")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop iperf3 servers: {e}")

    async def get_iperf3_status(self) -> dict[str, Any]:
        """Get iperf3 server status from Agent.

        Returns:
            dict: Server status

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get("/iperf3/status")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get iperf3 status: {e}")

    # =========================================================================
    # SOW-055: One-Shot Server API Methods for RX Metrics Capture
    # =========================================================================

    async def start_oneshot_server(
        self,
        port: int,
        duration: int,
    ) -> dict[str, Any]:
        """Start one-shot iperf3 server on Agent for RX metrics capture.

        One-shot servers accept exactly one connection then exit,
        capturing JSON output for per-second RX metrics.

        Args:
            port: Port number (5201-5210)
            duration: Expected test duration in seconds

        Returns:
            dict: {server_id, port, status}

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/iperf3/start-oneshot",
                json={
                    "port": port,
                    "duration": duration,
                },
                timeout=15.0,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.text if e.response.content else str(e)
            raise AgentClientError(f"Failed to start one-shot server: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to start one-shot server: {e}")

    async def get_oneshot_results(
        self,
        server_id: str,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """Get RX metrics from completed one-shot server.

        Blocks until server completes (or timeout).

        Args:
            server_id: Server ID from start_oneshot_server response
            timeout: Max seconds to wait for results

        Returns:
            dict: {intervals, total_bytes, avg_throughput_mbps, duration_seconds}

        Raises:
            AgentClientError: If request fails or times out
        """
        try:
            client = await self._get_client()
            response = await client.get(
                f"/iperf3/oneshot-results/{server_id}",
                params={"timeout": timeout},
                timeout=timeout + 5.0,  # HTTP timeout > server wait timeout
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise AgentClientError(f"One-shot server {server_id} not found")
            elif e.response.status_code == 408:
                raise AgentClientError(f"Timeout waiting for one-shot server results")
            raise AgentClientError(f"Failed to get one-shot results: {e.response.text}")
        except httpx.TimeoutException:
            raise AgentClientError(f"HTTP timeout getting one-shot results")
        except Exception as e:
            raise AgentClientError(f"Failed to get one-shot results: {e}")

    async def get_oneshot_status(self, server_id: str) -> dict[str, Any]:
        """Get status of running one-shot server.

        Args:
            server_id: Server ID

        Returns:
            dict: {server_id, port, running, elapsed, timeout}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get(f"/iperf3/oneshot-status/{server_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise AgentClientError(f"One-shot server {server_id} not found")
            raise AgentClientError(f"Failed to get one-shot status: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to get one-shot status: {e}")

    async def cleanup_oneshot_servers(self) -> dict[str, Any]:
        """Cleanup orphaned one-shot servers on Agent.

        Returns:
            dict: {cleaned}

        Raises:
            AgentClientError: If cleanup fails
        """
        try:
            client = await self._get_client()
            response = await client.post("/iperf3/cleanup-oneshot")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to cleanup one-shot servers: {e}")

    async def start_test_session(
        self,
        test_type: str,
        duration_seconds: int,
        direction: str = "download",
        parallel_streams: int = 1,
        target_bandwidth: Optional[str] = None,
        port: int = 5201,
    ) -> dict[str, Any]:
        """Start a test session on Agent.

        Args:
            test_type: Type of test (throughput, latency, bidirectional)
            duration_seconds: Test duration
            direction: Traffic direction
            parallel_streams: Number of parallel streams
            target_bandwidth: Target bandwidth (optional)
            port: iperf3 port

        Returns:
            dict: Session start response

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/test/start",
                json={
                    "test_type": test_type,
                    "duration_seconds": duration_seconds,
                    "direction": direction,
                    "parallel_streams": parallel_streams,
                    "target_bandwidth": target_bandwidth,
                    "port": port,
                },
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Failed to start test session: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to start test session: {e}")

    async def get_test_status(self, session_id: str) -> dict[str, Any]:
        """Get test session status from Agent.

        Args:
            session_id: Test session ID

        Returns:
            dict: Session status

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get(f"/test/{session_id}/status")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get test status: {e}")

    async def stop_test_session(self, session_id: str) -> dict[str, Any]:
        """Stop a test session on Agent.

        Args:
            session_id: Test session ID

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/test/{session_id}/stop")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop test session: {e}")

    # =========================================================================
    # SOW-040: Video Validation API Methods
    # =========================================================================

    async def start_video_receiver(
        self,
        port: int,
        duration: int,
        profile: str,
        mode: str = "realtime",  # SOW-041: "realtime" | "deferred"
    ) -> dict[str, Any]:
        """Start video receiver on Agent.

        Args:
            port: UDP port for video stream (5210-5219)
            duration: Expected duration in seconds
            profile: Video profile (video-hd, video-4k30, video-4k60, video-1080p30, etc.)
            mode: "realtime" for live decode, "deferred" for buffer-to-disk (SOW-041)

        Returns:
            dict: {receiver_id, status, port, mode}

        Raises:
            AgentClientError: If start fails
        """
        try:
            # SOW-049: Map frontend profile to Agent profile
            agent_profile = VIDEO_PROFILE_MAP.get(profile, profile)
            if profile != agent_profile:
                logger.debug(f"Mapped video profile {profile} -> {agent_profile}")

            client = await self._get_client()
            response = await client.post(
                "/video/start-receiver",
                json={
                    "port": port,
                    "duration": duration,
                    "profile": agent_profile,
                    "mode": mode,
                },
                timeout=30.0,  # Longer timeout for receiver startup
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.json() if e.response.content else str(e)
            raise AgentClientError(f"Failed to start video receiver: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to start video receiver: {e}")

    async def get_video_results(
        self,
        receiver_id: str,
        frames_sent: int,
    ) -> dict[str, Any]:
        """Get video validation results from Agent.

        Args:
            receiver_id: Receiver session ID
            frames_sent: Number of frames sent by sender

        Returns:
            dict: Video validation metrics

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                f"/video/{receiver_id}/results",
                json={"frames_sent": frames_sent},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Failed to get video results: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to get video results: {e}")

    async def stop_video_receiver(self, receiver_id: str) -> dict[str, Any]:
        """Stop video receiver on Agent.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/video/{receiver_id}/stop")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop video receiver: {e}")

    async def stop_all_video_receivers(self) -> dict[str, Any]:
        """Stop all video receivers on Agent.

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post("/video/stop-all")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop video receivers: {e}")

    async def get_video_status(self) -> dict[str, Any]:
        """Get video receiver status from Agent.

        Returns:
            dict: {receivers, available_ports, ffmpeg_installed}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get("/video/status")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get video status: {e}")

    # =========================================================================
    # SOW-041: Deferred Video Analysis API Methods
    # =========================================================================

    async def get_storage_info(self) -> dict[str, Any]:
        """Get available storage for video buffering.

        Returns:
            dict: {available_bytes, usable_bytes, temp_path, min_reserved_bytes}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get("/system/storage")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get storage info: {e}")

    async def cleanup_storage(self) -> dict[str, Any]:
        """Clean up all video buffer files on Agent.

        Returns:
            dict: {bytes_freed, files_deleted}

        Raises:
            AgentClientError: If cleanup fails
        """
        try:
            client = await self._get_client()
            response = await client.delete("/system/storage/cleanup")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to cleanup storage: {e}")

    async def start_video_analysis(self, receiver_id: str) -> dict[str, Any]:
        """Start analysis of buffered video file.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: {receiver_id, status, buffer_size_bytes, frames_total}

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                f"/video/{receiver_id}/analyze",
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.json() if e.response.content else str(e)
            raise AgentClientError(f"Failed to start video analysis: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to start video analysis: {e}")

    async def get_video_analysis_progress(self, receiver_id: str) -> dict[str, Any]:
        """Get video analysis progress.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: {receiver_id, status, frames_processed, frames_total, percent, error}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get(f"/video/{receiver_id}/analyze/progress")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get analysis progress: {e}")

    async def retry_video_analysis(self, receiver_id: str) -> dict[str, Any]:
        """Retry failed video analysis.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: {receiver_id, status, buffer_size_bytes, frames_total}

        Raises:
            AgentClientError: If retry fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/video/{receiver_id}/analyze/retry")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.json() if e.response.content else str(e)
            raise AgentClientError(f"Failed to retry video analysis: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to retry video analysis: {e}")

    async def skip_video_analysis(self, receiver_id: str) -> dict[str, Any]:
        """Skip video analysis and return partial/no results.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: {receiver_id, status, frames_processed, frames_total}

        Raises:
            AgentClientError: If skip fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/video/{receiver_id}/analyze/skip")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to skip video analysis: {e}")

    async def delete_video_buffer(self, receiver_id: str) -> dict[str, Any]:
        """Delete video buffer file and free storage.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: {receiver_id, bytes_freed}

        Raises:
            AgentClientError: If delete fails
        """
        try:
            client = await self._get_client()
            response = await client.delete(f"/video/{receiver_id}/buffer")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to delete video buffer: {e}")

    # =========================================================================
    # SOW-044: RS485 Serial Traffic API Methods
    # =========================================================================

    async def start_rs485_responder(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> dict[str, Any]:
        """Start RS485 responder on Agent.

        Args:
            port: TCP port for RS485 traffic (5220-5229)
            duration: Expected duration in seconds
            profile: RS485 profile (rs485-slow, rs485-standard, rs485-fast)

        Returns:
            dict: {responder_id, status, port, profile}

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/rs485/start-responder",
                json={
                    "port": port,
                    "duration": duration,
                    "profile": profile,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.json() if e.response.content else str(e)
            raise AgentClientError(f"Failed to start RS485 responder: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to start RS485 responder: {e}")

    async def get_rs485_results(
        self,
        responder_id: str,
        commands_sent: int,
    ) -> dict[str, Any]:
        """Get RS485 validation results from Agent.

        Args:
            responder_id: Responder session ID
            commands_sent: Number of commands sent by sender

        Returns:
            dict: RS485 validation metrics

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get(
                f"/rs485/{responder_id}/results",
                params={"commands_sent": commands_sent},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Failed to get RS485 results: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to get RS485 results: {e}")

    async def stop_rs485_responder(self, responder_id: str) -> dict[str, Any]:
        """Stop RS485 responder on Agent.

        Args:
            responder_id: Responder session ID

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/rs485/{responder_id}/stop")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop RS485 responder: {e}")

    async def stop_all_rs485_responders(self) -> dict[str, Any]:
        """Stop all RS485 responders on Agent.

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post("/rs485/stop-all")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop RS485 responders: {e}")

    async def get_rs485_status(self) -> dict[str, Any]:
        """Get RS485 responder status from Agent.

        Returns:
            dict: {responders, available_ports}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get("/rs485/status")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get RS485 status: {e}")

    async def stop_rs485_responder_by_port(self, port: int) -> dict[str, Any]:
        """Stop RS485 responder by port number (SOW-046: Pre-cleanup support).

        Args:
            port: Port number to stop responder on

        Returns:
            dict: {status, port}

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/rs485/stop-by-port/{port}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop RS485 responder by port: {e}")

    # =========================================================================
    # SOW-045: Lidar Traffic Simulation API Methods
    # =========================================================================

    async def start_lidar_validator(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> dict[str, Any]:
        """Start Lidar validator on Agent.

        Args:
            port: UDP port for Lidar traffic (5230-5239)
            duration: Expected duration in seconds
            profile: Lidar profile (lidar-vlp16, lidar-vlp32, lidar-os1-64)

        Returns:
            dict: {validator_id, status, port, profile}

        Raises:
            AgentClientError: If start fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                "/lidar/start-validator",
                json={
                    "port": port,
                    "duration": duration,
                    "profile": profile,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = e.response.json() if e.response.content else str(e)
            raise AgentClientError(f"Failed to start Lidar validator: {error_detail}")
        except Exception as e:
            raise AgentClientError(f"Failed to start Lidar validator: {e}")

    async def get_lidar_results(
        self,
        validator_id: str,
        packets_sent: int,
    ) -> dict[str, Any]:
        """Get Lidar validation results from Agent.

        Args:
            validator_id: Validator session ID
            packets_sent: Number of packets sent by sender

        Returns:
            dict: Lidar validation metrics

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.post(
                f"/lidar/{validator_id}/results",
                json={"packets_sent": packets_sent},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"Failed to get Lidar results: {e.response.text}")
        except Exception as e:
            raise AgentClientError(f"Failed to get Lidar results: {e}")

    async def stop_lidar_validator(self, validator_id: str) -> dict[str, Any]:
        """Stop Lidar validator on Agent.

        Args:
            validator_id: Validator session ID

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/lidar/{validator_id}/stop")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop Lidar validator: {e}")

    async def stop_all_lidar_validators(self) -> dict[str, Any]:
        """Stop all Lidar validators on Agent.

        Returns:
            dict: Stop response

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post("/lidar/stop-all")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop Lidar validators: {e}")

    async def get_lidar_status(self) -> dict[str, Any]:
        """Get Lidar validator status from Agent.

        Returns:
            dict: {validators, available_ports}

        Raises:
            AgentClientError: If request fails
        """
        try:
            client = await self._get_client()
            response = await client.get("/lidar/status")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to get Lidar status: {e}")

    async def stop_lidar_validator_by_port(self, port: int) -> dict[str, Any]:
        """Stop Lidar validator by port number (SOW-046: Pre-cleanup support).

        Args:
            port: Port number to stop validator on

        Returns:
            dict: {status, port}

        Raises:
            AgentClientError: If stop fails
        """
        try:
            client = await self._get_client()
            response = await client.post(f"/lidar/stop-by-port/{port}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise AgentClientError(f"Failed to stop Lidar validator by port: {e}")


# Singleton instance
_agent_client: Optional[AgentClient] = None


def get_agent_client() -> AgentClient:
    """Get global Agent client instance.

    Returns:
        AgentClient: Singleton client instance
    """
    global _agent_client
    if _agent_client is None:
        _agent_client = AgentClient()
    return _agent_client
