"""Mock Agent API FastAPI application."""

import asyncio
import random
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .config import MockAgentConfig, SCENARIOS
from .iperf3_simulator import generate_iperf3_result, generate_iperf3_error

# Global configuration
_config = MockAgentConfig()

app = FastAPI(
    title="Mock Agent API",
    description="Mock API for testing NetworkTester without physical Agent Pi",
    version="1.0.0-mock",
)


def configure_mock(config: Optional[MockAgentConfig] = None, scenario: Optional[str] = None):
    """Configure the mock agent behavior.

    Args:
        config: Direct configuration object
        scenario: Scenario name to load from presets
    """
    global _config
    if scenario:
        _config = SCENARIOS[scenario]
    elif config:
        _config = config
    else:
        _config = MockAgentConfig()


async def _simulate_latency():
    """Add realistic network latency to responses."""
    delay = _config.base_latency_ms + random.randint(0, _config.latency_variance_ms)
    await asyncio.sleep(delay / 1000)


def _should_fail() -> bool:
    """Determine if the request should fail based on configuration."""
    return random.random() < _config.failure_rate


def _should_timeout() -> bool:
    """Determine if the request should timeout."""
    return random.random() < _config.timeout_rate


# Request/Response models
class Iperf3StartRequest(BaseModel):
    """Request to start an iperf3 test."""
    port: Optional[int] = 5201
    duration: Optional[int] = 10
    protocol: Optional[str] = "tcp"
    parallel: Optional[int] = 1


class Iperf3StartResponse(BaseModel):
    """Response from starting an iperf3 test."""
    session_id: str
    port: int
    status: str


class ScanRequest(BaseModel):
    """Request to scan for devices."""
    targets: Optional[list] = None
    timeout_ms: Optional[int] = 5000


# API Endpoints
@app.get("/api/v1/health")
async def health():
    """Mock health endpoint."""
    await _simulate_latency()

    if _should_timeout():
        await asyncio.sleep(30)  # Simulate timeout

    if _should_fail():
        raise HTTPException(status_code=503, detail="Service unavailable")

    return {
        "status": "healthy",
        "version": "1.0.0-mock",
        "uptime_seconds": random.randint(1000, 100000),
        "iperf3_servers": 3,
        "scenario": _config.scenario,
    }


@app.post("/api/v1/iperf3/start", response_model=Iperf3StartResponse)
async def start_iperf3(request: Iperf3StartRequest):
    """Mock iperf3 test start."""
    await _simulate_latency()

    if _should_fail():
        raise HTTPException(status_code=500, detail="Failed to start iperf3 server")

    session_id = f"mock-{uuid.uuid4().hex[:8]}"
    return Iperf3StartResponse(
        session_id=session_id,
        port=request.port or 5201,
        status="running",
    )


@app.get("/api/v1/iperf3/result/{session_id}")
async def get_iperf3_result(session_id: str, duration: int = 10, protocol: str = "tcp"):
    """Mock iperf3 result retrieval."""
    await _simulate_latency()

    if _should_fail():
        error = generate_iperf3_error("connection_refused")
        raise HTTPException(status_code=500, detail=error["error"])

    return generate_iperf3_result(
        config=_config,
        duration_seconds=duration,
        protocol=protocol,
    )


@app.post("/api/v1/iperf3/stop/{session_id}")
async def stop_iperf3(session_id: str):
    """Mock iperf3 stop."""
    await _simulate_latency()

    if _should_fail():
        raise HTTPException(status_code=500, detail="Failed to stop iperf3")

    return {"status": "stopped", "session_id": session_id}


@app.post("/api/v1/devices/scan")
async def scan_devices(request: ScanRequest):
    """Mock device scan."""
    await _simulate_latency()

    if _should_fail():
        raise HTTPException(status_code=500, detail="Scan failed")

    # Import here to avoid circular dependency
    from ..tests.factories.device_factory import DeviceFactory

    # Choose device list based on scenario
    if _config.scenario == "happy_path":
        devices = DeviceFactory.all_online()
    elif _config.scenario == "degraded":
        devices = DeviceFactory.degraded_network()
    elif _config.scenario == "failing":
        devices = DeviceFactory.some_offline(offline_count=5)
    else:
        devices = DeviceFactory.all_online()

    return {
        "devices": [d.__dict__ for d in devices],
        "unknown_devices": [],
        "duration_ms": random.randint(1500, 3000),
    }


@app.get("/api/v1/system/info")
async def system_info():
    """Mock system information."""
    await _simulate_latency()

    return {
        "hostname": "mock-agent-pi",
        "ip_address": "10.42.0.51",
        "platform": "Linux",
        "python_version": "3.11.0",
        "cpu_percent": random.uniform(5, 30),
        "memory_percent": random.uniform(20, 50),
        "disk_percent": random.uniform(10, 40),
    }


@app.post("/api/v1/config/scenario/{scenario_name}")
async def set_scenario(scenario_name: str):
    """Change the mock scenario at runtime."""
    if scenario_name not in SCENARIOS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown scenario: {scenario_name}. Available: {list(SCENARIOS.keys())}",
        )
    configure_mock(scenario=scenario_name)
    return {"status": "ok", "scenario": scenario_name}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
