# SOW-085: System Info API Completeness

**Version:** 1.2
**Status:** Draft
**Priority:** Medium

## Overview

The frontend Settings page expects several fields from the `/system/info` endpoint that are not currently provided by the backend. This causes the UI to display hardcoded/default values instead of actual system information.

## Current State

### Frontend Expectations (types.ts:71-86)

```typescript
export interface SystemInfo {
  kioskVersion: string;      // OK - hardcoded from Footer
  backendVersion: string;    // OK - from platform_release
  agentVersion: string;      // MISSING - hardcoded 'unknown'
  hostname: string;          // OK
  uptime: string;            // OK
  cpuUsage: number;          // OK
  memoryUsage: number;       // OK
  memoryTotal: number;       // OK
  diskUsage: number;         // OK
  diskTotal: number;         // OK
  temperature: number;       // MISSING - hardcoded 0
  kioskIp: string;           // PARTIAL - uses window.location.hostname
  agentIp: string;           // MISSING - hardcoded '10.42.0.51'
  agentPing: number | null;  // MISSING - set to null
}
```

### Current Backend Response (health.py:197-214)

```python
return {
    "hostname": socket.gethostname(),
    "platform": platform.system(),
    "platform_release": platform.release(),
    "architecture": platform.machine(),
    "uptime": uptime_str,
    "memory": {...},
    "disk": {...},
    "cpu_percent": psutil.cpu_percent(interval=0.1),
}
```

### Existing Helper Functions (Already Available)

1. **`get_kiosk_ip()`** - Already exists in `health.py:20-37`, returns eth0 IP
2. **`ConfigService.get_agent_ip()`** - Already exists in `config_service.py:168-173`

## Requirements

### REQ-1: Add Agent Version to System Info

**File:** `packages/kiosk-backend/src/api/health.py`

Query the agent's `/health` endpoint and include its version:

```python
@router.get("/system/info")
async def get_system_info(request: Request):
    # ... existing code ...

    # REQ-1: Get agent version
    agent_version = "unknown"
    try:
        agent_client = get_agent_client()
        agent_health = await agent_client.health_check()
        agent_version = agent_health.get("api_version", "unknown")
    except Exception as e:
        logger.debug(f"Could not get agent version: {e}")

    return {
        # ... existing fields ...
        "agent_version": agent_version,
    }
```

### REQ-2: Add CPU Temperature

**File:** `packages/kiosk-backend/src/api/health.py`

Add a helper function to get CPU temperature (Raspberry Pi specific):

```python
def get_cpu_temperature() -> float:
    """Get CPU temperature in Celsius.

    Returns:
        float: Temperature in Celsius, or 0 if not available
    """
    try:
        # Try psutil sensors (Linux with hwmon)
        temps = psutil.sensors_temperatures()
        if 'cpu_thermal' in temps:  # Raspberry Pi
            return temps['cpu_thermal'][0].current
        if 'coretemp' in temps:  # Intel
            return temps['coretemp'][0].current

        # Fallback: Read directly from Raspberry Pi thermal zone
        thermal_path = '/sys/class/thermal/thermal_zone0/temp'
        if os.path.exists(thermal_path):
            with open(thermal_path) as f:
                return int(f.read().strip()) / 1000.0
    except Exception as e:
        logger.debug(f"Could not get CPU temperature: {e}")

    return 0.0
```

Include in response:

```python
return {
    # ... existing fields ...
    "temperature": round(get_cpu_temperature(), 1),
}
```

### REQ-3: Add Network IP Addresses

**File:** `packages/kiosk-backend/src/api/health.py`

Use existing helper functions:

```python
# get_kiosk_ip() already exists at health.py:20-37

# For agent IP, use ConfigService:
from ..services import get_config_service

@router.get("/system/info")
async def get_system_info(request: Request):
    # ... existing code ...

    # REQ-3: Get IP addresses
    config_service = get_config_service()
    agent_ip = config_service.get_agent_ip()

    return {
        # ... existing fields ...
        "kiosk_ip": get_kiosk_ip(),  # Uses existing function
        "agent_ip": agent_ip,
    }
```

### REQ-4: Add Agent Ping Latency

**File:** `packages/kiosk-backend/src/api/health.py`

Measure round-trip time to agent:

```python
import time

async def get_agent_ping_ms() -> float | None:
    """Measure ping latency to agent in milliseconds.

    Returns:
        float: Latency in ms, or None if unreachable
    """
    try:
        # Use TCP connection timing (more reliable than ICMP)
        start = time.monotonic()
        agent_client = get_agent_client()
        await agent_client.health_check()
        end = time.monotonic()

        return round((end - start) * 1000, 1)
    except Exception:
        return None
```

Include in response:

```python
return {
    # ... existing fields ...
    "agent_ping_ms": await get_agent_ping_ms(),
}
```

### REQ-5: Update Frontend Mapping

**File:** `packages/kiosk-ui/src/hooks/useSettings.ts`

Update to use new backend fields:

```typescript
const systemInfo: SystemInfo = {
  kioskVersion: '1.9.0',
  backendVersion: data.platform_release || 'unknown',
  agentVersion: data.agent_version || 'unknown',          // NEW
  hostname: data.hostname || 'unknown',
  uptime: data.uptime || 'unknown',
  cpuUsage: data.cpu_percent || 0,
  memoryUsage: data.memory?.used_gb || 0,
  memoryTotal: data.memory?.total_gb || 1,
  diskUsage: data.disk?.used_gb || 0,
  diskTotal: data.disk?.total_gb || 1,
  temperature: data.temperature || 0,                      // NEW
  kioskIp: data.kiosk_ip || window.location.hostname,     // NEW (with fallback)
  agentIp: data.agent_ip || '10.42.0.51',                 // NEW (with fallback)
  agentPing: data.agent_ping_ms ?? null,                  // NEW
};
```

## Complete Updated Endpoint

**File:** `packages/kiosk-backend/src/api/health.py`

```python
@router.get("/system/info")
@limiter.limit("30/minute")
async def get_system_info(request: Request):
    """Get system information for the Settings page.

    SOW-046: Returns system info including hostname, uptime, memory, and disk usage.
    SOW-085: Added agent_version, temperature, kiosk_ip, agent_ip, agent_ping_ms.
    """
    import platform
    import os

    try:
        # Get uptime
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        uptime_str = f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds % 3600) // 60}m"

        # Get memory info
        memory = psutil.virtual_memory()
        memory_total_gb = round(memory.total / (1024 ** 3), 1)
        memory_used_gb = round(memory.used / (1024 ** 3), 1)

        # Get disk info
        disk = psutil.disk_usage('/')
        disk_total_gb = round(disk.total / (1024 ** 3), 1)
        disk_used_gb = round(disk.used / (1024 ** 3), 1)

        # SOW-085: Get agent version
        agent_version = "unknown"
        try:
            agent_client = get_agent_client()
            agent_health = await agent_client.health_check()
            agent_version = agent_health.get("api_version", "unknown")
        except Exception:
            pass

        # SOW-085: Get agent ping
        agent_ping_ms = await get_agent_ping_ms()

        # SOW-085: Get IPs
        config_service = get_config_service()

        return {
            "hostname": socket.gethostname(),
            "platform": platform.system(),
            "platform_release": platform.release(),
            "architecture": platform.machine(),
            "uptime": uptime_str,
            "memory": {
                "total_gb": memory_total_gb,
                "used_gb": memory_used_gb,
                "percent": memory.percent,
            },
            "disk": {
                "total_gb": disk_total_gb,
                "used_gb": disk_used_gb,
                "percent": disk.percent,
            },
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            # SOW-085: New fields
            "agent_version": agent_version,
            "temperature": round(get_cpu_temperature(), 1),
            "kiosk_ip": get_kiosk_ip(),
            "agent_ip": config_service.get_agent_ip(),
            "agent_ping_ms": agent_ping_ms,
        }
    except Exception as e:
        logger.error(f"Failed to get system info: {e}")
        return {"error": str(e)}
```

## API Response Schema

### Updated GET /system/info Response

```json
{
  "hostname": "nickpi",
  "platform": "Linux",
  "platform_release": "5.15.0-164-generic",
  "architecture": "aarch64",
  "uptime": "5d 12h 30m",
  "memory": {
    "total_gb": 8.0,
    "used_gb": 2.4,
    "percent": 30.0
  },
  "disk": {
    "total_gb": 64.0,
    "used_gb": 12.5,
    "percent": 19.5
  },
  "cpu_percent": 15.2,
  "agent_version": "1.5.0",
  "temperature": 45.2,
  "kiosk_ip": "10.42.0.40",
  "agent_ip": "10.42.0.51",
  "agent_ping_ms": 2.3
}
```

## Test Cases

### TC-1: Agent Version Display
- Start kiosk with agent connected
- Navigate to Settings > System
- Verify agent version shows actual version (e.g., "1.5.0") not "unknown"

### TC-2: Temperature Display
- Navigate to Settings > System
- Verify temperature shows actual value (e.g., "45°C") not "0°C"
- On non-Pi systems, verify graceful fallback to 0

### TC-3: IP Address Display
- Navigate to Settings > System
- Verify Kiosk IP shows actual interface IP
- Verify Agent IP shows configured agent IP

### TC-4: Agent Ping Display
- Navigate to Settings > System with agent connected
- Verify ping shows latency (e.g., "2.3ms")
- Disconnect agent
- Verify ping shows "N/A" or similar

### TC-5: Fallback Behavior
- Stop agent service
- Verify Settings page still loads with fallback values:
  - Agent Version: "unknown"
  - Agent Ping: null
  - Other fields: populated from local system

## Deliverables

1. `get_cpu_temperature()` helper function in health.py
2. `get_agent_ping_ms()` async helper function in health.py
3. Updated `get_system_info()` endpoint with new fields
4. Updated `useSettings.ts` to map new fields
5. All test cases passing

## Acceptance Criteria

- [ ] Agent version displayed in Settings when agent is connected
- [ ] CPU temperature displayed (or 0 on unsupported systems)
- [ ] Kiosk IP displayed from backend, not window.location
- [ ] Agent IP displayed from config, not hardcoded
- [ ] Agent ping latency displayed when agent reachable
- [ ] Graceful fallbacks when data unavailable
- [ ] No breaking changes to existing API consumers
