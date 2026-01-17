# SOW-001: Agent REST API Service

## Overview

**Purpose:** Backend service running on Agent Pi that manages iperf3 tests and provides metrics to the Kiosk controller.

**Location:** Agent Pi (10.42.0.51)

**Technology:** Python 3 + FastAPI + uvicorn

## Requirements

### Functional Requirements

1. **Health Check**
   - Report agent status (online, CPU, memory, disk)
   - Report iperf3 server status
   - Report network interface status

2. **iperf3 Server Management**
   - Start iperf3 server on demand (supports multiple ports for concurrent streams)
   - Stop iperf3 server
   - Report if server is running
   - Support ports 5201-5210 for multi-stream testing

3. **Test Session Management**
   - Accept test configuration from Kiosk
   - Track active test sessions
   - Collect and return results

4. **Multi-Interface Support**
   - Support tests on eth0 (main test interface)
   - Future: support for additional interfaces

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| API Response Time | < 100ms | 95th percentile for non-test endpoints |
| Startup Time | < 3 seconds | Time from service start to healthy |
| Memory Usage | < 50MB | Peak during idle |
| CPU Usage | < 5% | During idle (test uses more) |
| Uptime | 99.9% | Auto-restart on crash |
| Test Timeout | 60s default | Configurable per test |
| Concurrent iperf3 | 10 | Simultaneous iperf3 server instances |

1. **Auto-start:** Service starts on boot via systemd
2. **Resilience:** Service restarts on crash (RestartSec=5)
3. **Logging:** Log all API calls and errors to file and stdout
4. **Timeout:** Tests have configurable timeout (default 60s)

## API Specification

### Base URL
```
http://10.42.0.51:8080/api/v1
```

### API Versioning
- Current version: `v1`
- Version included in URL path
- All responses include `api_version` field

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
| 404 | Resource not found (session, test) |
| 409 | Conflict (iperf3 already running on port) |
| 422 | Validation error |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 503 | Service unavailable (iperf3 not installed) |

### Rate Limiting

| Endpoint | Limit |
|----------|-------|
| GET /health | 60/minute |
| POST /test/start | 10/minute |
| POST /iperf3/* | 10/minute |
| Default | 100/minute |

Rate limit headers included in responses:
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 9
X-RateLimit-Reset: 1704622260
```

---

### Endpoints

#### GET /api/v1/health
Returns agent health status.

**Response:**
```json
{
  "status": "healthy",
  "api_version": "1.0.0",
  "timestamp": "2024-01-07T10:30:00Z",
  "agent": {
    "hostname": "NickPiHeadless",
    "ip": "10.42.0.51",
    "uptime_seconds": 3600,
    "cpu_percent": 15.2,
    "memory_percent": 42.5,
    "disk_percent": 23.1
  },
  "iperf3": {
    "servers": [
      {"port": 5201, "running": true, "pid": 1234, "active_connections": 0},
      {"port": 5202, "running": true, "pid": 1235, "active_connections": 1}
    ],
    "available_ports": [5203, 5204, 5205, 5206, 5207, 5208, 5209, 5210]
  },
  "interfaces": {
    "eth0": {
      "status": "up",
      "ip": "10.42.0.51",
      "speed": "1000Mbps"
    }
  }
}
```

---

#### POST /api/v1/test/start
Start a new test session.

**Request:**
```json
{
  "test_type": "throughput",
  "duration_seconds": 10,
  "direction": "download",
  "parallel_streams": 1,
  "target_bandwidth": null,
  "port": 5201
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| test_type | string | yes | - | "throughput", "latency", "bidirectional" |
| duration_seconds | int | yes | - | Test duration (1-300) |
| direction | string | no | "download" | "download" (to agent), "upload" (from agent) |
| parallel_streams | int | no | 1 | Number of parallel streams (1-10) |
| target_bandwidth | string | no | null | Target bandwidth e.g. "100M", "1G" |
| port | int | no | 5201 | iperf3 server port (5201-5210) |

**Response (201 Created):**
```json
{
  "session_id": "abc123",
  "status": "started",
  "iperf3_server_port": 5201,
  "message": "Test session started. Run iperf3 client to begin."
}
```

**Error Response (409 Conflict):**
```json
{
  "error": {
    "code": "PORT_IN_USE",
    "message": "iperf3 server already running on port 5201",
    "details": {"port": 5201, "pid": 1234},
    "retry_after_seconds": null
  }
}
```

---

#### GET /api/v1/test/{session_id}/status
Get status of a running test.

**Response:**
```json
{
  "session_id": "abc123",
  "status": "running",
  "elapsed_seconds": 5,
  "total_seconds": 10,
  "current_metrics": {
    "throughput_mbps": 945.2,
    "retransmits": 0
  }
}
```

**Error Response (404 Not Found):**
```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "Test session abc123 not found",
    "details": {"session_id": "abc123"},
    "retry_after_seconds": null
  }
}
```

---

#### POST /api/v1/test/{session_id}/stop
Stop a running test and get results.

**Response:**
```json
{
  "session_id": "abc123",
  "status": "completed",
  "results": {
    "throughput": {
      "bits_per_second": 946000000,
      "mbps": 946.0,
      "pass": true,
      "threshold_mbps": 900
    },
    "latency": {
      "min_ms": 0.15,
      "avg_ms": 0.25,
      "max_ms": 1.2,
      "jitter_ms": 0.08,
      "pass": true,
      "threshold_ms": 5
    },
    "packet_loss": {
      "lost_packets": 0,
      "total_packets": 125000,
      "loss_percent": 0.0,
      "pass": true,
      "threshold_percent": 0.1
    },
    "retransmits": 0,
    "duration_seconds": 10.05
  }
}
```

---

#### GET /api/v1/test/results
Get results from last completed test.

**Response:** Same as POST /api/v1/test/{session_id}/stop

---

#### POST /api/v1/iperf3/start
Start iperf3 server on a specific port.

**Request:**
```json
{
  "port": 5201
}
```

**Response (201 Created):**
```json
{
  "status": "started",
  "port": 5201,
  "pid": 1234
}
```

**Error Response (409 Conflict):**
```json
{
  "error": {
    "code": "PORT_IN_USE",
    "message": "iperf3 server already running on port 5201",
    "details": {"port": 5201, "pid": 1234},
    "retry_after_seconds": null
  }
}
```

---

#### POST /api/v1/iperf3/stop
Stop iperf3 server on a specific port.

**Request:**
```json
{
  "port": 5201
}
```

**Response:**
```json
{
  "status": "stopped",
  "port": 5201
}
```

---

#### POST /api/v1/iperf3/start-multi
Start multiple iperf3 servers for concurrent testing.

**Request:**
```json
{
  "ports": [5201, 5202, 5203, 5204]
}
```

**Response (201 Created):**
```json
{
  "status": "started",
  "servers": [
    {"port": 5201, "pid": 1234},
    {"port": 5202, "pid": 1235},
    {"port": 5203, "pid": 1236},
    {"port": 5204, "pid": 1237}
  ]
}
```

---

#### POST /api/v1/iperf3/stop-all
Stop all running iperf3 servers.

**Response:**
```json
{
  "status": "stopped",
  "stopped_count": 4
}
```

## File Structure

```
packages/agent/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── health.py        # /health endpoint
│   │   ├── test.py          # /test/* endpoints
│   │   └── iperf3.py        # /iperf3/* endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── iperf3_service.py    # iperf3 process management
│   │   ├── metrics_service.py   # System metrics collection
│   │   └── session_service.py   # Test session management
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py       # Pydantic models
│   │   └── errors.py        # Error codes and responses
│   └── middleware/
│       ├── __init__.py
│       ├── rate_limit.py    # Rate limiting
│       └── error_handler.py # Global error handling
├── config/
│   └── default.json         # Default configuration
├── requirements.txt
└── README.md
```

## Dependencies

```
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0
psutil>=5.9.0
slowapi>=0.1.9
```

## Systemd Service

File: `/etc/systemd/system/networktester-agent.service`

```ini
[Unit]
Description=NetworkTester Agent API
After=network.target

[Service]
Type=simple
User=ntrevean
WorkingDirectory=/home/ntrevean/networktester
ExecStart=/home/ntrevean/networktester/venv/bin/uvicorn packages.agent.src.main:app --host 0.0.0.0 --port 8080
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

## iperf3 JSON Output Parsing

### Overview

The Agent parses iperf3 JSON output (`-J` flag) to extract metrics. This section defines the exact parsing rules and field mappings.

### iperf3 Command Execution

```bash
# TCP throughput test
iperf3 -c <client_ip> -p <port> -t <duration> -P <streams> -J

# UDP test with bandwidth limit
iperf3 -c <client_ip> -p <port> -t <duration> -u -b <bandwidth> -J

# Server mode (Agent runs this)
iperf3 -s -p <port> -J --one-off
```

### TCP JSON Structure (Parsed Fields)

```python
# iperf3_parser.py

def parse_tcp_result(json_output: dict) -> TcpTestResult:
    """Parse TCP iperf3 JSON output."""

    # Validate required fields exist
    if "end" not in json_output:
        raise Iperf3ParseError("Missing 'end' section in iperf3 output")

    end = json_output["end"]

    # Extract throughput (prefer received for accuracy)
    if "sum_received" in end:
        throughput_bps = end["sum_received"]["bits_per_second"]
    elif "sum_sent" in end:
        throughput_bps = end["sum_sent"]["bits_per_second"]
    else:
        raise Iperf3ParseError("Missing throughput data")

    # Extract retransmits (TCP only)
    retransmits = end.get("sum_sent", {}).get("retransmits", 0)

    # Calculate stream averages from intervals for jitter estimation
    intervals = json_output.get("intervals", [])
    interval_throughputs = [
        i["sum"]["bits_per_second"]
        for i in intervals
        if "sum" in i and "bits_per_second" in i["sum"]
    ]

    # Throughput variance as jitter proxy (TCP doesn't have real jitter)
    if len(interval_throughputs) > 1:
        import statistics
        throughput_stdev = statistics.stdev(interval_throughputs)
        throughput_jitter_percent = (throughput_stdev / throughput_bps) * 100
    else:
        throughput_jitter_percent = 0.0

    return TcpTestResult(
        throughput_bps=throughput_bps,
        throughput_mbps=throughput_bps / 1_000_000,
        retransmits=retransmits,
        duration_seconds=end.get("sum_received", {}).get("seconds", 0),
        interval_count=len(intervals),
        throughput_variance_percent=throughput_jitter_percent
    )
```

### UDP JSON Structure (Parsed Fields)

```python
def parse_udp_result(json_output: dict) -> UdpTestResult:
    """Parse UDP iperf3 JSON output."""

    if "end" not in json_output:
        raise Iperf3ParseError("Missing 'end' section in iperf3 output")

    end = json_output["end"]

    # UDP results are in "sum" section
    if "sum" not in end:
        raise Iperf3ParseError("Missing 'sum' section for UDP result")

    udp_sum = end["sum"]

    # Required UDP fields
    required_fields = ["jitter_ms", "lost_packets", "packets", "bits_per_second"]
    for field in required_fields:
        if field not in udp_sum:
            raise Iperf3ParseError(f"Missing required UDP field: {field}")

    # Calculate packet loss percentage
    total_packets = udp_sum["packets"]
    lost_packets = udp_sum["lost_packets"]
    loss_percent = (lost_packets / total_packets * 100) if total_packets > 0 else 0.0

    return UdpTestResult(
        throughput_bps=udp_sum["bits_per_second"],
        throughput_mbps=udp_sum["bits_per_second"] / 1_000_000,
        jitter_ms=udp_sum["jitter_ms"],
        lost_packets=lost_packets,
        total_packets=total_packets,
        loss_percent=loss_percent,
        duration_seconds=udp_sum.get("seconds", 0)
    )
```

### Field Mapping Table

| iperf3 JSON Path | Parsed Field | Unit | Notes |
|------------------|--------------|------|-------|
| `end.sum_received.bits_per_second` | throughput_bps | bps | Primary throughput metric |
| `end.sum_sent.bits_per_second` | throughput_bps | bps | Fallback if received missing |
| `end.sum_sent.retransmits` | retransmits | count | TCP only |
| `end.sum.jitter_ms` | jitter_ms | ms | UDP only |
| `end.sum.lost_packets` | lost_packets | count | UDP only |
| `end.sum.packets` | total_packets | count | UDP only |
| `end.sum_received.seconds` | duration_seconds | s | Actual test duration |
| `intervals[].sum.bits_per_second` | interval_throughput | bps | Per-second metrics |

### Error Handling

```python
class Iperf3ParseError(Exception):
    """Raised when iperf3 output cannot be parsed."""
    pass

class Iperf3ExecutionError(Exception):
    """Raised when iperf3 process fails."""
    pass

def parse_iperf3_error(json_output: dict) -> str:
    """Extract error message from failed iperf3 output."""
    if "error" in json_output:
        return json_output["error"]
    return "Unknown iperf3 error"

# Common error patterns
ERROR_PATTERNS = {
    "unable to connect": "CONNECTION_REFUSED",
    "Connection refused": "CONNECTION_REFUSED",
    "timed out": "TIMEOUT",
    "Address already in use": "PORT_IN_USE",
    "unable to bind": "BIND_FAILED",
    "test timed out": "TEST_TIMEOUT",
    "interrupt": "INTERRUPTED"
}
```

### Sample iperf3 JSON Outputs

#### TCP Success
```json
{
  "start": {
    "test_start": {
      "protocol": "TCP",
      "num_streams": 1,
      "blksize": 131072,
      "duration": 10
    }
  },
  "intervals": [
    {"sum": {"start": 0, "end": 1, "seconds": 1, "bytes": 117440512, "bits_per_second": 939524096}},
    {"sum": {"start": 1, "end": 2, "seconds": 1, "bytes": 118489088, "bits_per_second": 947912704}}
  ],
  "end": {
    "sum_sent": {"bytes": 1177452544, "bits_per_second": 941962035, "retransmits": 0},
    "sum_received": {"bytes": 1176928256, "bits_per_second": 941542604, "seconds": 10.0}
  }
}
```

#### UDP Success
```json
{
  "start": {
    "test_start": {
      "protocol": "UDP",
      "num_streams": 1,
      "blksize": 8192,
      "duration": 10
    }
  },
  "intervals": [
    {"sum": {"start": 0, "end": 1, "seconds": 1, "bytes": 125000000, "bits_per_second": 1000000000}}
  ],
  "end": {
    "sum": {
      "bytes": 1250000000,
      "bits_per_second": 1000000000,
      "jitter_ms": 0.025,
      "lost_packets": 5,
      "packets": 152588,
      "lost_percent": 0.00328,
      "seconds": 10.0
    }
  }
}
```

#### Error Response
```json
{
  "error": "error - unable to connect to server: Connection refused"
}
```

### Validation Rules

```python
def validate_test_result(result: TestResult, thresholds: Thresholds) -> ValidationResult:
    """Validate test results against thresholds."""

    failures = []

    # Throughput check
    if result.throughput_mbps < thresholds.throughput_mbps:
        failures.append(
            f"Throughput {result.throughput_mbps:.1f} Mbps below threshold {thresholds.throughput_mbps} Mbps"
        )

    # Jitter check (UDP only)
    if hasattr(result, 'jitter_ms') and result.jitter_ms > thresholds.jitter_ms:
        failures.append(
            f"Jitter {result.jitter_ms:.2f} ms exceeds threshold {thresholds.jitter_ms} ms"
        )

    # Packet loss check (UDP only)
    if hasattr(result, 'loss_percent') and result.loss_percent > thresholds.packet_loss_percent:
        failures.append(
            f"Packet loss {result.loss_percent:.3f}% exceeds threshold {thresholds.packet_loss_percent}%"
        )

    # Retransmits check (TCP only, warning level)
    if hasattr(result, 'retransmits') and result.retransmits > 100:
        failures.append(
            f"High retransmit count: {result.retransmits}"
        )

    return ValidationResult(
        passed=len(failures) == 0,
        failures=failures
    )
```

## Configuration

File: `~/.networktester/agent-config.json`

```json
{
  "api_port": 8080,
  "api_version": "1.0.0",
  "iperf3": {
    "port_range_start": 5201,
    "port_range_end": 5210,
    "max_concurrent": 10
  },
  "test_interface": "eth0",
  "thresholds": {
    "throughput_mbps": 900,
    "latency_ms": 5,
    "jitter_ms": 2,
    "packet_loss_percent": 0.1
  },
  "test_defaults": {
    "duration_seconds": 10,
    "parallel_streams": 1,
    "timeout_seconds": 60
  },
  "rate_limits": {
    "health": 60,
    "test_start": 10,
    "default": 100
  }
}
```

## Acceptance Criteria

### Must Have
- [ ] Service starts on boot
- [ ] GET /api/v1/health returns valid system metrics
- [ ] POST /api/v1/test/start initiates iperf3 server
- [ ] GET /api/v1/test/{id}/status returns test progress
- [ ] POST /api/v1/test/{id}/stop returns final results
- [ ] Results include throughput, latency, jitter, packet loss
- [ ] Pass/fail determination based on thresholds
- [ ] Multi-port iperf3 support (5201-5210)
- [ ] Standard error response format
- [ ] Rate limiting on all endpoints

### Should Have
- [ ] Configurable thresholds via config file
- [ ] Logging to file with rotation
- [ ] Graceful shutdown
- [ ] API versioning in URL

### Could Have
- [ ] Multiple simultaneous test sessions
- [ ] Historical results storage
- [ ] WebSocket for real-time metrics

## Test Plan

1. **Unit Tests**
   - Test iperf3 output parsing
   - Test metrics calculation
   - Test pass/fail logic
   - Test error response formatting

2. **Integration Tests**
   - Start service, call /api/v1/health
   - Run full test cycle via API
   - Verify iperf3 process management
   - Test multi-port server startup
   - Test rate limiting triggers 429

3. **Manual Tests**
   - Deploy to Agent Pi
   - Call API from Kiosk Pi
   - Verify results match direct iperf3 output
   - Test concurrent iperf3 on multiple ports

## Estimated Effort

- API scaffolding: 1 hour
- iperf3 service: 2 hours
- Metrics parsing: 2 hours
- Session management: 1 hour
- Multi-port support: 1 hour
- Error handling & rate limiting: 1 hour
- Systemd setup: 30 min
- Testing: 2 hours

**Total: ~10-11 hours**
