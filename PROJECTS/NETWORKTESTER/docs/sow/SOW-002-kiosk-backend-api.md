# SOW-002: Kiosk Backend API Service

## Overview

**Purpose:** Backend service running on Kiosk Pi that orchestrates tests, runs iperf3 client, and communicates with the Agent Pi. The React frontend communicates with this service, which then coordinates with the Agent.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** Python 3 + FastAPI + uvicorn

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           KIOSK PI                                   │
│                                                                      │
│   ┌─────────────────────┐      ┌─────────────────────────────────┐  │
│   │   React Frontend    │◄────►│   Kiosk Backend (this SoW)      │  │
│   │   (port 3000)       │      │   (port 3001)                   │  │
│   │                     │      │   - Orchestrates tests          │  │
│   │                     │      │   - Runs iperf3 client          │  │
│   │                     │      │   - Calls Agent API             │  │
│   │                     │      │   - Manages sessions            │  │
│   └─────────────────────┘      └─────────────────────────────────┘  │
│                                            │                         │
└────────────────────────────────────────────┼─────────────────────────┘
                                             │ HTTP
                                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                           AGENT PI                                   │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │   Agent Backend (SOW-001)                                    │   │
│   │   (port 8080)                                                │   │
│   └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

## Requirements

### Functional Requirements

1. **Health & Status**
   - Report Kiosk system health (CPU, memory, disk)
   - Report Agent connection status
   - Report USB-ETH adapter status

2. **Production Test Orchestration**
   - Coordinate sequential port testing
   - Run iperf3 client for each port
   - Collect and aggregate results
   - Determine pass/fail per port

3. **Load Test Orchestration**
   - Start multiple concurrent iperf3 streams
   - Bind each stream to specific interface
   - Aggregate throughput metrics
   - Real-time progress updates

4. **Interference Test Orchestration**
   - Start continuous iperf3 stream at variable bandwidth
   - Adjust bandwidth in real-time
   - Log operator feedback with timestamps
   - Calculate headroom metrics

5. **Network Scan Proxy**
   - Forward scan requests to Agent
   - Or run scans directly from Kiosk
   - Support watch mode polling

6. **Configuration Management**
   - Load/save test presets
   - Manage thresholds
   - Store Agent connection settings

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| API Response Time | < 200ms | 95th percentile for non-test endpoints |
| Concurrent Sessions | 1 active test | Only one test at a time |
| Memory Usage | < 150MB | Peak during test |
| CPU Usage | < 30% | During idle (test uses more) |
| Startup Time | < 5 seconds | Time to healthy state |
| Uptime | 99.9% | Auto-restart on crash |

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

### HTTP Status Codes
| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Resource created |
| 400 | Invalid request body |
| 404 | Resource not found |
| 409 | Conflict (test already running) |
| 422 | Validation error |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | Agent unreachable |
| 504 | Timeout |

---

### GET /api/v1/health
Returns Kiosk and Agent health status.

**Response:**
```json
{
  "status": "healthy",
  "api_version": "1.0.0",
  "kiosk_version": "1.0.0",
  "timestamp": "2024-01-07T10:30:00Z",
  "kiosk": {
    "hostname": "NickPi",
    "ip": "10.42.0.50",
    "uptime_seconds": 3600,
    "cpu_percent": 15.2,
    "memory_percent": 42.5,
    "disk_percent": 23.1
  },
  "agent": {
    "status": "connected",
    "ip": "10.42.0.51",
    "ping_ms": 1.2,
    "last_seen": "2024-01-07T10:29:58Z",
    "api_version": "1.0.0"
  },
  "interfaces": {
    "eth0": {"status": "up", "ip": "10.42.0.50", "speed": "1000Mbps"},
    "eth1": {"status": "up", "ip": "10.42.0.54", "speed": "1000Mbps", "namespace": "ns-eth1"},
    "eth2": {"status": "up", "ip": "10.42.0.52", "speed": "1000Mbps", "namespace": "ns-eth2"},
    "eth3": {"status": "down", "ip": null, "speed": null, "namespace": "ns-eth3"}
  }
}
```

---

### POST /api/v1/production-test/start
Start a production test (sequential port testing).

**Request:**
```json
{
  "ports": ["tether", "port1", "port2", "port3", "port4", "port5"],
  "test_duration_seconds": 10,
  "throughput_threshold_mbps": 900
}
```

**Response:**
```json
{
  "session_id": "prod_20240107_103000_abc123",
  "status": "started",
  "total_ports": 6,
  "estimated_duration_seconds": 70
}
```

---

### GET /api/v1/production-test/{session_id}/status
Get production test progress.

**Response:**
```json
{
  "session_id": "prod_20240107_103000_abc123",
  "status": "running",
  "current_port": "port2",
  "current_port_index": 2,
  "total_ports": 6,
  "elapsed_seconds": 25,
  "ports_completed": [
    {"port": "tether", "status": "pass", "throughput_mbps": 946},
    {"port": "port1", "status": "pass", "throughput_mbps": 943}
  ],
  "current_metrics": {
    "throughput_mbps": 847,
    "elapsed_seconds": 4.2
  }
}
```

---

### POST /api/v1/production-test/{session_id}/stop
Stop production test and get results.

**Response:**
```json
{
  "session_id": "prod_20240107_103000_abc123",
  "status": "completed",
  "overall_pass": true,
  "ports": [
    {"port": "tether", "link": "up", "speed": "1Gbps", "throughput_mbps": 946, "status": "pass"},
    {"port": "port1", "link": "up", "speed": "1Gbps", "throughput_mbps": 943, "status": "pass"},
    {"port": "port2", "link": "up", "speed": "1Gbps", "throughput_mbps": 941, "status": "pass"},
    {"port": "port3", "link": "down", "speed": null, "throughput_mbps": null, "status": "fail"}
  ],
  "duration_seconds": 45.2
}
```

---

### POST /api/v1/load-test/start
Start a load test (all ports simultaneously).

**Request:**
```json
{
  "traffic_type": "udp",
  "duration_seconds": 120,
  "bandwidth_target": {"mode": "maximum"},
  "parallel_streams": 4,
  "ports": ["tether", "port1", "port2", "port3"],
  "traffic_pattern": "constant"
}
```

**Response:**
```json
{
  "session_id": "load_20240107_103000_xyz789",
  "status": "started",
  "config": {...}
}
```

---

### GET /api/v1/load-test/{session_id}/metrics
Get live load test metrics (poll every 500ms).

**Response:**
```json
{
  "session_id": "load_20240107_103000_xyz789",
  "status": "running",
  "elapsed_seconds": 18.5,
  "total_seconds": 120,
  "aggregate": {
    "throughput_mbps": 2840,
    "theoretical_max_mbps": 4000,
    "efficiency_percent": 71
  },
  "ports": [
    {"port": "tether", "throughput_mbps": 946, "status": "healthy"},
    {"port": "port1", "throughput_mbps": 941, "status": "healthy"},
    {"port": "port2", "throughput_mbps": 687, "status": "degraded"},
    {"port": "port3", "throughput_mbps": 266, "status": "degraded"}
  ],
  "metrics": {
    "avg_latency_ms": 1.8,
    "packet_loss_percent": 0.02,
    "retransmits": 142,
    "jitter_ms": 0.12
  }
}
```

---

### POST /api/v1/load-test/{session_id}/stop
Stop load test.

---

### POST /api/v1/interference/start
Start interference injection.

**Request:**
```json
{
  "level_percent": 0,
  "traffic_type": "udp",
  "link_speed_mbps": 1000
}
```

**Response:**
```json
{
  "session_id": "int_20240107_103000_def456",
  "status": "started",
  "level_percent": 0,
  "bandwidth_mbps": 0
}
```

---

### PUT /api/v1/interference/{session_id}/level
Adjust interference level.

**Request:**
```json
{
  "level_percent": 25
}
```

**Response:**
```json
{
  "session_id": "int_20240107_103000_def456",
  "level_percent": 25,
  "bandwidth_mbps": 250
}
```

---

### POST /api/v1/interference/{session_id}/feedback
Log operator feedback.

**Request:**
```json
{
  "type": "video_choppy",
  "custom_text": null
}
```

**Response:**
```json
{
  "logged": true,
  "timestamp": "2024-01-07T10:32:42Z",
  "level_at_time": 25
}
```

---

### POST /api/v1/interference/{session_id}/stop
Stop interference test.

**Response:**
```json
{
  "session_id": "int_20240107_103000_def456",
  "status": "completed",
  "summary": {
    "max_level_reached": 50,
    "first_warning_level": 25,
    "first_critical_level": null,
    "headroom_percent": 15
  },
  "events": [...]
}
```

---

### GET /api/v1/devices/scan
Proxy to Agent device scan or run locally.

---

### GET /api/v1/config
Get current configuration.

### PUT /api/v1/config
Update configuration.

### GET /api/v1/presets
List test presets.

### POST /api/v1/presets
Create preset.

### DELETE /api/v1/presets/{id}
Delete preset.

---

## Rate Limiting

| Endpoint | Limit |
|----------|-------|
| Default | 100/minute |
| /health | 60/minute |
| /*/start | 5/minute |
| /devices/scan | 2/minute |

Rate limit headers included in responses:
```
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 4
X-RateLimit-Reset: 1704622260
```

## File Structure

```
packages/kiosk-backend/
├── src/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── health.py              # /health endpoint
│   │   ├── production_test.py     # /production-test/* endpoints
│   │   ├── load_test.py           # /load-test/* endpoints
│   │   ├── interference.py        # /interference/* endpoints
│   │   ├── devices.py             # /devices/* endpoints
│   │   └── config.py              # /config, /presets endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── agent_client.py        # HTTP client for Agent API
│   │   ├── iperf3_runner.py       # iperf3 client execution
│   │   ├── interface_manager.py   # USB-ETH adapter management
│   │   ├── session_manager.py     # Test session state
│   │   └── config_service.py      # Configuration persistence
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py             # Pydantic models
│   │   └── errors.py              # Error codes and responses
│   └── middleware/
│       ├── __init__.py
│       ├── rate_limit.py          # Rate limiting
│       └── error_handler.py       # Global error handling
├── config/
│   └── default.json               # Default configuration
├── requirements.txt
└── README.md
```

## Dependencies

```
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0
httpx>=0.25.0
psutil>=5.9.0
aiofiles>=23.0.0
```

## Systemd Service

File: `/etc/systemd/system/networktester-kiosk-backend.service`

```ini
[Unit]
Description=NetworkTester Kiosk Backend API
After=network.target

[Service]
Type=simple
User=ntrevean
WorkingDirectory=/home/ntrevean/networktester
ExecStart=/home/ntrevean/networktester/venv/bin/uvicorn packages.kiosk_backend.src.main:app --host 0.0.0.0 --port 3001
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

## Acceptance Criteria

### Must Have
- [ ] GET /health returns Kiosk and Agent status
- [ ] Production test runs sequential port tests via iperf3
- [ ] Load test runs concurrent iperf3 streams
- [ ] Interference test adjusts bandwidth in real-time
- [ ] All endpoints return standard error format
- [ ] Rate limiting enforced

### Should Have
- [ ] Configuration persistence
- [ ] Preset management
- [ ] Graceful shutdown with test cleanup

### Could Have
- [ ] WebSocket for real-time metrics
- [ ] Test history storage

## Test Plan

1. **Unit Tests**
   - Test iperf3 output parsing
   - Test session state management
   - Test configuration validation

2. **Integration Tests**
   - Mock Agent API responses
   - Test full test flows
   - Test error handling

3. **Manual Tests**
   - Run on actual Pi hardware
   - Verify iperf3 execution
   - Test Agent communication

## Estimated Effort

- API scaffolding: 2 hours
- Production test orchestration: 3 hours
- Load test orchestration: 3 hours
- Interference test: 2 hours
- Configuration management: 1 hour
- Error handling & rate limiting: 1 hour
- Testing: 3 hours

**Total: ~15 hours**
