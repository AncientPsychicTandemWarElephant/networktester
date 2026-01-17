# SOW-010: Test Coordination Protocol

## Overview

**Purpose:** Define the communication protocol between Kiosk (controller) and Agent (test target) for orchestrating network tests.

**Components:**
- Kiosk Pi (10.42.0.50): Test initiator, runs GUI, triggers tests
- Agent Pi (10.42.0.51): Test target, runs iperf3 server, reports results

**Technology:** HTTP REST with JSON payloads, polling for status

## Requirements

### Functional Requirements

1. **Session Management**
   - Create test sessions with unique IDs
   - Track session state (pending, running, completed, failed)
   - Timeout handling for stuck tests
   - Cleanup of abandoned sessions

2. **Test Orchestration**
   - Kiosk initiates test via Agent API
   - Agent prepares iperf3 server
   - Kiosk runs iperf3 client
   - Both sides collect metrics
   - Results merged and returned

3. **Error Handling**
   - Network interruption detection
   - Automatic retry logic
   - Graceful degradation
   - Clear error messages

4. **Multi-Interface Testing**
   - Support testing through different USB-ETH adapters
   - Interface selection in test config
   - Namespace-aware test execution

## Protocol Flow

### 1. Synthetic Load Test Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SYNTHETIC LOAD TEST                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  KIOSK (Controller)                        AGENT (Target)                │
│  ─────────────────                         ─────────────                 │
│                                                                          │
│  1. User configures test                                                 │
│     ├─ Duration: 10s                                                     │
│     ├─ Direction: download                                               │
│     └─ Parallel: 1 stream                                                │
│                                                                          │
│  2. POST /test/start ──────────────────────►  3. Validate request        │
│     {test_type, duration, ...}                   Start iperf3 server     │
│                                                  Return session_id       │
│                                                                          │
│  4. ◄────────────────────────────────────────  {session_id, port}        │
│                                                                          │
│  5. Run iperf3 client                                                    │
│     iperf3 -c 10.42.0.51 -p 5201 -t 10 -J                               │
│     [Test runs for configured duration]                                  │
│                                                                          │
│  6. GET /test/{id}/status ─────────────────►  7. Return progress         │
│     (poll every 1s during test)                  {elapsed, throughput}   │
│                                                                          │
│  8. ◄────────────────────────────────────────  {status: running, ...}    │
│                                                                          │
│  9. Client test completes                                                │
│     Parse iperf3 JSON output                                             │
│                                                                          │
│ 10. POST /test/{id}/stop ──────────────────► 11. Stop iperf3 server      │
│     {client_results}                             Merge results           │
│                                                  Calculate pass/fail     │
│                                                                          │
│ 12. ◄────────────────────────────────────────  {final_results}           │
│                                                                          │
│ 13. Display results to user                                              │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2. Device Detection Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DEVICE DETECTION                                 │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  KIOSK (Controller)                        AGENT (Target)                │
│  ─────────────────                         ─────────────                 │
│                                                                          │
│  1. User clicks "Scan Network"                                           │
│                                                                          │
│  2. POST /devices/scan ────────────────────►  3. Start async scan        │
│     {targets: "known", timeout_ms: 1000}         Ping all devices        │
│                                                  Check device ports      │
│                                                                          │
│  4. ◄────────────────────────────────────────  {scan_id, status: started}│
│                                                                          │
│  5. GET /devices/scan/{id} ────────────────►  6. Return progress         │
│     (poll every 500ms)                           {scanned: 8, total: 15} │
│                                                                          │
│  7. ◄────────────────────────────────────────  {status: running, ...}    │
│                                                                          │
│  8. [Repeat polling until complete]                                      │
│                                                                          │
│  9. ◄────────────────────────────────────────  {status: completed,       │
│                                                  devices: [...],         │
│                                                  unknown: [...]}         │
│                                                                          │
│ 10. Update device grid with results                                      │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

## State Machine

### Test Session States

```
                    ┌─────────────────┐
                    │    PENDING      │
                    │  (session       │
                    │   created)      │
                    └────────┬────────┘
                             │ iperf3 server started
                             ▼
                    ┌─────────────────┐
        ┌──────────►│    WAITING      │
        │           │  (waiting for   │◄───────────────┐
        │           │   client)       │                │
        │           └────────┬────────┘                │
        │                    │ client connects         │
        │                    ▼                         │
        │           ┌─────────────────┐                │
        │           │    RUNNING      │                │
        │           │  (test in       │                │
        │           │   progress)     │                │
        │           └───┬─────────┬───┘                │
        │               │         │                    │
        │     success   │         │  error             │
        │               ▼         ▼                    │
        │    ┌──────────────┐  ┌──────────────┐        │
        │    │  COMPLETED   │  │   FAILED     │        │
        │    │  (results    │  │  (error      │        │
        │    │   available) │  │   details)   │        │
        │    └──────────────┘  └──────────────┘        │
        │                                              │
        │           timeout (no client for 30s)        │
        └──────────────────────────────────────────────┘
                    (auto-retry once)
```

## Message Schemas

### Test Start Request

```json
{
  "test_type": "throughput",
  "duration_seconds": 10,
  "direction": "download",
  "parallel_streams": 1,
  "target_bandwidth": null,
  "interface": "eth0",
  "retry_on_fail": true
}
```

### Test Start Response

```json
{
  "session_id": "test_20240107_103000_abc123",
  "status": "pending",
  "iperf3_port": 5201,
  "agent_ip": "10.42.0.51",
  "timeout_seconds": 120,
  "created_at": "2024-01-07T10:30:00Z"
}
```

### Test Status Response

```json
{
  "session_id": "test_20240107_103000_abc123",
  "status": "running",
  "started_at": "2024-01-07T10:30:01Z",
  "elapsed_seconds": 5.2,
  "total_seconds": 10,
  "current_metrics": {
    "throughput_mbps": 945.2,
    "retransmits": 0,
    "streams_active": 1
  }
}
```

### Test Stop Request (with client results)

```json
{
  "client_results": {
    "throughput_bps": 946000000,
    "retransmits": 0,
    "lost_packets": 0,
    "total_packets": 125000,
    "jitter_ms": 0.08,
    "duration_seconds": 10.05,
    "raw_iperf3_json": "..."
  }
}
```

### Final Results Response

```json
{
  "session_id": "test_20240107_103000_abc123",
  "status": "completed",
  "completed_at": "2024-01-07T10:30:12Z",
  "duration_actual_seconds": 10.05,
  "results": {
    "throughput": {
      "measured_mbps": 946.0,
      "threshold_mbps": 900,
      "pass": true
    },
    "latency": {
      "min_ms": 0.15,
      "avg_ms": 0.25,
      "max_ms": 1.2,
      "pass": true
    },
    "jitter": {
      "measured_ms": 0.08,
      "threshold_ms": 2.0,
      "pass": true
    },
    "packet_loss": {
      "lost_packets": 0,
      "total_packets": 125000,
      "loss_percent": 0.0,
      "threshold_percent": 0.1,
      "pass": true
    },
    "overall_pass": true
  }
}
```

## Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "AGENT_UNREACHABLE",
    "message": "Could not connect to Agent Pi at 10.42.0.51",
    "details": {
      "last_seen": "2024-01-07T10:29:00Z",
      "attempts": 3,
      "timeout_ms": 5000
    },
    "retry_after_seconds": 10
  }
}
```

### Error Codes

| Code | Description | Recovery Action |
|------|-------------|-----------------|
| AGENT_UNREACHABLE | Cannot reach Agent API | Check network, retry |
| IPERF3_NOT_RUNNING | iperf3 server not started | Auto-start server |
| SESSION_NOT_FOUND | Invalid session ID | Create new session |
| SESSION_TIMEOUT | Test timed out | Auto-retry or fail |
| CLIENT_DISCONNECT | Client disconnected mid-test | Auto-retry |
| INVALID_CONFIG | Bad test parameters | Fix and retry |

### Retry Logic

```python
RETRY_CONFIG = {
    "max_retries": 3,
    "retry_delays": [1, 2, 5],  # seconds between retries
    "timeout_multiplier": 1.5,   # increase timeout on retry
    "retriable_errors": [
        "AGENT_UNREACHABLE",
        "CLIENT_DISCONNECT",
        "SESSION_TIMEOUT"
    ]
}
```

## Implementation

### Kiosk Side (Python)

```python
class TestCoordinator:
    """Coordinates tests between Kiosk and Agent."""

    def __init__(self, agent_url: str = "http://10.42.0.51:8080"):
        self.agent_url = agent_url
        self.session = None

    async def run_synthetic_test(self, config: TestConfig) -> TestResult:
        """Run a complete synthetic load test."""

        # 1. Start session on agent
        session = await self._start_session(config)
        self.session = session

        try:
            # 2. Run iperf3 client
            client_result = await self._run_iperf3_client(
                host=session.agent_ip,
                port=session.iperf3_port,
                duration=config.duration_seconds,
                direction=config.direction
            )

            # 3. Stop session and get merged results
            result = await self._stop_session(session.session_id, client_result)

            return result

        except Exception as e:
            await self._abort_session(session.session_id, str(e))
            raise

    async def _start_session(self, config: TestConfig) -> SessionInfo:
        """Start test session on Agent."""
        async with aiohttp.ClientSession() as http:
            resp = await http.post(
                f"{self.agent_url}/api/test/start",
                json=config.dict(),
                timeout=aiohttp.ClientTimeout(total=10)
            )
            resp.raise_for_status()
            return SessionInfo(**await resp.json())

    async def _run_iperf3_client(self, host, port, duration, direction) -> dict:
        """Run iperf3 client and parse results."""
        args = ["iperf3", "-c", host, "-p", str(port), "-t", str(duration), "-J"]
        if direction == "upload":
            args.append("-R")  # Reverse mode

        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise IperfError(f"iperf3 failed: {stderr.decode()}")

        return json.loads(stdout.decode())
```

### Agent Side (FastAPI)

```python
class SessionManager:
    """Manages test sessions on Agent."""

    def __init__(self):
        self.sessions: dict[str, TestSession] = {}
        self.iperf3_process: Optional[asyncio.subprocess.Process] = None

    async def create_session(self, config: TestConfig) -> TestSession:
        """Create new test session."""
        session_id = self._generate_session_id()

        # Ensure iperf3 server is running
        await self._ensure_iperf3_running()

        session = TestSession(
            session_id=session_id,
            config=config,
            status="pending",
            created_at=datetime.utcnow(),
            iperf3_port=5201
        )

        self.sessions[session_id] = session

        # Start timeout watchdog
        asyncio.create_task(self._session_watchdog(session_id))

        return session

    async def _session_watchdog(self, session_id: str):
        """Auto-timeout sessions that don't start."""
        await asyncio.sleep(30)  # Wait 30s for client

        session = self.sessions.get(session_id)
        if session and session.status == "pending":
            session.status = "timeout"
            session.error = "Client never connected"
```

## File Structure

```
packages/shared/
└── src/
    └── coordination/
        ├── __init__.py
        ├── protocol.py          # Message schemas
        ├── errors.py            # Error definitions
        └── constants.py         # Timeouts, retries

packages/kiosk/
└── src/
    └── services/
        └── coordinator.py       # TestCoordinator class

packages/agent/
└── src/
    └── services/
        └── session_service.py   # SessionManager class
```

## Timeouts

| Operation | Default | Max | Notes |
|-----------|---------|-----|-------|
| Agent health check | 5s | 10s | Before starting test |
| Session creation | 10s | 30s | Including iperf3 start |
| Client connection wait | 30s | 60s | After session created |
| Test duration | 10s | 300s | User configurable |
| Results fetch | 10s | 30s | After test completes |
| Status polling interval | 1s | - | During test |

## Connection Loss Recovery

### Overview

Agent connection can be lost during tests due to:
- Network cable disconnection
- Agent Pi crash/reboot
- Power interruption
- Switch port failure

The system must handle these gracefully, save partial results, and provide clear user feedback.

### Connection States

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                        AGENT CONNECTION STATE MACHINE                                │
├─────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│    ┌──────────────────┐                                                             │
│    │    CONNECTED     │◄──────────────────────────────────────────────┐             │
│    │  (normal ops)    │                                               │             │
│    └────────┬─────────┘                                               │             │
│             │ health check fails (3x)                                 │             │
│             ▼                                                         │             │
│    ┌──────────────────┐        reconnect successful                   │             │
│    │  DISCONNECTED    │───────────────────────────────────────────────┘             │
│    │ (connection lost)│                                                             │
│    └────────┬─────────┘                                                             │
│             │ start reconnect loop                                                   │
│             ▼                                                                        │
│    ┌──────────────────┐                                                             │
│    │   RECONNECTING   │◄─────────────────────┐                                      │
│    │ (backoff retry)  │                      │                                      │
│    └────────┬─────────┘                      │                                      │
│             │                                │                                      │
│     ┌───────┴───────┐                        │                                      │
│     ▼               ▼                        │                                      │
│  success         failure                     │                                      │
│     │               │                        │                                      │
│     │               └────────────────────────┘                                      │
│     │               (retry with backoff up to max attempts)                         │
│     │                                                                               │
│     │ max attempts exceeded                                                         │
│     │               ▼                                                               │
│     │    ┌──────────────────┐                                                       │
│     │    │    OFFLINE       │                                                       │
│     │    │ (agent presumed  │                                                       │
│     │    │  unavailable)    │                                                       │
│     │    └──────────────────┘                                                       │
│     │                                                                               │
│     └───────► CONNECTED (if reconnect succeeds)                                     │
│                                                                                      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Reconnection Configuration

```python
RECONNECTION_CONFIG = {
    "health_check_interval_ms": 5000,    # Check every 5 seconds
    "health_check_timeout_ms": 3000,     # 3 second timeout per check
    "disconnect_threshold": 3,            # 3 consecutive failures = disconnected
    "reconnect_attempts": 10,             # Max reconnection attempts
    "reconnect_backoff_base_ms": 1000,   # Start at 1 second
    "reconnect_backoff_max_ms": 30000,   # Max 30 seconds between attempts
    "reconnect_backoff_multiplier": 2.0, # Double each time
}
```

### Reconnection Implementation

```python
# services/agent_connection.py

class AgentConnectionManager:
    """Manages connection to Agent with automatic reconnection."""

    def __init__(self, agent_url: str):
        self.agent_url = agent_url
        self.state: ConnectionState = ConnectionState.CONNECTING
        self.consecutive_failures = 0
        self.reconnect_attempts = 0
        self.last_seen: Optional[datetime] = None
        self.on_disconnect: Optional[Callable] = None
        self.on_reconnect: Optional[Callable] = None

    async def start_monitoring(self):
        """Start background connection monitoring."""
        while True:
            try:
                healthy = await self._health_check()
                if healthy:
                    await self._handle_healthy()
                else:
                    await self._handle_unhealthy("Health check returned non-200")
            except Exception as e:
                await self._handle_unhealthy(str(e))

            await asyncio.sleep(
                RECONNECTION_CONFIG["health_check_interval_ms"] / 1000
            )

    async def _health_check(self) -> bool:
        """Perform health check against Agent."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.agent_url}/api/v1/health",
                    timeout=aiohttp.ClientTimeout(
                        total=RECONNECTION_CONFIG["health_check_timeout_ms"] / 1000
                    )
                ) as resp:
                    return resp.status == 200
        except:
            return False

    async def _handle_healthy(self):
        """Handle successful health check."""
        was_disconnected = self.state in (
            ConnectionState.DISCONNECTED,
            ConnectionState.RECONNECTING,
            ConnectionState.OFFLINE
        )

        self.state = ConnectionState.CONNECTED
        self.consecutive_failures = 0
        self.reconnect_attempts = 0
        self.last_seen = datetime.utcnow()

        if was_disconnected and self.on_reconnect:
            await self.on_reconnect()

    async def _handle_unhealthy(self, reason: str):
        """Handle failed health check."""
        self.consecutive_failures += 1

        if self.consecutive_failures >= RECONNECTION_CONFIG["disconnect_threshold"]:
            if self.state == ConnectionState.CONNECTED:
                # First time going offline
                self.state = ConnectionState.DISCONNECTED
                logger.warning(f"Agent connection lost: {reason}")
                if self.on_disconnect:
                    await self.on_disconnect()

            # Start/continue reconnection
            await self._attempt_reconnect()

    async def _attempt_reconnect(self):
        """Attempt to reconnect with exponential backoff."""
        if self.reconnect_attempts >= RECONNECTION_CONFIG["reconnect_attempts"]:
            self.state = ConnectionState.OFFLINE
            logger.error("Max reconnection attempts reached, Agent presumed offline")
            return

        self.state = ConnectionState.RECONNECTING
        self.reconnect_attempts += 1

        # Calculate backoff delay
        delay_ms = min(
            RECONNECTION_CONFIG["reconnect_backoff_base_ms"] *
            (RECONNECTION_CONFIG["reconnect_backoff_multiplier"] ** (self.reconnect_attempts - 1)),
            RECONNECTION_CONFIG["reconnect_backoff_max_ms"]
        )

        logger.info(
            f"Reconnection attempt {self.reconnect_attempts}/"
            f"{RECONNECTION_CONFIG['reconnect_attempts']} in {delay_ms}ms"
        )

        await asyncio.sleep(delay_ms / 1000)
```

### Test Recovery During Disconnection

```python
# services/test_recovery.py

class TestRecoveryManager:
    """Handles test state when Agent connection is lost."""

    def __init__(self, db_path: str, connection_manager: AgentConnectionManager):
        self.db_path = db_path
        self.connection_manager = connection_manager
        self.active_test: Optional[TestSession] = None

    async def on_disconnect(self):
        """Called when Agent connection is lost."""
        if not self.active_test:
            return

        logger.warning(f"Connection lost during test {self.active_test.session_id}")

        # 1. Kill local iperf3 client (if running)
        await self._kill_local_iperf3()

        # 2. Save partial results to database
        await self._save_partial_results()

        # 3. Update UI with disconnection state
        self.active_test.status = "interrupted"
        self.active_test.error = "Agent connection lost during test"

    async def on_reconnect(self):
        """Called when Agent connection is restored."""
        # Check if there was an interrupted test
        if self.active_test and self.active_test.status == "interrupted":
            # Check Agent's state for this session
            try:
                session_state = await self._get_agent_session_state(
                    self.active_test.session_id
                )

                if session_state.get("status") == "completed":
                    # Agent has results we missed - fetch them
                    results = await self._fetch_agent_results(
                        self.active_test.session_id
                    )
                    await self._merge_and_save_results(results)
                else:
                    # Session was lost on Agent too - mark as failed
                    await self._finalize_as_failed(
                        "Connection lost, session not recoverable"
                    )
            except Exception as e:
                await self._finalize_as_failed(str(e))

    async def _save_partial_results(self):
        """Save whatever results we have to database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE test_runs
                SET status = 'interrupted',
                    completed_at = datetime('now')
                WHERE id = ?
            """, (self.active_test.db_id,))

            # Save any metrics we collected before disconnection
            for metric in self.active_test.collected_metrics:
                conn.execute("""
                    INSERT INTO metrics_stream
                    (test_run_id, port_name, timestamp, throughput_bps)
                    VALUES (?, ?, ?, ?)
                """, (
                    self.active_test.db_id,
                    metric.port_name,
                    metric.timestamp.isoformat(),
                    metric.throughput_bps
                ))

    async def _kill_local_iperf3(self):
        """Kill any running iperf3 client processes."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "pkill", "-9", "iperf3",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await asyncio.wait_for(proc.wait(), timeout=2.0)
        except:
            pass  # Best effort
```

### UI Connection Status Display

```typescript
// components/AgentStatus.tsx

interface AgentStatusProps {
  state: ConnectionState;
  lastSeen: Date | null;
  reconnectAttempts: number;
  maxAttempts: number;
}

function AgentStatus({ state, lastSeen, reconnectAttempts, maxAttempts }: AgentStatusProps) {
  const statusConfig = {
    connected: { icon: '●', color: 'text-green-500', label: 'CONNECTED' },
    disconnected: { icon: '○', color: 'text-red-500', label: 'DISCONNECTED' },
    reconnecting: { icon: '◐', color: 'text-yellow-500', label: 'RECONNECTING' },
    offline: { icon: '✗', color: 'text-red-700', label: 'OFFLINE' },
  };

  const config = statusConfig[state];

  return (
    <div className="flex items-center gap-2" aria-live="polite">
      <span className={config.color}>{config.icon}</span>
      <span>Agent: {config.label}</span>

      {state === 'reconnecting' && (
        <span className="text-sm text-gray-400">
          ({reconnectAttempts}/{maxAttempts})
        </span>
      )}

      {state === 'disconnected' && lastSeen && (
        <span className="text-sm text-gray-400">
          Last seen: {formatRelativeTime(lastSeen)}
        </span>
      )}
    </div>
  );
}
```

### Connection Loss User Notifications

| Event | Notification | Action |
|-------|--------------|--------|
| Connection lost (no test running) | "Agent connection lost. Reconnecting..." | Show reconnection status |
| Connection lost (test running) | "Test interrupted: Agent connection lost" | Show partial results, offer retry |
| Reconnection successful | "Agent connection restored" | Resume normal operation |
| Max reconnection attempts | "Unable to reach Agent. Check network." | Show troubleshooting guidance |
| Test recovery successful | "Recovered test results from Agent" | Show full results |

## Acceptance Criteria

### Must Have
- [ ] Session lifecycle management (create, run, complete, fail)
- [ ] iperf3 client/server coordination
- [ ] Status polling during tests
- [ ] Results collection from both ends
- [ ] Basic error handling with clear messages

### Should Have
- [ ] Automatic retry on transient failures
- [ ] Session timeout and cleanup
- [ ] Multiple interface support

### Could Have
- [ ] WebSocket for real-time updates
- [ ] Session history
- [ ] Concurrent sessions

## Test Plan

1. **Unit Tests**
   - Test message serialization/deserialization
   - Test state transitions
   - Test timeout logic
   - Test error handling

2. **Integration Tests**
   - Full test cycle with mock Agent
   - Retry behavior on simulated failures
   - Timeout handling

3. **Manual Tests**
   - Run test between actual Pis
   - Verify metrics accuracy
   - Test network interruption recovery

## Estimated Effort

- Protocol design: 1 hour (done in this SoW)
- Kiosk coordinator: 2 hours
- Agent session manager: 2 hours
- Error handling: 1 hour
- Testing: 2 hours

**Total: ~7-8 hours**
