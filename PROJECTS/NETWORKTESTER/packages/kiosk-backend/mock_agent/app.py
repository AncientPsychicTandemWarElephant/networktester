"""Mock Agent API application."""

import asyncio
import random
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .config import get_config
from .iperf3_simulator import generate_iperf3_result

app = FastAPI(title="Mock Agent API")


class Iperf3StartRequest(BaseModel):
    """Request to start iperf3 server."""

    port: int = 5201


class ScanRequest(BaseModel):
    """Device scan request."""

    targets: list[str] = []


async def _simulate_latency() -> None:
    """Add realistic network latency."""
    config = get_config()
    delay = config.base_latency_ms + random.randint(0, config.latency_variance_ms)
    await asyncio.sleep(delay / 1000)


def _should_fail() -> bool:
    """Determine if request should fail based on config."""
    config = get_config()
    return random.random() < config.failure_rate


@app.get("/api/v1/health")
async def health():
    """Mock health endpoint."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=503, detail="Service unavailable")
    return {
        "status": "healthy",
        "version": "1.0.0-mock",
        "uptime_seconds": random.randint(1000, 100000),
        "iperf3_servers": 3,
    }


@app.post("/api/v1/iperf3/start")
async def start_iperf3(request: Iperf3StartRequest):
    """Mock iperf3 test start."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=500, detail="Failed to start iperf3")

    return {
        "session_id": f"mock-{uuid.uuid4().hex[:8]}",
        "port": request.port,
        "status": "running",
    }


@app.get("/api/v1/iperf3/result/{session_id}")
async def get_iperf3_result(session_id: str):
    """Mock iperf3 result."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=500, detail="Test failed")

    return generate_iperf3_result()


@app.post("/api/v1/devices/scan")
async def scan_devices(request: ScanRequest):
    """Mock device scan."""
    await _simulate_latency()

    devices = []
    for target in request.targets:
        devices.append({
            "ip": target,
            "online": not _should_fail(),
            "ping_ms": round(random.uniform(0.5, 5.0), 1),
        })

    return {
        "devices": devices,
        "unknown_devices": [],
        "duration_ms": random.randint(1500, 3000),
    }


@app.post("/api/v1/iperf3/stop/{port}")
async def stop_iperf3(port: int):
    """Mock stop iperf3 server."""
    await _simulate_latency()
    return {"status": "stopped", "port": port}
