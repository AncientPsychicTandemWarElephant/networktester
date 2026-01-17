# SOW-102: AgentClient Domain Split

## Overview
Split the monolithic 1,008-line AgentClient service into domain-specific clients for improved maintainability and cohesion.

## Problem Statement
The `AgentClient` class at `packages/kiosk-backend/src/services/agent_client.py` has:

- **1,008 lines** of code
- **42 public methods** covering 6 different domains
- **Poor cohesion** - unrelated functionality mixed together
- **Difficult testing** - hard to mock/test specific functionality
- **Difficult navigation** - finding related methods is challenging

## Current Structure (42 Methods, 6 Domains)

| Domain | Methods | Lines | Purpose |
|--------|---------|-------|---------|
| Core Connection | 6 | 131 | Client lifecycle, health, pings |
| iperf3 Management | 6 | 196 | Server start/stop, status |
| One-Shot Servers | 4 | 135 | RX metrics capture |
| Test Sessions | 3 | 95 | Generic test orchestration |
| Video Validation | 11 | 283 | Video streaming, deferred analysis |
| RS485/Lidar | 12 | 316 | Serial/Lidar simulation |

## Proposed Architecture

### Base Client Class
```python
# src/services/agent/base_client.py
from abc import ABC
import httpx
from typing import Optional
from ..config.loader import get_agent_url

class BaseAgentClient(ABC):
    """Base class for agent client implementations."""

    def __init__(self, base_url: Optional[str] = None):
        self._base_url = base_url or get_agent_url()
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=10.0,
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with error handling."""
        client = await self._get_client()
        try:
            response = await client.request(method, path, **kwargs)
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            raise AgentClientError(f"HTTP {e.response.status_code}: {path}") from e
        except httpx.RequestError as e:
            raise AgentClientError(f"Request failed: {path}") from e

    async def close(self):
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
```

### Domain Client 1: CoreAgentClient
```python
# src/services/agent/core_client.py
from .base_client import BaseAgentClient
from datetime import datetime
from typing import Optional

class CoreAgentClient(BaseAgentClient):
    """Core agent connectivity and health operations."""

    _last_health_check: Optional[datetime] = None
    _cached_health: Optional[dict] = None
    HEALTH_CACHE_TTL = 5.0  # seconds

    async def ping(self) -> bool:
        """Check if agent is reachable."""
        try:
            response = await self._request("GET", "/ping")
            return response.status_code == 200
        except AgentClientError:
            return False

    async def get_health(self, use_cache: bool = True) -> dict:
        """Get agent health status with optional caching."""
        now = datetime.now()

        if use_cache and self._cached_health and self._last_health_check:
            elapsed = (now - self._last_health_check).total_seconds()
            if elapsed < self.HEALTH_CACHE_TTL:
                return self._cached_health

        response = await self._request("GET", "/health")
        self._cached_health = response.json()
        self._last_health_check = now
        return self._cached_health

    async def get_system_info(self) -> dict:
        """Get agent system information."""
        response = await self._request("GET", "/system/info")
        return response.json()

    async def reset(self) -> dict:
        """Reset agent state."""
        response = await self._request("POST", "/reset")
        return response.json()
```

### Domain Client 2: Iperf3Client
```python
# src/services/agent/iperf3_client.py
from .base_client import BaseAgentClient
from typing import Optional

class Iperf3Client(BaseAgentClient):
    """iperf3 server management operations."""

    async def start_server(
        self,
        port: int,
        protocol: str = "tcp",
        timeout: int = 30
    ) -> dict:
        """Start iperf3 server on specified port."""
        response = await self._request(
            "POST",
            "/iperf3/server/start",
            json={"port": port, "protocol": protocol, "timeout": timeout}
        )
        return response.json()

    async def stop_server(self, port: int) -> dict:
        """Stop iperf3 server on specified port."""
        response = await self._request(
            "POST",
            f"/iperf3/server/{port}/stop"
        )
        return response.json()

    async def get_server_status(self, port: int) -> dict:
        """Get iperf3 server status."""
        response = await self._request("GET", f"/iperf3/server/{port}/status")
        return response.json()

    async def get_all_servers(self) -> list[dict]:
        """Get all running iperf3 servers."""
        response = await self._request("GET", "/iperf3/servers")
        return response.json()

    async def stop_all_servers(self) -> dict:
        """Stop all iperf3 servers."""
        response = await self._request("POST", "/iperf3/servers/stop-all")
        return response.json()

    async def start_one_shot_rx(
        self,
        port: int,
        duration: int,
        protocol: str = "udp"
    ) -> dict:
        """Start one-shot RX server for metrics capture."""
        response = await self._request(
            "POST",
            "/iperf3/one-shot-rx",
            json={"port": port, "duration": duration, "protocol": protocol}
        )
        return response.json()
```

### Domain Client 3: VideoClient
```python
# src/services/agent/video_client.py
from .base_client import BaseAgentClient
from typing import Optional
from enum import Enum

class VideoProfile(Enum):
    HD_30FPS = "hd_30fps"
    HD_60FPS = "hd_60fps"
    FHD_30FPS = "fhd_30fps"
    FHD_60FPS = "fhd_60fps"
    UHD_30FPS = "uhd_30fps"

class VideoClient(BaseAgentClient):
    """Video validation operations."""

    # Frontend → Backend profile mapping
    PROFILE_MAP = {
        "video-hd": VideoProfile.HD_30FPS,
        "video-fhd": VideoProfile.FHD_30FPS,
        "video-uhd": VideoProfile.UHD_30FPS,
    }

    async def start_validation(
        self,
        port: int,
        profile: str,
        duration: int
    ) -> dict:
        """Start video stream validation."""
        backend_profile = self.PROFILE_MAP.get(profile, VideoProfile.HD_30FPS)
        response = await self._request(
            "POST",
            "/video/validate/start",
            json={
                "port": port,
                "profile": backend_profile.value,
                "duration": duration
            }
        )
        return response.json()

    async def stop_validation(self, port: int) -> dict:
        """Stop video validation."""
        response = await self._request(
            "POST",
            f"/video/validate/{port}/stop"
        )
        return response.json()

    async def get_validation_status(self, port: int) -> dict:
        """Get current validation status."""
        response = await self._request(
            "GET",
            f"/video/validate/{port}/status"
        )
        return response.json()

    async def get_validation_results(self, port: int) -> dict:
        """Get validation results."""
        response = await self._request(
            "GET",
            f"/video/validate/{port}/results"
        )
        return response.json()

    async def start_deferred_analysis(
        self,
        session_id: str,
        segments: list[dict]
    ) -> dict:
        """Start deferred video analysis."""
        response = await self._request(
            "POST",
            "/video/deferred/start",
            json={"session_id": session_id, "segments": segments}
        )
        return response.json()

    async def get_deferred_status(self, session_id: str) -> dict:
        """Get deferred analysis status."""
        response = await self._request(
            "GET",
            f"/video/deferred/{session_id}/status"
        )
        return response.json()
```

### Domain Client 4: SerialClient (RS485/Lidar)
```python
# src/services/agent/serial_client.py
from .base_client import BaseAgentClient
from typing import Optional

class SerialClient(BaseAgentClient):
    """RS485 and Lidar simulation operations."""

    # RS485 Operations
    async def start_rs485_responder(
        self,
        port: int,
        baud_rate: int = 115200,
        response_delay_ms: int = 5
    ) -> dict:
        """Start RS485 responder."""
        response = await self._request(
            "POST",
            "/rs485/responder/start",
            json={
                "port": port,
                "baud_rate": baud_rate,
                "response_delay_ms": response_delay_ms
            }
        )
        return response.json()

    async def stop_rs485_responder(self, port: int) -> dict:
        """Stop RS485 responder."""
        response = await self._request(
            "POST",
            f"/rs485/responder/{port}/stop"
        )
        return response.json()

    async def get_rs485_metrics(self, port: int) -> dict:
        """Get RS485 metrics."""
        response = await self._request(
            "GET",
            f"/rs485/{port}/metrics"
        )
        return response.json()

    # Lidar Operations
    async def start_lidar_simulator(
        self,
        port: int,
        rotation_hz: int = 20,
        points_per_rotation: int = 1800
    ) -> dict:
        """Start Lidar packet simulator."""
        response = await self._request(
            "POST",
            "/lidar/simulator/start",
            json={
                "port": port,
                "rotation_hz": rotation_hz,
                "points_per_rotation": points_per_rotation
            }
        )
        return response.json()

    async def stop_lidar_simulator(self, port: int) -> dict:
        """Stop Lidar simulator."""
        response = await self._request(
            "POST",
            f"/lidar/simulator/{port}/stop"
        )
        return response.json()

    async def get_lidar_metrics(self, port: int) -> dict:
        """Get Lidar metrics."""
        response = await self._request(
            "GET",
            f"/lidar/{port}/metrics"
        )
        return response.json()
```

### Unified Client Facade
```python
# src/services/agent/client.py
from .core_client import CoreAgentClient
from .iperf3_client import Iperf3Client
from .video_client import VideoClient
from .serial_client import SerialClient
from typing import Optional
from functools import lru_cache

class AgentClient:
    """Unified facade for agent client operations."""

    def __init__(self, base_url: Optional[str] = None):
        self._base_url = base_url
        self._core = CoreAgentClient(base_url)
        self._iperf3 = Iperf3Client(base_url)
        self._video = VideoClient(base_url)
        self._serial = SerialClient(base_url)

    @property
    def core(self) -> CoreAgentClient:
        return self._core

    @property
    def iperf3(self) -> Iperf3Client:
        return self._iperf3

    @property
    def video(self) -> VideoClient:
        return self._video

    @property
    def serial(self) -> SerialClient:
        return self._serial

    async def close(self):
        """Close all clients."""
        await self._core.close()
        await self._iperf3.close()
        await self._video.close()
        await self._serial.close()


# Singleton accessor (backwards compatible)
_client: Optional[AgentClient] = None

def get_agent_client() -> AgentClient:
    global _client
    if _client is None:
        _client = AgentClient()
    return _client
```

## Migration Path

### Phase 1: Create New Structure
1. Create `src/services/agent/` directory
2. Create base client and domain clients
3. Create unified facade

### Phase 2: Update Imports
```python
# Before
from services.agent_client import AgentClient, get_agent_client
client = get_agent_client()
await client.start_iperf3_server(port=5201)

# After - Option A (facade)
from services.agent import get_agent_client
client = get_agent_client()
await client.iperf3.start_server(port=5201)

# After - Option B (direct)
from services.agent import Iperf3Client
iperf3 = Iperf3Client()
await iperf3.start_server(port=5201)
```

### Phase 3: Remove Old Client
Delete `src/services/agent_client.py` after full migration.

## Files to Create
| File | Lines (Est.) | Purpose |
|------|-------------|---------|
| `services/agent/__init__.py` | 20 | Package exports |
| `services/agent/base_client.py` | 60 | Base class |
| `services/agent/core_client.py` | 80 | Core operations |
| `services/agent/iperf3_client.py` | 120 | iperf3 operations |
| `services/agent/video_client.py` | 150 | Video operations |
| `services/agent/serial_client.py` | 150 | RS485/Lidar |
| `services/agent/client.py` | 50 | Unified facade |

**Total: ~630 lines** (down from 1,008 - 37% reduction)

## Acceptance Criteria
- [ ] BaseAgentClient created with shared functionality
- [ ] 4 domain clients created (Core, Iperf3, Video, Serial)
- [ ] Unified AgentClient facade for backwards compatibility
- [ ] All existing functionality preserved
- [ ] Type hints on all methods
- [ ] Unit tests for each domain client
- [ ] Old agent_client.py removed

## Severity
**MEDIUM** - Maintainability improvement
