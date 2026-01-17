"""
Tests for health check endpoints.
"""

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Test health check endpoints."""
    
    def test_basic_health_check(self, client: TestClient):
        """Test basic health check endpoint."""
        response = client.get("/api/v1/health/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data
        assert "uptime_seconds" in data
        
        assert data["status"] == "healthy"
        assert data["version"] == "7.0.0"
        assert isinstance(data["uptime_seconds"], (int, float))
    
    def test_detailed_health_check(self, client: TestClient):
        """Test detailed health check endpoint."""
        response = client.get("/api/v1/health/detailed")
        
        assert response.status_code == 200
        data = response.json()
        
        # Basic fields
        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data
        assert "uptime_seconds" in data
        
        # Additional detailed fields
        assert "services" in data
        assert "system_info" in data
        
        # Services health
        services = data["services"]
        assert "database" in services
        assert "redis" in services
        
        # System info
        system_info = data["system_info"]
        assert isinstance(system_info, dict)
    
    def test_liveness_probe(self, client: TestClient):
        """Test Kubernetes liveness probe endpoint."""
        response = client.get("/api/v1/health/liveness")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert "timestamp" in data
        assert data["status"] == "alive"
    
    def test_readiness_probe(self, client: TestClient):
        """Test Kubernetes readiness probe endpoint."""
        response = client.get("/api/v1/health/readiness")
        
        # This might fail in test environment due to missing Redis/DB
        # But we test the endpoint structure
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        
        if response.status_code == 200:
            assert data["status"] == "ready"
            assert "services" in data
        else:
            # Service unavailable is acceptable in test environment
            assert response.status_code == 503


@pytest.mark.integration
class TestHealthIntegration:
    """Integration tests for health endpoints."""
    
    @pytest.mark.slow
    def test_health_with_services(self, client: TestClient):
        """Test health checks with actual services."""
        # This would test with real Redis/DB connections
        # Skip in unit tests, run in integration environment
        pytest.skip("Integration test - requires actual services")
    
    def test_health_performance(self, client: TestClient):
        """Test health check response time."""
        import time
        
        start_time = time.time()
        response = client.get("/api/v1/health/")
        end_time = time.time()
        
        assert response.status_code == 200
        
        # Health check should be fast (under 100ms)
        response_time = (end_time - start_time) * 1000
        assert response_time < 100, f"Health check too slow: {response_time}ms"