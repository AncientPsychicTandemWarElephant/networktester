# SOW-004: Device Auto-Detection

## Overview

**Purpose:** Scan the robotics network (10.42.0.x) and identify connected devices, checking their health and port availability.

**Location:** Kiosk Backend API (10.42.0.50:3001) - Device detection runs from Kiosk perspective

**Technology:** Python 3 + asyncio for parallel scanning

## Requirements

### Functional Requirements

1. **Network Scanning**
   - Ping sweep of known device IPs
   - Configurable timeout per device
   - Parallel scanning for speed

2. **Port Checking**
   - TCP port connectivity tests
   - UDP port probing (where applicable)
   - RTSP availability check (port 554/8554)

3. **Device Identification**
   - Match IPs to known device database
   - Report unknown devices found
   - Device-specific health checks

4. **Watch Mode**
   - Continuous polling of selected device(s)
   - Configurable poll interval
   - Status change notifications

5. **Results Reporting**
   - Structured results per device
   - Overall network health summary
   - Timestamps for each check

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Full Scan Time | < 5 seconds | All known devices with ports |
| Single Device Scan | < 500ms | One device all ports |
| Concurrent Scans | 30 | Parallel device checks |
| Memory Usage | < 20MB | During scan |
| Watch Mode Latency | < 2 seconds | Detect status change |
| Scan Timeout | 1000ms default | Per device configurable |

## Known Device Database

Based on robotics IP allocation from CLAUDE.md:

```python
KNOWN_DEVICES = {
    # Controller Range
    "10.42.0.1": {
        "name": "Controller PC",
        "type": "controller",
        "tests": ["ping"]
    },
    "10.42.0.10": {
        "name": "Robot TCP-RS485",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002", "tcp:1003"]
    },

    # Camera Range
    "10.42.0.11": {
        "name": "Front Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554", "tcp:8554", "tcp:1000", "tcp:1002"]
    },
    "10.42.0.12": {
        "name": "Payload Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554"]
    },
    "10.42.0.13": {
        "name": "Rear Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554"]
    },

    # Auxiliary Range
    "10.42.0.20": {
        "name": "Auxiliary TCP-Serial",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002"]
    },

    # Magneto Range
    "10.42.0.100": {
        "name": "Magneto (LattePanda)",
        "type": "compute",
        "tests": ["ping"]
    },
    "10.42.0.101": {
        "name": "Magneto Femto",
        "type": "camera",
        "tests": ["ping"]
    },

    # Camera Companion Range
    "10.42.0.111": {
        "name": "Scope 4K Femto",
        "type": "camera_companion",
        "tests": ["ping", "tcp:1002", "tcp:1003"]
    },
    "10.42.0.113": {
        "name": "Monic PWM PCB",
        "type": "controller",
        "tests": ["ping", "tcp:1002"]
    },

    # Sensor Range
    "10.42.0.201": {
        "name": "Argus Lidar",
        "type": "lidar",
        "tests": ["ping", "udp:2368", "udp:56300", "udp:56400"]
    },
    "10.42.0.202": {
        "name": "Argus TCP2Serial/IMU",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002", "tcp:1003"]
    },
    "10.42.0.205": {
        "name": "Sonobotics UT Module",
        "type": "sensor",
        "tests": ["ping"]
    },
    "10.42.0.206": {
        "name": "Thornetix UT Module",
        "type": "sensor",
        "tests": ["ping", "tcp:3134"]
    },

    # Test Equipment (our tester)
    "10.42.0.50": {
        "name": "Network Tester Controller",
        "type": "test_equipment",
        "tests": ["ping"]
    },
    "10.42.0.51": {
        "name": "Network Tester Agent",
        "type": "test_equipment",
        "tests": ["ping", "tcp:5201", "tcp:8080"]
    }
}
```

## API Specification

### Base URL
```
http://localhost:3001/api/v1
```

### Error Response Format (Standard)
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {},
    "retry_after_seconds": null
  }
}
```

### Rate Limiting

| Endpoint | Limit |
|----------|-------|
| POST /devices/scan | 10/minute |
| GET /devices/scan/{id} | 60/minute |
| POST /devices/watch | 5/minute |
| Default | 100/minute |

---

### POST /api/v1/devices/scan
Trigger a network scan.

**Request:**
```json
{
  "targets": "known",
  "timeout_ms": 1000,
  "include_ports": true
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| targets | string | no | "known" | "known" (only known IPs), "all" (full subnet scan) |
| timeout_ms | int | no | 1000 | Timeout per device in milliseconds |
| include_ports | bool | no | true | Whether to check device-specific ports |
| device_ips | string[] | no | null | Specific IPs to scan (overrides targets) |

**Response (200 OK):**
```json
{
  "scan_id": "scan_001",
  "started_at": "2024-01-07T10:30:00Z",
  "status": "completed",
  "duration_ms": 2500,
  "summary": {
    "total_devices": 15,
    "online": 12,
    "offline": 3,
    "degraded": 1
  },
  "devices": [
    {
      "ip": "10.42.0.11",
      "name": "Front Camera",
      "type": "camera",
      "status": "online",
      "ping_ms": 1.2,
      "ports": {
        "554": {"status": "open", "latency_ms": 2.1},
        "8554": {"status": "open", "latency_ms": 2.3},
        "1000": {"status": "closed"},
        "1002": {"status": "open", "latency_ms": 2.0}
      }
    },
    {
      "ip": "10.42.0.13",
      "name": "Rear Camera",
      "type": "camera",
      "status": "offline",
      "ping_ms": null,
      "ports": {}
    },
    {
      "ip": "10.42.0.201",
      "name": "Argus Lidar",
      "type": "lidar",
      "status": "degraded",
      "ping_ms": 0.8,
      "ports": {
        "2368": {"status": "open", "latency_ms": 1.1},
        "56300": {"status": "closed"},
        "56400": {"status": "closed"}
      }
    }
  ],
  "unknown_devices": [
    {
      "ip": "10.42.0.99",
      "ping_ms": 3.2,
      "mac": "aa:bb:cc:dd:ee:ff"
    }
  ]
}
```

**Error Response (429 Too Many Requests):**
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Scan rate limit exceeded. Try again later.",
    "details": {"limit": 10, "window": "minute"},
    "retry_after_seconds": 45
  }
}
```

---

### GET /api/v1/devices/scan/{scan_id}
Get results from a previous scan.

**Response:** Same as POST /api/v1/devices/scan

**Error Response (404 Not Found):**
```json
{
  "error": {
    "code": "SCAN_NOT_FOUND",
    "message": "Scan scan_001 not found or expired",
    "details": {"scan_id": "scan_001"},
    "retry_after_seconds": null
  }
}
```

---

### POST /api/v1/devices/watch/start
Start continuous polling of a device.

**Request:**
```json
{
  "device_ip": "10.42.0.11",
  "poll_interval_ms": 2000,
  "include_ports": true
}
```

**Response (201 Created):**
```json
{
  "watch_id": "watch_001",
  "device_ip": "10.42.0.11",
  "poll_interval_ms": 2000,
  "status": "watching"
}
```

---

### GET /api/v1/devices/watch/{watch_id}
Get current status from watch session.

**Response:**
```json
{
  "watch_id": "watch_001",
  "device_ip": "10.42.0.11",
  "status": "watching",
  "polls_completed": 15,
  "last_poll": "2024-01-07T10:30:28Z",
  "current_device_status": {
    "ip": "10.42.0.11",
    "name": "Front Camera",
    "type": "camera",
    "status": "online",
    "ping_ms": 1.1,
    "ports": {...}
  },
  "status_changes": [
    {
      "timestamp": "2024-01-07T10:30:12Z",
      "from_status": "offline",
      "to_status": "online"
    }
  ]
}
```

---

### POST /api/v1/devices/watch/{watch_id}/stop
Stop a watch session.

**Response:**
```json
{
  "watch_id": "watch_001",
  "status": "stopped",
  "total_polls": 28,
  "duration_seconds": 56
}
```

---

### GET /api/v1/devices/known
Get the known device database.

**Response:**
```json
{
  "devices": [
    {
      "ip": "10.42.0.11",
      "name": "Front Camera",
      "type": "camera",
      "tests": ["ping", "tcp:554", "tcp:8554", "tcp:1000", "tcp:1002"]
    },
    ...
  ],
  "total": 15
}
```

## Device Status Logic

```python
def determine_status(device_config, scan_result):
    """
    Determine device status based on scan results.

    Returns: "online", "offline", "degraded"
    """
    if not scan_result.ping_ok:
        return "offline"

    required_ports = [p for p in device_config["tests"] if p.startswith("tcp:") or p.startswith("udp:")]

    if not required_ports:
        # No port requirements, ping is enough
        return "online"

    open_ports = [p for p in required_ports if scan_result.ports.get(p, {}).get("status") == "open"]

    if len(open_ports) == len(required_ports):
        return "online"
    elif len(open_ports) > 0:
        return "degraded"  # Some ports open
    else:
        return "offline"  # Ping ok but no ports responding
```

## File Structure

```
packages/kiosk-backend/
└── src/
    ├── api/
    │   └── devices.py           # /devices/* endpoints
    └── services/
        └── device_detection/
            ├── __init__.py
            ├── scanner.py           # Main scanning logic
            ├── known_devices.py     # Device database
            ├── port_checker.py      # TCP/UDP port checks
            ├── watch_service.py     # Watch mode management
            └── models.py            # Data models
```

## Implementation Notes

### Parallel Scanning
Use asyncio for concurrent ping and port checks:

```python
async def scan_all_devices(timeout_ms=1000):
    tasks = [scan_device(ip, config) for ip, config in KNOWN_DEVICES.items()]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results
```

### Ping Implementation
Use system ping command (more reliable than raw sockets):

```python
async def ping(ip, timeout_ms=1000):
    proc = await asyncio.create_subprocess_exec(
        "ping", "-c", "1", "-W", str(timeout_ms // 1000), ip,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, _ = await proc.communicate()
    # Parse ping output for latency
    ...
```

### TCP Port Check
```python
async def check_tcp_port(ip, port, timeout_ms=1000):
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port),
            timeout=timeout_ms / 1000
        )
        writer.close()
        await writer.wait_closed()
        return {"status": "open"}
    except asyncio.TimeoutError:
        return {"status": "timeout"}
    except ConnectionRefusedError:
        return {"status": "closed"}
```

### Watch Mode Implementation
```python
class WatchService:
    def __init__(self):
        self.active_watches: dict[str, WatchSession] = {}

    async def start_watch(self, device_ip: str, interval_ms: int) -> str:
        watch_id = generate_id()
        session = WatchSession(device_ip, interval_ms)
        self.active_watches[watch_id] = session
        asyncio.create_task(session.poll_loop())
        return watch_id

    async def stop_watch(self, watch_id: str) -> WatchSession:
        session = self.active_watches.pop(watch_id)
        session.stop()
        return session
```

## Acceptance Criteria

### Must Have
- [ ] Scan all known device IPs
- [ ] Report ping status and latency
- [ ] Check TCP ports for each device
- [ ] Return structured results
- [ ] Complete scan in <5 seconds
- [ ] Standard error response format
- [ ] Rate limiting on scan endpoint

### Should Have
- [ ] Watch mode for continuous device polling
- [ ] Detect unknown devices on subnet
- [ ] UDP port checking for lidar
- [ ] Configurable timeout

### Could Have
- [ ] MAC address discovery
- [ ] Device hostname resolution
- [ ] Historical comparison

## Test Plan

1. **Unit Tests**
   - Mock ping responses
   - Mock port check responses
   - Test status determination logic
   - Test error response formatting

2. **Integration Tests**
   - Scan Agent Pi (known to be online)
   - Scan non-existent IP (verify timeout)
   - Verify port check accuracy
   - Test rate limiting triggers 429
   - Test watch mode start/stop

3. **Manual Tests**
   - Run on Kiosk connected to real robot network
   - Verify detected devices match physical setup
   - Test watch mode on live device

## Estimated Effort

- Device database: 30 min
- Ping scanner: 1 hour
- Port checker: 1 hour
- Status logic: 30 min
- Watch mode service: 1.5 hours
- API integration: 1 hour
- Error handling: 30 min
- Testing: 1.5 hours

**Total: ~7-8 hours**
