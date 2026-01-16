"""
SOW-102: Unit tests for agent domain clients.

Tests for CoreAgentClient, Iperf3Client, VideoClient, and SerialClient.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from src.services.agent import (
    BaseAgentClient,
    AgentClientError,
    get_agent_url,
    CoreAgentClient,
    Iperf3Client,
    VideoClient,
    VideoProfile,
    SerialClient,
    AgentClient,
    get_agent_client,
    close_agent_client,
)


# ============================================================================
# Base Client Tests
# ============================================================================

class TestBaseAgentClient:
    """Tests for BaseAgentClient shared functionality."""

    def test_get_agent_url_default(self):
        """Test default agent URL."""
        with patch.dict('os.environ', {}, clear=True):
            url = get_agent_url()
            assert url == "http://10.42.0.51:8080"

    def test_get_agent_url_from_env(self):
        """Test agent URL from environment."""
        with patch.dict('os.environ', {'AGENT_URL': 'http://custom:9000'}):
            url = get_agent_url()
            assert url == "http://custom:9000"

    def test_base_client_custom_url(self):
        """Test BaseAgentClient with custom URL."""
        client = CoreAgentClient("http://custom:8080")
        assert client._base_url == "http://custom:8080"

    @pytest.mark.asyncio
    async def test_close_client(self):
        """Test closing the HTTP client."""
        client = CoreAgentClient()
        # Force client creation
        mock_client = AsyncMock()
        mock_client.is_closed = False
        client._client = mock_client

        await client.close()

        mock_client.aclose.assert_called_once()
        assert client._client is None


# ============================================================================
# CoreAgentClient Tests
# ============================================================================

class TestCoreAgentClient:
    """Tests for CoreAgentClient."""

    @pytest.mark.asyncio
    async def test_ping_success(self):
        """Test ping returns True on successful response."""
        client = CoreAgentClient()

        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.ping()

        assert result is True
        mock_get.assert_called_once_with("/ping")

    @pytest.mark.asyncio
    async def test_ping_failure(self):
        """Test ping returns False on error."""
        client = CoreAgentClient()

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = AgentClientError("Connection refused")
            result = await client.ping()

        assert result is False

    @pytest.mark.asyncio
    async def test_get_health_no_cache(self):
        """Test get_health without caching."""
        client = CoreAgentClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "healthy"}

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.get_health(use_cache=False)

        assert result == {"status": "healthy"}
        mock_get.assert_called_once_with("/health")

    @pytest.mark.asyncio
    async def test_get_health_with_cache(self):
        """Test get_health uses cache when valid."""
        client = CoreAgentClient()
        client._cached_health = {"status": "cached"}

        from datetime import datetime
        client._last_health_check = datetime.now()

        result = await client.get_health(use_cache=True)

        assert result == {"status": "cached"}

    @pytest.mark.asyncio
    async def test_reset(self):
        """Test reset endpoint."""
        client = CoreAgentClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "reset_complete"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.reset()

        assert result == {"status": "reset_complete"}
        mock_post.assert_called_once_with("/reset")


# ============================================================================
# Iperf3Client Tests
# ============================================================================

class TestIperf3Client:
    """Tests for Iperf3Client."""

    @pytest.mark.asyncio
    async def test_start_server(self):
        """Test start_server with parameters."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5201, "status": "running"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_server(port=5201, protocol="tcp", timeout=30)

        assert result == {"port": 5201, "status": "running"}
        mock_post.assert_called_once_with(
            "/iperf3/server/start",
            json={"port": 5201, "protocol": "tcp", "timeout": 30}
        )

    @pytest.mark.asyncio
    async def test_stop_server(self):
        """Test stop_server endpoint."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5201, "status": "stopped"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.stop_server(port=5201)

        assert result == {"port": 5201, "status": "stopped"}
        mock_post.assert_called_once_with("/iperf3/server/5201/stop")

    @pytest.mark.asyncio
    async def test_get_server_status(self):
        """Test get_server_status endpoint."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5201, "status": "running", "connections": 0}

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.get_server_status(port=5201)

        assert result == {"port": 5201, "status": "running", "connections": 0}
        mock_get.assert_called_once_with("/iperf3/server/5201/status")

    @pytest.mark.asyncio
    async def test_get_all_servers(self):
        """Test get_all_servers endpoint."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = [{"port": 5201}, {"port": 5202}]

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.get_all_servers()

        assert result == [{"port": 5201}, {"port": 5202}]
        mock_get.assert_called_once_with("/iperf3/servers")

    @pytest.mark.asyncio
    async def test_stop_all_servers(self):
        """Test stop_all_servers endpoint."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = {"stopped": 2}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.stop_all_servers()

        assert result == {"stopped": 2}
        mock_post.assert_called_once_with("/iperf3/servers/stop-all")

    @pytest.mark.asyncio
    async def test_start_one_shot_rx(self):
        """Test start_one_shot_rx endpoint."""
        client = Iperf3Client()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5201, "duration": 10}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_one_shot_rx(port=5201, duration=10, protocol="udp")

        assert result == {"port": 5201, "duration": 10}
        mock_post.assert_called_once_with(
            "/iperf3/one-shot-rx",
            json={"port": 5201, "duration": 10, "protocol": "udp"}
        )


# ============================================================================
# VideoClient Tests
# ============================================================================

class TestVideoClient:
    """Tests for VideoClient."""

    def test_profile_mapping(self):
        """Test frontend to backend profile mapping."""
        client = VideoClient()

        assert client._resolve_profile("video-hd") == "hd_30fps"
        assert client._resolve_profile("video-hd-60") == "hd_60fps"
        assert client._resolve_profile("video-fhd") == "fhd_30fps"
        assert client._resolve_profile("video-fhd-60") == "fhd_60fps"
        assert client._resolve_profile("video-uhd") == "uhd_30fps"
        # Default fallback
        assert client._resolve_profile("unknown") == "hd_30fps"

    @pytest.mark.asyncio
    async def test_start_validation(self):
        """Test start_validation with profile resolution."""
        client = VideoClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5230, "status": "validating"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_validation(port=5230, profile="video-fhd", duration=10)

        assert result == {"port": 5230, "status": "validating"}
        mock_post.assert_called_once_with(
            "/video/validate/start",
            json={"port": 5230, "profile": "fhd_30fps", "duration": 10}
        )

    @pytest.mark.asyncio
    async def test_stop_validation(self):
        """Test stop_validation endpoint."""
        client = VideoClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5230, "status": "stopped"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.stop_validation(port=5230)

        assert result == {"port": 5230, "status": "stopped"}
        mock_post.assert_called_once_with("/video/validate/5230/stop")

    @pytest.mark.asyncio
    async def test_start_deferred_analysis(self):
        """Test start_deferred_analysis endpoint."""
        client = VideoClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"session_id": "test-123", "status": "queued"}

        segments = [{"start": 0, "end": 10}]

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_deferred_analysis(
                session_id="test-123",
                segments=segments
            )

        assert result == {"session_id": "test-123", "status": "queued"}
        mock_post.assert_called_once_with(
            "/video/deferred/start",
            json={"session_id": "test-123", "segments": segments}
        )


# ============================================================================
# SerialClient Tests
# ============================================================================

class TestSerialClient:
    """Tests for SerialClient (RS485 and Lidar operations)."""

    @pytest.mark.asyncio
    async def test_start_rs485_responder(self):
        """Test start_rs485_responder with parameters."""
        client = SerialClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5220, "status": "running"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_rs485_responder(
                port=5220,
                baud_rate=115200,
                response_delay_ms=5
            )

        assert result == {"port": 5220, "status": "running"}
        mock_post.assert_called_once_with(
            "/rs485/responder/start",
            json={"port": 5220, "baud_rate": 115200, "response_delay_ms": 5}
        )

    @pytest.mark.asyncio
    async def test_stop_rs485_responder(self):
        """Test stop_rs485_responder endpoint."""
        client = SerialClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5220, "status": "stopped"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.stop_rs485_responder(port=5220)

        assert result == {"port": 5220, "status": "stopped"}
        mock_post.assert_called_once_with("/rs485/responder/5220/stop")

    @pytest.mark.asyncio
    async def test_start_lidar_simulator(self):
        """Test start_lidar_simulator with parameters."""
        client = SerialClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5230, "status": "running"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.start_lidar_simulator(
                port=5230,
                profile="lidar-vlp16",
                rotation_hz=20
            )

        assert result == {"port": 5230, "status": "running"}
        mock_post.assert_called_once_with(
            "/lidar/simulator/start",
            json={"port": 5230, "profile": "lidar-vlp16", "rotation_hz": 20}
        )

    @pytest.mark.asyncio
    async def test_stop_lidar_simulator(self):
        """Test stop_lidar_simulator endpoint."""
        client = SerialClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {"port": 5230, "status": "stopped"}

        with patch.object(client, '_post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.stop_lidar_simulator(port=5230)

        assert result == {"port": 5230, "status": "stopped"}
        mock_post.assert_called_once_with("/lidar/simulator/5230/stop")

    @pytest.mark.asyncio
    async def test_get_lidar_metrics(self):
        """Test get_lidar_metrics endpoint."""
        client = SerialClient()

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "port": 5230,
            "packets_sent": 1000,
            "bytes_sent": 1248000
        }

        with patch.object(client, '_get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.get_lidar_metrics(port=5230)

        assert result["packets_sent"] == 1000
        mock_get.assert_called_once_with("/lidar/5230/metrics")


# ============================================================================
# Unified AgentClient Facade Tests
# ============================================================================

class TestAgentClient:
    """Tests for unified AgentClient facade."""

    def test_client_properties(self):
        """Test that domain clients are accessible via properties."""
        client = AgentClient()

        assert isinstance(client.core, CoreAgentClient)
        assert isinstance(client.iperf3, Iperf3Client)
        assert isinstance(client.video, VideoClient)
        assert isinstance(client.serial, SerialClient)

    def test_client_custom_url(self):
        """Test that custom URL is passed to all domain clients."""
        client = AgentClient("http://custom:9000")

        assert client._core._base_url == "http://custom:9000"
        assert client._iperf3._base_url == "http://custom:9000"
        assert client._video._base_url == "http://custom:9000"
        assert client._serial._base_url == "http://custom:9000"

    @pytest.mark.asyncio
    async def test_client_close(self):
        """Test close calls close on all domain clients."""
        client = AgentClient()

        # Mock the close method on each domain client
        client._core.close = AsyncMock()
        client._iperf3.close = AsyncMock()
        client._video.close = AsyncMock()
        client._serial.close = AsyncMock()

        await client.close()

        client._core.close.assert_called_once()
        client._iperf3.close.assert_called_once()
        client._video.close.assert_called_once()
        client._serial.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_convenience_methods(self):
        """Test backwards-compatible convenience methods."""
        client = AgentClient()
        client._core.ping = AsyncMock(return_value=True)
        client._core.get_health = AsyncMock(return_value={"status": "ok"})
        client._core.reset = AsyncMock(return_value={"status": "reset"})

        assert await client.ping() is True
        assert await client.get_health() == {"status": "ok"}
        assert await client.reset() == {"status": "reset"}


# ============================================================================
# Singleton Accessor Tests
# ============================================================================

class TestSingletonAccessor:
    """Tests for singleton accessor pattern."""

    @pytest.mark.asyncio
    async def test_get_agent_client_singleton(self):
        """Test that get_agent_client returns singleton."""
        # Reset global state
        import src.services.agent.client as client_module
        client_module._client = None

        client1 = get_agent_client()
        client2 = get_agent_client()

        assert client1 is client2

    @pytest.mark.asyncio
    async def test_close_agent_client(self):
        """Test close_agent_client clears singleton."""
        import src.services.agent.client as client_module

        # Create a client
        client_module._client = None
        client = get_agent_client()

        # Mock close
        client.close = AsyncMock()

        await close_agent_client()

        assert client_module._client is None
        client.close.assert_called_once()
