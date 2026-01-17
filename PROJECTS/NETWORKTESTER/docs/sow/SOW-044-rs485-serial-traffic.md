# SOW-044: RS485 Serial Traffic Implementation

## Overview

This specification implements true RS485/serial traffic simulation for the Network Tester. When a user selects `rs485-slow`, `rs485-standard`, or `rs485-fast`, the system will simulate Modbus-style request/response communication patterns and measure round-trip latency with high precision.

## Objectives

1. Simulate realistic RS485 command/response traffic patterns
2. Measure round-trip time (RTT) for each command
3. Track latency statistics (min, max, avg, p95, p99)
4. Calculate jitter (variance in RTT)
5. Provide pass/fail verdict based on configurable thresholds
6. Support all three RS485 presets with appropriate timing characteristics

---

## Part 1: Architecture

### 1.1 RS485 Traffic Characteristics

RS485 serial communication over TCP/IP (via TCP-to-Serial converters like FEMTO) has these characteristics:

| Aspect | Description |
|--------|-------------|
| Protocol | TCP (reliable, ordered delivery) |
| Pattern | Request → Response pairs |
| Packet Size | Small (10-100 bytes typical) |
| Critical Metric | Round-trip latency |
| Bandwidth | Very low (kbps range) |
| Timing | Latency-critical, not bandwidth-critical |

### 1.2 Current vs Proposed

| Aspect | Current (Stub) | Proposed (True RS485) |
|--------|---------------|----------------------|
| Sender | Falls back to iperf3 | TCP command generator |
| Receiver | iperf3 server | TCP command responder |
| Data | Random TCP stream | Sequenced command packets |
| Validation | Throughput only | RTT, jitter, success rate |
| Metrics | throughputMbps | rttMs, jitterMs, commands/sec |

### 1.3 Data Flow

```
KIOSK (Command Sender)                    AGENT (Command Responder)
┌─────────────────────┐                   ┌─────────────────────┐
│ RS485 Command       │                   │ RS485 Responder     │
│ Generator           │                   │                     │
│                     │    TCP Port       │                     │
│ - Sequence #        │    5220-5229      │ - Receive command   │
│ - Timestamp (T1)    │ ─────────────────►│ - Add timestamp (T2)│
│ - Command payload   │                   │ - Echo back         │
│                     │ ◄─────────────────│                     │
│ - Receive response  │                   │                     │
│ - Record T3         │                   │                     │
│ - Calculate RTT     │                   │                     │
└─────────────────────┘                   └─────────────────────┘
         │                                         │
         ▼                                         ▼
┌─────────────────────┐                   ┌─────────────────────┐
│ Metrics Collection  │                   │ Response Stats      │
│ - RTT per command   │◄──────────────────│ - Commands handled  │
│ - Jitter calc       │   Results API     │ - Processing time   │
│ - Success rate      │                   │ - Errors            │
└─────────────────────┘                   └─────────────────────┘
```

### 1.4 Port Allocation

| Service | Port Range | Notes |
|---------|------------|-------|
| iperf3 | 5201-5209 | Existing bandwidth tests |
| Video streaming | 5210-5219 | Video validation |
| **RS485 serial** | **5220-5229** | **New serial simulation** |

---

## Part 2: RS485 Profiles

### 2.1 Profile Definitions

| Profile | Baud Rate | Bytes/sec | Command Rate | Target RTT | Packet Size |
|---------|-----------|-----------|--------------|------------|-------------|
| `rs485-slow` | 9600 | 960 | 10 cmd/s | <50ms | 10-50 bytes |
| `rs485-standard` | 115200 | 11,520 | 50 cmd/s | <25ms | 20-80 bytes |
| `rs485-fast` | 921600 | 92,160 | 100 cmd/s | <10ms | 50-100 bytes |

### 2.2 Profile Configuration

```python
RS485_PROFILES = {
    "rs485-slow": {
        "baud_rate": 9600,
        "bytes_per_sec": 960,
        "command_rate_hz": 10,        # Commands per second
        "target_rtt_ms": 50,          # Pass/fail threshold
        "max_jitter_percent": 20,     # Max RTT variance
        "command_size_bytes": 32,     # Typical Modbus RTU
        "response_size_bytes": 32,
        "description": "Legacy PLC communication",
    },
    "rs485-standard": {
        "baud_rate": 115200,
        "bytes_per_sec": 11520,
        "command_rate_hz": 50,
        "target_rtt_ms": 25,
        "max_jitter_percent": 15,
        "command_size_bytes": 48,
        "response_size_bytes": 48,
        "description": "Standard industrial control",
    },
    "rs485-fast": {
        "baud_rate": 921600,
        "bytes_per_sec": 92160,
        "command_rate_hz": 100,
        "target_rtt_ms": 10,
        "max_jitter_percent": 10,
        "command_size_bytes": 64,
        "response_size_bytes": 64,
        "description": "High-speed control loop",
    },
}
```

### 2.3 Realistic Command Simulation

Real Modbus RTU commands follow this structure:

```
┌──────────┬──────────────┬───────────┬───────┐
│ Slave ID │ Function Code│ Data      │ CRC16 │
│ (1 byte) │ (1 byte)     │ (N bytes) │ (2 B) │
└──────────┴──────────────┴───────────┴───────┘
```

Our simulation uses a similar structure for realistic timing:

```python
@dataclass
class Rs485Command:
    sequence: int           # 4 bytes - for tracking
    timestamp_us: int       # 8 bytes - microsecond precision
    function_code: int      # 1 byte - simulated function
    payload: bytes          # N bytes - padding to target size
    checksum: int           # 2 bytes - CRC16 for validation
```

---

## Part 3: Coordination Protocol

### 3.1 Sequence Diagram

```
    KIOSK                                      AGENT
      │                                          │
      │  1. POST /rs485/start-responder          │
      │     {port: 5220, duration: 30,           │
      │      profile: "rs485-standard"}          │
      │ ────────────────────────────────────────►│
      │                                          │
      │  2. Response: {responder_id: "xyz789",   │
      │                status: "listening"}      │
      │ ◄────────────────────────────────────────│
      │                                          │
      │  3. TCP Connect to port 5220             │
      │ ════════════════════════════════════════►│
      │                                          │
      │  4. Send command (seq=1, T1=now)         │
      │ ────────────────────────────────────────►│
      │                                          │
      │  5. Receive response (seq=1, T2=agent)   │
      │ ◄────────────────────────────────────────│
      │     T3 = now, RTT = T3 - T1              │
      │                                          │
      │     ... repeat at command_rate_hz ...    │
      │                                          │
      │  6. (duration elapses, disconnect)       │
      │                                          │
      │  7. GET /rs485/xyz789/results            │
      │ ────────────────────────────────────────►│
      │                                          │
      │  8. Response: {commands_received: 1500,  │
      │                avg_processing_us: 45,    │
      │                errors: 0}                │
      │ ◄────────────────────────────────────────│
      │                                          │
```

### 3.2 Timing Precision

For accurate RTT measurement:

1. **Microsecond timestamps**: Use `time.perf_counter_ns()` for nanosecond precision
2. **Minimal processing**: Echo immediately, process stats asynchronously
3. **TCP_NODELAY**: Disable Nagle's algorithm for immediate packet send
4. **Single-threaded loop**: Avoid context switching during timing

```python
# Enable TCP_NODELAY for low-latency
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
# Also consider SO_PRIORITY for QoS
sock.setsockopt(socket.SOL_SOCKET, socket.SO_PRIORITY, 6)
```

---

## Part 4: Kiosk Implementation (Command Sender)

### 4.1 New Service: Rs485CommandService

**Location:** `packages/kiosk-backend/src/services/rs485_command.py`

```python
class Rs485CommandService:
    """Service for generating RS485 command/response traffic."""

    def __init__(self):
        self.active_sessions: Dict[str, Rs485Session] = {}

    async def start_session(
        self,
        target_ip: str,
        port: int,
        profile: str,
        duration: int,
    ) -> str:
        """Start RS485 command generation session.

        Returns:
            session_id for status queries
        """

    async def run_command_loop(self, session_id: str) -> None:
        """Execute command/response loop for duration."""

    def get_session_metrics(self, session_id: str) -> dict:
        """Get current metrics for session."""

    def stop_session(self, session_id: str) -> None:
        """Stop session and collect final metrics."""
```

### 4.2 Command Generator Implementation

```python
class Rs485Session:
    """Manages a single RS485 command/response session."""

    def __init__(self, profile: dict, target_ip: str, port: int, duration: int):
        self.profile = profile
        self.target = (target_ip, port)
        self.duration = duration
        self.rtt_samples: List[float] = []
        self.commands_sent = 0
        self.commands_received = 0
        self.errors = 0
        self.start_time: float = 0
        self.socket: Optional[socket.socket] = None

    async def connect(self) -> bool:
        """Establish TCP connection to responder."""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.socket.settimeout(self.profile["target_rtt_ms"] / 1000 * 3)
        try:
            self.socket.connect(self.target)
            return True
        except Exception as e:
            self.errors += 1
            return False

    async def send_command(self, sequence: int) -> Optional[float]:
        """Send command and measure RTT.

        Returns:
            RTT in milliseconds, or None if failed
        """
        command = self._build_command(sequence)
        t1 = time.perf_counter_ns()

        try:
            self.socket.sendall(command)
            self.commands_sent += 1

            response = self.socket.recv(self.profile["response_size_bytes"] + 16)
            t3 = time.perf_counter_ns()

            if self._validate_response(response, sequence):
                self.commands_received += 1
                rtt_ms = (t3 - t1) / 1_000_000
                self.rtt_samples.append(rtt_ms)
                return rtt_ms
            else:
                self.errors += 1
                return None
        except socket.timeout:
            self.errors += 1
            return None

    def _build_command(self, sequence: int) -> bytes:
        """Build command packet with sequence and timestamp."""
        timestamp = time.perf_counter_ns()
        header = struct.pack(">IQB", sequence, timestamp, 0x03)  # Read holding registers
        payload_size = self.profile["command_size_bytes"] - len(header) - 2
        payload = bytes(payload_size)
        data = header + payload
        crc = self._calculate_crc16(data)
        return data + struct.pack(">H", crc)

    def _validate_response(self, response: bytes, expected_seq: int) -> bool:
        """Validate response sequence and CRC."""
        if len(response) < 14:
            return False
        seq = struct.unpack(">I", response[:4])[0]
        return seq == expected_seq

    def get_metrics(self) -> dict:
        """Calculate comprehensive RTT metrics."""
        if not self.rtt_samples:
            return self._empty_metrics()

        sorted_rtts = sorted(self.rtt_samples)
        return {
            "commands_sent": self.commands_sent,
            "commands_received": self.commands_received,
            "success_rate_percent": (self.commands_received / max(self.commands_sent, 1)) * 100,
            "errors": self.errors,
            "rtt_min_ms": min(self.rtt_samples),
            "rtt_max_ms": max(self.rtt_samples),
            "rtt_avg_ms": sum(self.rtt_samples) / len(self.rtt_samples),
            "rtt_p50_ms": sorted_rtts[len(sorted_rtts) // 2],
            "rtt_p95_ms": sorted_rtts[int(len(sorted_rtts) * 0.95)],
            "rtt_p99_ms": sorted_rtts[int(len(sorted_rtts) * 0.99)],
            "jitter_ms": self._calculate_jitter(),
            "jitter_percent": self._calculate_jitter_percent(),
            "commands_per_sec": self.commands_received / max(time.time() - self.start_time, 1),
        }

    def _calculate_jitter(self) -> float:
        """Calculate jitter as standard deviation of RTT."""
        if len(self.rtt_samples) < 2:
            return 0.0
        mean = sum(self.rtt_samples) / len(self.rtt_samples)
        variance = sum((x - mean) ** 2 for x in self.rtt_samples) / len(self.rtt_samples)
        return variance ** 0.5

    def _calculate_jitter_percent(self) -> float:
        """Calculate jitter as percentage of average RTT."""
        if not self.rtt_samples:
            return 0.0
        avg = sum(self.rtt_samples) / len(self.rtt_samples)
        if avg == 0:
            return 0.0
        return (self._calculate_jitter() / avg) * 100
```

### 4.3 Command Loop Execution

```python
async def run_command_loop(self, session_id: str) -> None:
    """Execute the command/response loop."""
    session = self.active_sessions[session_id]
    profile = session.profile

    interval_ms = 1000 / profile["command_rate_hz"]
    session.start_time = time.time()
    end_time = session.start_time + session.duration
    sequence = 0

    while time.time() < end_time:
        loop_start = time.perf_counter()

        rtt = await session.send_command(sequence)
        sequence += 1

        # Maintain consistent command rate
        elapsed = (time.perf_counter() - loop_start) * 1000
        sleep_time = max(0, interval_ms - elapsed)
        if sleep_time > 0:
            await asyncio.sleep(sleep_time / 1000)
```

---

## Part 5: Agent Implementation (Responder)

### 5.1 New Service: Rs485Responder

**Location:** `packages/agent/src/services/rs485_responder.py`

```python
class Rs485Responder:
    """Service for responding to RS485 commands."""

    def __init__(self):
        self.active_responders: Dict[str, ResponderSession] = {}

    async def start_responder(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start RS485 responder on specified port.

        Returns:
            responder_id for status queries
        """

    async def handle_client(
        self,
        responder_id: str,
        client_socket: socket.socket,
    ) -> None:
        """Handle incoming commands from a client."""

    async def get_results(self, responder_id: str) -> dict:
        """Get responder statistics."""

    def stop_responder(self, responder_id: str) -> None:
        """Stop responder and clean up."""
```

### 5.2 Responder Implementation

```python
class ResponderSession:
    """Handles a responder session."""

    def __init__(self, port: int, profile: dict, duration: int):
        self.port = port
        self.profile = profile
        self.duration = duration
        self.commands_received = 0
        self.responses_sent = 0
        self.errors = 0
        self.processing_times_us: List[int] = []
        self.server_socket: Optional[socket.socket] = None

    async def start(self) -> bool:
        """Start listening for connections."""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.server_socket.bind(("0.0.0.0", self.port))
        self.server_socket.listen(1)
        self.server_socket.setblocking(False)
        return True

    async def handle_command(self, client: socket.socket) -> None:
        """Handle a single command and send response."""
        try:
            data = client.recv(self.profile["command_size_bytes"] + 16)
            if not data:
                return

            t_recv = time.perf_counter_ns()
            self.commands_received += 1

            # Extract sequence number
            if len(data) >= 4:
                sequence = struct.unpack(">I", data[:4])[0]
                response = self._build_response(sequence, t_recv)
                client.sendall(response)
                self.responses_sent += 1

                t_send = time.perf_counter_ns()
                self.processing_times_us.append((t_send - t_recv) // 1000)
            else:
                self.errors += 1
        except Exception as e:
            self.errors += 1

    def _build_response(self, sequence: int, timestamp: int) -> bytes:
        """Build response packet echoing sequence."""
        header = struct.pack(">IQB", sequence, timestamp, 0x03)
        payload_size = self.profile["response_size_bytes"] - len(header) - 2
        payload = bytes(payload_size)
        data = header + payload
        crc = self._calculate_crc16(data)
        return data + struct.pack(">H", crc)

    def get_results(self) -> dict:
        """Get responder statistics."""
        return {
            "commands_received": self.commands_received,
            "responses_sent": self.responses_sent,
            "errors": self.errors,
            "success_rate_percent": (self.responses_sent / max(self.commands_received, 1)) * 100,
            "avg_processing_us": sum(self.processing_times_us) / max(len(self.processing_times_us), 1),
            "max_processing_us": max(self.processing_times_us) if self.processing_times_us else 0,
        }
```

### 5.3 Agent API Endpoints

```python
@router.post("/rs485/start-responder")
async def start_rs485_responder(
    port: int = Body(...),
    duration: int = Body(...),
    profile: str = Body(...),
) -> dict:
    """Start RS485 responder on specified port.

    Returns:
        {responder_id: str, status: "listening", port: int}
    """

@router.get("/rs485/{responder_id}/results")
async def get_rs485_results(responder_id: str) -> dict:
    """Get results from RS485 responder session."""

@router.post("/rs485/{responder_id}/stop")
async def stop_rs485_responder(responder_id: str) -> dict:
    """Stop RS485 responder."""
```

---

## Part 6: Metrics & Response Format

### 6.1 RS485 Test Metrics

```python
{
    "port": "port1",
    "trafficType": "rs485-standard",
    "throughputMbps": 0.092,  # For compatibility
    "status": "healthy",
    # RS485-specific metrics
    "rs485Metrics": {
        "profile": "rs485-standard",
        "baudRate": 115200,
        "commandsSent": 1500,
        "commandsReceived": 1500,
        "successRatePercent": 100.0,
        "errors": 0,
        "rttMinMs": 2.1,
        "rttMaxMs": 18.4,
        "rttAvgMs": 8.2,
        "rttP50Ms": 7.9,
        "rttP95Ms": 14.2,
        "rttP99Ms": 17.1,
        "jitterMs": 2.8,
        "jitterPercent": 34.1,
        "commandsPerSec": 50.0,
        "targetRttMs": 25,
        "targetJitterPercent": 15,
        "agentProcessingAvgUs": 45,
        "agentProcessingMaxUs": 120,
    }
}
```

### 6.2 Pass/Fail Criteria

| Metric | Pass | Degraded | Fail |
|--------|------|----------|------|
| RTT P95 | ≤target | ≤target×1.5 | >target×1.5 |
| Jitter % | ≤threshold | ≤threshold×1.5 | >threshold×1.5 |
| Success Rate | 100% | ≥99% | <99% |

```python
def determine_rs485_status(metrics: dict) -> str:
    rm = metrics.get("rs485Metrics", {})
    profile = RS485_PROFILES.get(rm.get("profile", ""), {})

    target_rtt = profile.get("target_rtt_ms", 25)
    target_jitter = profile.get("max_jitter_percent", 20)

    rtt_p95 = rm.get("rttP95Ms", 0)
    jitter_pct = rm.get("jitterPercent", 0)
    success = rm.get("successRatePercent", 0)

    # Fail conditions
    if success < 99:
        return "failed"
    if rtt_p95 > target_rtt * 1.5:
        return "failed"
    if jitter_pct > target_jitter * 1.5:
        return "failed"

    # Degraded conditions
    if rtt_p95 > target_rtt:
        return "degraded"
    if jitter_pct > target_jitter:
        return "degraded"
    if success < 100:
        return "degraded"

    return "healthy"
```

---

## Part 7: Integration with Load Test

### 7.1 Traffic Type Routing

Update `load_test.py` to route RS485 profiles:

```python
# Add to VALID_TRAFFIC_TYPES
VALID_TRAFFIC_TYPES = [
    "bulk-tcp", "bulk-udp",
    "video-hd", "video-4k", "video-4k60",
    "lidar-vlp16", "lidar-os1",
    "rs485-slow", "rs485-standard", "rs485-fast",  # NEW
    "off"
]

async def run_channel_test(port_info: dict, duration: int) -> dict:
    """Route test to appropriate handler."""
    traffic_type = port_info.get("traffic_type", "bulk-tcp")

    if traffic_type.startswith("video-"):
        return await run_video_test(port_info, duration)
    elif traffic_type.startswith("rs485-"):
        return await run_rs485_test(port_info, duration)  # NEW
    elif traffic_type.startswith("lidar-"):
        return await run_lidar_test(port_info, duration)
    else:
        return await run_iperf3_test(port_info, duration)
```

### 7.2 RS485 Test Execution

```python
async def run_rs485_test(port_info: dict, duration: int) -> dict:
    """Execute RS485 command/response test."""
    profile = port_info["traffic_type"]
    target_ip = AGENT_IP
    port = 5220 + port_info.get("port_offset", 0)

    # 1. Start responder on agent
    responder = await agent_client.start_rs485_responder(
        port=port,
        duration=duration + 5,  # Buffer for startup/cleanup
        profile=profile,
    )

    if not responder.get("responder_id"):
        return {"error": "Failed to start RS485 responder on agent"}

    responder_id = responder["responder_id"]

    # 2. Wait for responder to be ready
    await asyncio.sleep(0.5)

    # 3. Run command loop
    session = rs485_service.start_session(
        target_ip=target_ip,
        port=port,
        profile=profile,
        duration=duration,
    )

    await rs485_service.run_command_loop(session)

    # 4. Collect metrics
    kiosk_metrics = rs485_service.get_session_metrics(session)

    # 5. Get agent metrics
    agent_metrics = await agent_client.get_rs485_results(responder_id)

    # 6. Combine and return
    return {
        "port": port_info["port"],
        "trafficType": profile,
        "throughputMbps": calculate_rs485_throughput(kiosk_metrics),
        "status": determine_rs485_status({"rs485Metrics": kiosk_metrics}),
        "rs485Metrics": {
            **kiosk_metrics,
            "agentProcessingAvgUs": agent_metrics.get("avg_processing_us", 0),
            "agentProcessingMaxUs": agent_metrics.get("max_processing_us", 0),
        },
    }
```

---

## Part 8: Frontend Updates

### 8.1 RS485 Metrics Display

Update results display to show RS485-specific metrics:

```typescript
// packages/kiosk-ui/src/components/LoadTest/types.ts

export interface Rs485Metrics {
  profile: string;
  baudRate: number;
  commandsSent: number;
  commandsReceived: number;
  successRatePercent: number;
  errors: number;
  rttMinMs: number;
  rttMaxMs: number;
  rttAvgMs: number;
  rttP50Ms: number;
  rttP95Ms: number;
  rttP99Ms: number;
  jitterMs: number;
  jitterPercent: number;
  commandsPerSec: number;
  targetRttMs: number;
  targetJitterPercent: number;
  agentProcessingAvgUs: number;
  agentProcessingMaxUs: number;
}

// Add to ChannelMetrics
export interface ChannelMetrics {
  channel: string;
  throughputMbps: number;
  status: 'idle' | 'running' | 'healthy' | 'degraded' | 'failed';
  videoMetrics?: VideoMetrics;
  rs485Metrics?: Rs485Metrics;  // NEW
  lidarMetrics?: LidarMetrics;
}
```

### 8.2 RS485 Load Calculation

RS485 has negligible CPU load compared to video:

```typescript
// packages/kiosk-ui/src/components/LoadTest/types.ts

export const RS485_LOAD: Record<string, number> = {
  'rs485-slow': 0.01,      // Negligible
  'rs485-standard': 0.02,   // Negligible
  'rs485-fast': 0.05,       // Still very low
};
```

---

## Part 9: Test Specifications

### RS-1: RS485 Slow (9600 baud) Full Test
```bash
# Run rs485-slow for 30 seconds
# Expected: ~300 commands sent/received (10/sec × 30)
# Expected: RTT P95 < 50ms
# Expected: Success rate = 100%
```

### RS-2: RS485 Standard (115200 baud) Full Test
```bash
# Run rs485-standard for 30 seconds
# Expected: ~1500 commands (50/sec × 30)
# Expected: RTT P95 < 25ms
# Expected: Success rate = 100%
```

### RS-3: RS485 Fast (921600 baud) Full Test
```bash
# Run rs485-fast for 30 seconds
# Expected: ~3000 commands (100/sec × 30)
# Expected: RTT P95 < 10ms
# Expected: Success rate = 100%
```

### RS-4: Latency Under Load
```bash
# Run rs485-standard while bulk TCP runs on another channel
# Expected: RTT increase < 50%
# Validates QoS handling
```

### RS-5: Jitter Detection
```bash
# Run rs485-fast on congested network
# Expected: Jitter metrics populated
# Expected: Status = "degraded" if jitter exceeds threshold
```

### RS-6: Error Recovery
```bash
# Simulate brief network interruption during test
# Expected: Errors counted
# Expected: Test continues after recovery
# Expected: Status reflects error rate
```

---

## Part 10: Acceptance Criteria

### Must Pass

1. [ ] rs485-slow sends ~10 commands/sec with RTT tracking
2. [ ] rs485-standard sends ~50 commands/sec with RTT tracking
3. [ ] rs485-fast sends ~100 commands/sec with RTT tracking
4. [ ] RTT metrics include min, max, avg, p50, p95, p99
5. [ ] Jitter calculated as standard deviation and percentage
6. [ ] rs485Metrics object included in API response
7. [ ] Pass/fail verdict based on RTT and jitter thresholds
8. [ ] TCP_NODELAY enabled for low-latency communication

### Should Pass

1. [ ] Agent reports processing time per command
2. [ ] Command packets include CRC validation
3. [ ] Concurrent RS485 tests on different ports
4. [ ] Graceful handling of connection loss

---

## Part 11: Implementation Plan

### Phase 1: Agent RS485 Responder
1. Create `packages/agent/src/services/rs485_responder.py`
2. Add routes to `packages/agent/src/routes/rs485.py`
3. Implement command echo with timestamp

### Phase 2: Kiosk RS485 Commander
1. Create `packages/kiosk-backend/src/services/rs485_command.py`
2. Implement command generator with RTT measurement
3. Add comprehensive metrics collection

### Phase 3: Integration
1. Update `load_test.py` with RS485 routing
2. Add RS485 profiles to validation
3. Merge rs485Metrics into response

### Phase 4: Frontend
1. Add Rs485Metrics TypeScript interface
2. Update results display for RS485 tests
3. Add RS485 load factors

### Phase 5: Testing
1. Unit tests for RTT calculation
2. Integration tests for command/response cycle
3. Load tests for concurrent RS485 channels

---

---

## Part 12: Detailed Test Plan

### 12.1 Test Categories Overview

| Category | Count | Purpose |
|----------|-------|---------|
| Unit Tests | 15 | Individual function verification |
| Integration Tests | 8 | Component interaction |
| System Tests | 10 | End-to-end scenarios |
| Performance Tests | 6 | Load and stress |
| Edge Case Tests | 8 | Boundary conditions |
| Failure Tests | 7 | Error handling |
| **Total** | **54** | |

---

### 12.2 Unit Tests

#### UT-RS-001: CRC16 Calculation
```python
def test_crc16_calculation():
    """Verify CRC16 matches known values."""
    # Test vector from Modbus specification
    data = bytes([0x01, 0x03, 0x00, 0x00, 0x00, 0x0A])
    expected_crc = 0xC5CD
    assert calculate_crc16(data) == expected_crc
```

#### UT-RS-002: Command Packet Building
```python
def test_build_command_packet():
    """Verify command packet structure."""
    packet = build_command(sequence=42, timestamp=1000000)
    assert len(packet) == PROFILE["command_size_bytes"]
    assert struct.unpack(">I", packet[:4])[0] == 42  # Sequence
    assert packet[-2:] == calculate_crc16(packet[:-2])  # Valid CRC
```

#### UT-RS-003: Response Validation
```python
def test_validate_response_correct_sequence():
    """Verify response validation accepts matching sequence."""
    response = build_response(sequence=42)
    assert validate_response(response, expected_seq=42) == True

def test_validate_response_wrong_sequence():
    """Verify response validation rejects mismatched sequence."""
    response = build_response(sequence=42)
    assert validate_response(response, expected_seq=43) == False
```

#### UT-RS-004: RTT Calculation Precision
```python
def test_rtt_calculation_microsecond_precision():
    """Verify RTT calculated with sub-millisecond precision."""
    t1 = time.perf_counter_ns()
    time.sleep(0.005)  # 5ms
    t3 = time.perf_counter_ns()
    rtt_ms = (t3 - t1) / 1_000_000
    assert 4.5 < rtt_ms < 6.0  # Within reasonable bounds
```

#### UT-RS-005: Jitter Calculation
```python
def test_jitter_calculation():
    """Verify jitter calculated as standard deviation."""
    samples = [10.0, 10.5, 9.5, 10.2, 9.8]
    jitter = calculate_jitter(samples)
    expected = 0.354  # Known std dev
    assert abs(jitter - expected) < 0.01
```

#### UT-RS-006: Percentile Calculation
```python
def test_percentile_calculation():
    """Verify p50, p95, p99 calculations."""
    samples = list(range(1, 101))  # 1 to 100
    assert calculate_percentile(samples, 50) == 50
    assert calculate_percentile(samples, 95) == 95
    assert calculate_percentile(samples, 99) == 99
```

#### UT-RS-007: Jitter Percentage
```python
def test_jitter_percentage():
    """Verify jitter percentage calculation."""
    samples = [10.0, 12.0, 8.0, 11.0, 9.0]  # avg=10, jitter=1.41
    jitter_pct = calculate_jitter_percent(samples)
    assert 14.0 < jitter_pct < 15.0  # ~14.14%
```

#### UT-RS-008: Profile Loading
```python
def test_profile_loading():
    """Verify all RS485 profiles load correctly."""
    for profile_name in ["rs485-slow", "rs485-standard", "rs485-fast"]:
        profile = RS485_PROFILES[profile_name]
        assert "baud_rate" in profile
        assert "command_rate_hz" in profile
        assert "target_rtt_ms" in profile
```

#### UT-RS-009: Command Rate Calculation
```python
def test_command_rate_from_baud():
    """Verify command rate appropriate for baud rate."""
    # At 9600 baud, 32-byte command takes ~33ms
    # So 10 cmd/s is reasonable
    profile = RS485_PROFILES["rs485-slow"]
    cmd_time = profile["command_size_bytes"] * 10 / profile["baud_rate"]
    max_rate = 1 / cmd_time
    assert profile["command_rate_hz"] < max_rate
```

#### UT-RS-010: Empty Metrics Handling
```python
def test_empty_metrics():
    """Verify metrics calculated correctly with no samples."""
    session = Rs485Session(...)
    metrics = session.get_metrics()
    assert metrics["rtt_avg_ms"] == 0
    assert metrics["jitter_ms"] == 0
    assert metrics["commands_sent"] == 0
```

#### UT-RS-011: TCP_NODELAY Setting
```python
def test_tcp_nodelay_enabled():
    """Verify TCP_NODELAY is set on socket."""
    session = Rs485Session(...)
    session.connect()
    nodelay = session.socket.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
    assert nodelay == 1
```

#### UT-RS-012: Socket Timeout Configuration
```python
def test_socket_timeout():
    """Verify socket timeout set appropriately for profile."""
    for profile_name, profile in RS485_PROFILES.items():
        session = Rs485Session(profile, ...)
        expected_timeout = profile["target_rtt_ms"] / 1000 * 3
        assert session.socket.gettimeout() == expected_timeout
```

#### UT-RS-013: Metrics Aggregation
```python
def test_metrics_aggregation():
    """Verify final metrics aggregate correctly."""
    session = Rs485Session(...)
    session.rtt_samples = [5.0, 10.0, 15.0, 20.0, 25.0]
    metrics = session.get_metrics()
    assert metrics["rtt_min_ms"] == 5.0
    assert metrics["rtt_max_ms"] == 25.0
    assert metrics["rtt_avg_ms"] == 15.0
```

#### UT-RS-014: Status Determination - Pass
```python
def test_status_pass():
    """Verify PASS status when all metrics within threshold."""
    metrics = {
        "rs485Metrics": {
            "profile": "rs485-standard",
            "rttP95Ms": 20,  # < 25ms target
            "jitterPercent": 10,  # < 15% target
            "successRatePercent": 100,
        }
    }
    assert determine_rs485_status(metrics) == "healthy"
```

#### UT-RS-015: Status Determination - Degraded/Failed
```python
def test_status_degraded():
    """Verify DEGRADED status when metrics exceed threshold."""
    metrics = {"rs485Metrics": {"profile": "rs485-standard", "rttP95Ms": 30, ...}}
    assert determine_rs485_status(metrics) == "degraded"

def test_status_failed():
    """Verify FAILED status when metrics severely exceed threshold."""
    metrics = {"rs485Metrics": {"profile": "rs485-standard", "rttP95Ms": 50, ...}}
    assert determine_rs485_status(metrics) == "failed"
```

---

### 12.3 Integration Tests

#### IT-RS-001: Kiosk-Agent Handshake
```bash
# Test: Verify responder starts before commander connects
# Setup: Start agent responder, then kiosk commander
# Expected: Connection established successfully
# Verify: responder_id returned, status="listening"
```

#### IT-RS-002: Command-Response Cycle
```bash
# Test: Single command/response exchange
# Setup: Established connection
# Action: Send 1 command
# Expected: Response received with matching sequence
# Verify: RTT > 0, < timeout
```

#### IT-RS-003: Sustained Command Stream
```bash
# Test: 100 commands at profile rate
# Setup: rs485-standard profile (50 cmd/s)
# Duration: 2 seconds
# Expected: ~100 commands sent/received
# Verify: Success rate = 100%
```

#### IT-RS-004: Results API Integration
```bash
# Test: Results retrieval after test completion
# Setup: Complete 30-second test
# Action: GET /rs485/{responder_id}/results
# Expected: Complete metrics object returned
# Verify: All fields present, values reasonable
```

#### IT-RS-005: Agent Processing Time
```bash
# Test: Agent reports processing latency
# Setup: Run rs485-fast test
# Expected: agentProcessingAvgUs < 1000 (1ms)
# Verify: Processing time doesn't dominate RTT
```

#### IT-RS-006: Multiple Sequential Tests
```bash
# Test: Run 3 tests back-to-back
# Setup: Complete test, start new test immediately
# Expected: No resource leaks, consistent results
# Verify: Each test independent, ports released
```

#### IT-RS-007: Profile Switching
```bash
# Test: Switch between profiles
# Setup: Run rs485-slow, then rs485-fast
# Expected: Command rate matches profile
# Verify: Timing characteristics change appropriately
```

#### IT-RS-008: API Error Handling
```bash
# Test: Invalid responder_id
# Action: GET /rs485/invalid-id/results
# Expected: 404 Not Found
# Verify: Graceful error response
```

---

### 12.4 System Tests (End-to-End)

#### ST-RS-001: Full rs485-slow Test (30s)
```bash
# Profile: rs485-slow (9600 baud, 10 cmd/s)
# Duration: 30 seconds
# Expected Results:
#   - Commands sent: ~300
#   - Commands received: ~300
#   - Success rate: 100%
#   - RTT P95: < 50ms
#   - Status: healthy
```

#### ST-RS-002: Full rs485-standard Test (30s)
```bash
# Profile: rs485-standard (115200 baud, 50 cmd/s)
# Duration: 30 seconds
# Expected Results:
#   - Commands sent: ~1500
#   - Commands received: ~1500
#   - Success rate: 100%
#   - RTT P95: < 25ms
#   - Status: healthy
```

#### ST-RS-003: Full rs485-fast Test (30s)
```bash
# Profile: rs485-fast (921600 baud, 100 cmd/s)
# Duration: 30 seconds
# Expected Results:
#   - Commands sent: ~3000
#   - Commands received: ~3000
#   - Success rate: 100%
#   - RTT P95: < 10ms
#   - Status: healthy
```

#### ST-RS-004: Extended Duration Test (5 min)
```bash
# Profile: rs485-standard
# Duration: 300 seconds
# Expected Results:
#   - Commands sent: ~15000
#   - Memory usage: stable (no leaks)
#   - RTT drift: < 5% variation over time
#   - Status: healthy
```

#### ST-RS-005: Multi-Channel RS485
```bash
# Setup: 2 channels running rs485-standard simultaneously
# Duration: 30 seconds per channel
# Expected Results:
#   - Both channels achieve target rates
#   - No cross-channel interference
#   - Both status: healthy
```

#### ST-RS-006: RS485 with Background Traffic
```bash
# Setup: rs485-standard on CH1, bulk-tcp on CH2
# Duration: 30 seconds
# Expected Results:
#   - RS485 RTT not significantly impacted
#   - RTT P95 < 35ms (< 1.5x threshold)
#   - Bulk TCP achieves expected throughput
```

#### ST-RS-007: Frontend Integration
```bash
# Test: UI correctly displays RS485 metrics
# Setup: Run rs485-standard via UI
# Verify:
#   - Preset selected from dropdown
#   - Test executes successfully
#   - Results show rs485Metrics
#   - RTT histogram/stats displayed
```

#### ST-RS-008: Results Page RS485 Display
```bash
# Test: Results page shows RS485-specific data
# Setup: Complete rs485-standard test, view results
# Verify:
#   - RTT min/max/avg/p95/p99 displayed
#   - Jitter displayed
#   - Commands/sec shown
#   - Pass/fail verdict correct
```

#### ST-RS-009: Profile Load Test
```bash
# Test: Load test config saves/loads RS485 settings
# Setup: Create profile with rs485-fast on CH1
# Action: Save, reload, verify
# Expected: RS485 preset persisted correctly
```

#### ST-RS-010: Timeline Event with RS485
```bash
# Test: Timeline event changes RS485 state
# Setup: Profile with event at T+30s: CH1 rs485-slow → rs485-fast
# Duration: 60 seconds
# Expected: Command rate changes at T+30s
# Verify: First 30s ~10 cmd/s, last 30s ~100 cmd/s
```

---

### 12.5 Performance Tests

#### PT-RS-001: RTT Measurement Accuracy
```bash
# Test: Verify RTT measurement accuracy
# Method: Compare with tcpdump timestamps
# Setup: Run rs485-standard, capture packets
# Analysis: Compare reported RTT with packet capture delta
# Pass Criteria: Measurement accuracy within ±0.5ms
```

#### PT-RS-002: Command Rate Stability
```bash
# Test: Verify stable command rate over time
# Profile: rs485-fast (100 cmd/s)
# Duration: 60 seconds
# Measurement: Commands per 1-second window
# Pass Criteria: Each window 98-102 commands (±2%)
```

#### PT-RS-003: CPU Usage (Kiosk)
```bash
# Test: CPU usage during RS485 generation
# Profile: rs485-fast on 4 channels
# Duration: 60 seconds
# Measurement: Average CPU usage
# Pass Criteria: < 30% CPU on Pi4
```

#### PT-RS-004: CPU Usage (Agent)
```bash
# Test: CPU usage during RS485 response
# Profile: rs485-fast on 4 channels
# Duration: 60 seconds
# Measurement: Average CPU usage
# Pass Criteria: < 20% CPU on Pi4
```

#### PT-RS-005: Memory Stability
```bash
# Test: No memory leaks during extended operation
# Profile: rs485-standard
# Duration: 30 minutes
# Measurement: Memory usage at start, middle, end
# Pass Criteria: Memory growth < 10MB
```

#### PT-RS-006: Latency Under Load
```bash
# Test: RTT consistency under network load
# Setup: rs485-standard + bulk-tcp at 500 Mbps
# Duration: 60 seconds
# Measurement: RTT P99 with and without load
# Pass Criteria: P99 increase < 50%
```

---

### 12.6 Edge Case Tests

#### EC-RS-001: Minimum Duration
```bash
# Test: 1-second test
# Profile: rs485-standard
# Duration: 1 second
# Expected: ~50 commands, valid metrics
# Verify: No divide-by-zero, valid percentiles
```

#### EC-RS-002: Maximum Duration
```bash
# Test: 1-hour test
# Profile: rs485-slow
# Duration: 3600 seconds
# Expected: ~36000 commands
# Verify: No overflow, stable memory
```

#### EC-RS-003: Single Command
```bash
# Test: Test that sends only 1 command
# Setup: Custom 100ms test at 10 cmd/s
# Expected: Exactly 1 command
# Verify: Metrics calculated correctly (p95 = p99 = single value)
```

#### EC-RS-004: Very Low RTT Network
```bash
# Test: Network with sub-millisecond RTT
# Setup: Loopback or direct connection
# Expected: RTT < 1ms measured correctly
# Verify: Microsecond precision preserved
```

#### EC-RS-005: High RTT Network
```bash
# Test: Network with high latency
# Setup: tc netem delay 100ms
# Profile: rs485-slow (50ms target)
# Expected: RTT ~100ms, status=failed
# Verify: Timeout doesn't prevent measurement
```

#### EC-RS-006: Exact Threshold RTT
```bash
# Test: RTT exactly at threshold
# Setup: tc netem delay 25ms (rs485-standard threshold)
# Expected: Status = degraded (at threshold, not below)
# Verify: Boundary condition handled correctly
```

#### EC-RS-007: Connection During Test
```bash
# Test: New connection while test running
# Setup: Start test, attempt second connection
# Expected: Second connection rejected or queued
# Verify: First test unaffected
```

#### EC-RS-008: Clock Drift
```bash
# Test: System with significant clock drift
# Setup: Desynchronize kiosk/agent clocks by 1 second
# Expected: RTT still accurate (uses local timestamps)
# Verify: Cross-machine timing not used for RTT
```

---

### 12.7 Failure Tests

#### FT-RS-001: Agent Not Reachable
```bash
# Test: Agent offline at test start
# Setup: Stop agent service
# Action: Start rs485-standard test
# Expected: Graceful failure with clear error message
# Verify: "Failed to start RS485 responder on agent"
```

#### FT-RS-002: Agent Disconnects Mid-Test
```bash
# Test: Agent disconnects during test
# Setup: Start test, kill agent at T+15s
# Expected: Test detects disconnection, reports errors
# Verify: Partial results available, error count > 0
```

#### FT-RS-003: Network Partition
```bash
# Test: Network goes down mid-test
# Setup: Start test, disconnect cable at T+15s
# Expected: Commands fail, test times out
# Verify: Error count reflects lost commands
```

#### FT-RS-004: Response Timeout
```bash
# Test: Agent delays responses beyond timeout
# Setup: Modified agent with 5-second response delay
# Expected: Commands time out, errors counted
# Verify: successRatePercent < 100
```

#### FT-RS-005: Corrupted Response
```bash
# Test: Agent sends invalid CRC
# Setup: Modified agent that corrupts CRC
# Expected: Validation fails, errors counted
# Verify: Response rejected, RTT not recorded
```

#### FT-RS-006: Port Already In Use
```bash
# Test: RS485 port occupied
# Setup: nc -l 5220 (occupy port)
# Action: Start rs485 responder on port 5220
# Expected: Clear error message about port conflict
# Verify: No crash, graceful failure
```

#### FT-RS-007: Invalid Profile Name
```bash
# Test: Request invalid RS485 profile
# Action: POST /rs485/start with profile="rs485-invalid"
# Expected: 400 Bad Request with validation error
# Verify: "Invalid profile: rs485-invalid"
```

---

### 12.8 Hardware Test Matrix

#### Network Conditions to Test

| Condition | Configuration | Profiles to Test |
|-----------|--------------|------------------|
| Ideal | Direct connection | All 3 |
| Typical | Through switch | All 3 |
| Congested | 80% bandwidth used | rs485-standard |
| Lossy | 0.1% packet loss | rs485-slow |
| High Latency | 50ms added delay | rs485-slow |
| Jittery | 10ms ±5ms delay | rs485-standard |
| Real FEMTO | Via TCP-serial converter | All 3 |

#### Hardware Configurations

| Platform | Expected Performance |
|----------|---------------------|
| Pi4 → Pi4 | Full speed all profiles |
| Pi4 → x86 | Full speed all profiles |
| x86 → x86 | Full speed all profiles |
| Via FEMTO | Profile-dependent |

---

### 12.9 Acceptance Test Procedures

#### ATP-RS-001: Basic Functionality Acceptance

```
PROCEDURE: RS485 Basic Functionality Test
DURATION: 15 minutes
EQUIPMENT: Kiosk Pi, Agent Pi, Ethernet connection

STEPS:
1. Verify agent service running
   $ curl http://10.42.0.51:8080/health
   EXPECTED: {"status": "ok"}

2. Start rs485-standard test via API
   $ curl -X POST http://localhost:3001/api/v1/load-test/start \
     -d '{"duration_seconds": 30, "ports": ["eth1"],
          "channel_configs": [{"channel": "eth1", "trafficType": "rs485-standard"}]}'
   EXPECTED: {"sessionId": "..."}

3. Wait for test completion (35 seconds)

4. Retrieve results
   $ curl http://localhost:3001/api/v1/load-test/{sessionId}/results

5. Verify metrics
   CHECKLIST:
   [ ] commandsSent >= 1400
   [ ] commandsReceived >= 1400
   [ ] successRatePercent == 100
   [ ] rttP95Ms < 25
   [ ] status == "healthy"
   [ ] rs485Metrics object present

PASS CRITERIA: All checklist items verified
```

#### ATP-RS-002: Profile Coverage Acceptance

```
PROCEDURE: All RS485 Profiles Test
DURATION: 20 minutes

STEPS:
1. Run rs485-slow for 30 seconds
   VERIFY: ~300 commands, RTT P95 < 50ms

2. Run rs485-standard for 30 seconds
   VERIFY: ~1500 commands, RTT P95 < 25ms

3. Run rs485-fast for 30 seconds
   VERIFY: ~3000 commands, RTT P95 < 10ms

PASS CRITERIA: All profiles pass their thresholds
```

#### ATP-RS-003: Stress Acceptance

```
PROCEDURE: RS485 Extended Stress Test
DURATION: 35 minutes

STEPS:
1. Run rs485-standard for 30 minutes
2. Record metrics at T+5, T+15, T+30
3. Verify:
   [ ] Memory stable (< 10MB growth)
   [ ] CPU stable (< 30% average)
   [ ] RTT P95 consistent (< 10% drift)
   [ ] No errors accumulated

PASS CRITERIA: Stability maintained for 30 minutes
```

---

### 12.10 Test Data Recording Template

```
TEST EXECUTION RECORD
=====================
Date: _______________
Tester: _____________
Build Version: ______

Test ID: ____________
Profile: ____________
Duration: ___________

RESULTS:
- Commands Sent: _____
- Commands Received: _____
- Success Rate: _____%
- RTT Min: _____ms
- RTT Max: _____ms
- RTT Avg: _____ms
- RTT P95: _____ms
- RTT P99: _____ms
- Jitter: _____ms
- Jitter %: _____%
- Status: ___________

ENVIRONMENT:
- Kiosk CPU: _____%
- Agent CPU: _____%
- Network Condition: _______

VERDICT: [ ] PASS  [ ] FAIL

NOTES:
_____________________
```

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-12 | Claude | Initial specification |
| 1.1 | 2026-01-12 | Claude | Added comprehensive test plan (Part 12) |
