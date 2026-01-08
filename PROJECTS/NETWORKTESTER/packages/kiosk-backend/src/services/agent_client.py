"""HTTP client for Agent API communication."""

import logging
import time
from typing import Optional, Any

import httpx

logger = logging.getLogger(__name__)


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

    def __init__(self, agent_ip: str = "10.42.0.51", agent_port: int = 8080):
        """Initialize Agent client.

        Args:
            agent_ip: Agent Pi IP address
            agent_port: Agent API port
        """
        self._agent_ip = agent_ip
        self._agent_port = agent_port
        self._base_url = f"http://{agent_ip}:{agent_port}"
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
