"""Integration tests for Mock Agent API."""

import pytest
from fastapi.testclient import TestClient

from mock_agent.app import app
from mock_agent.config import set_config, MockAgentConfig


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_config():
    """Reset config before each test."""
    set_config(MockAgentConfig())
    yield


class TestMockAgentHealth:
    """Tests for health endpoint."""

    def test_health_returns_healthy(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data

    def test_health_fails_with_high_failure_rate(self, client):
        """Test health fails when failure rate is 100%."""
        set_config(MockAgentConfig(failure_rate=1.0))

        response = client.get("/api/v1/health")

        assert response.status_code == 503


class TestMockAgentIperf3:
    """Tests for iperf3 endpoints."""

    def test_start_iperf3_returns_session(self, client):
        """Test starting iperf3 returns session ID."""
        response = client.post(
            "/api/v1/iperf3/start",
            json={"port": 5201},
        )

        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert data["status"] == "running"

    def test_get_result_returns_throughput(self, client):
        """Test getting iperf3 result returns throughput data."""
        response = client.get("/api/v1/iperf3/result/test-session")

        assert response.status_code == 200
        data = response.json()
        assert "intervals" in data
        assert "end" in data

    def test_stop_iperf3_returns_stopped(self, client):
        """Test stopping iperf3 returns stopped status."""
        response = client.post("/api/v1/iperf3/stop/5201")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "stopped"


class TestMockAgentDeviceScan:
    """Tests for device scan endpoint."""

    def test_scan_returns_devices(self, client):
        """Test device scan returns device list."""
        response = client.post(
            "/api/v1/devices/scan",
            json={"targets": ["10.42.0.1", "10.42.0.10"]},
        )

        assert response.status_code == 200
        data = response.json()
        assert "devices" in data
        assert len(data["devices"]) == 2
