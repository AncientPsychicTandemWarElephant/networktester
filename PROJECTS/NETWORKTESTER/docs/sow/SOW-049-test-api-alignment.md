# SOW-049: Test API Alignment and Validation Fixes

## 1. Overview

### 1.1 Purpose
Fix critical API contract mismatches, validation gaps, and naming inconsistencies between the kiosk-ui frontend and kiosk-backend that prevent test functionality from working correctly.

### 1.2 Scope

**Phase 1 (Complete):**
- Production Test API contract alignment
- Traffic type validation updates
- Feedback type synchronization
- Port/channel naming standardization
- Dead code removal and cleanup

**Phase 2 (Additional Gaps):**
- Hardcoded interface mapping configurability
- WebSocket error recovery and reconnection
- Session race condition handling
- Preflight check timeout configuration
- Agent health monitoring during tests
- Emergency stop API centralization
- Missing TypeScript response types
- Event validation in frontend

### 1.3 Priority
**CRITICAL** - Multiple test features are non-functional due to these issues.

---

## 2. Current State Analysis

### 2.1 Production Test API Mismatch
**Location:** `useTestEngine.ts:557-561` vs `production_test.py:167-227`

Frontend sends:
```typescript
{
  port: toApiChannelName(channel),  // "ch1" format
  duration: PRODUCTION_TEST_DURATION,
  trafficType: 'bulk-tcp',
}
```

Backend expects (`ProductionTestStartRequest`):
```python
{
  ports: list[str],                    # Array of ports
  test_duration_seconds: int,
  throughput_threshold_mbps: int,
}
```

**Impact:** Production test cannot start - 100% broken.

### 2.2 Traffic Type Validation Mismatch
**Location:** `load_test.py:52-58`

| Frontend Defines | Backend Validates | Status |
|------------------|-------------------|--------|
| `video-4k30` | - | REJECTED |
| `video-4k60` | `video-4k60` | OK |
| `video-1080p30` | - | REJECTED |
| `video-1080p60` | - | REJECTED |
| `video-720p30` | - | REJECTED |
| - | `video-hd` | UNUSED |
| - | `video-4k` | UNUSED |
| `bulk-tcp-bidir` | - | REJECTED |
| `bulk-udp-bidir` | - | REJECTED |
| `lidar-os1-64` | `lidar-os1-64` | OK |
| - | `lidar-os1` | UNUSED |

**Impact:** Video profiles (except 4k60) and bidirectional tests fail validation.

### 2.3 Interference Feedback Type Mismatch
**Location:** `interference.py:128-134` vs `shared.ts:100-108`

| Frontend Types | Backend Types | Match |
|----------------|---------------|-------|
| `all_good` | - | NO |
| `video_choppy` | `video_choppy` | YES |
| `video_frozen` | - | NO |
| `ctrl_lag` | - | NO |
| `ctrl_lost` | - | NO |
| `lost_conn` | - | NO |
| `audio_issues` | - | NO |
| `custom` | `custom` | YES |
| - | `audio_dropout` | NO |
| - | `complete_loss` | NO |
| - | `latency_spike` | NO |

**Impact:** Backend rejects most feedback submissions.

### 2.4 Port/Channel Naming Inconsistency
Multiple naming conventions used across codebase:
- `CH 1`, `CH 2` (frontend display)
- `ch1`, `ch2` (API channel format)
- `port1`, `port2` (backend port format)
- `eth1`, `eth2` (interface names)

Conversion functions exist but are inconsistently applied:
- `toApiChannelName()` - frontend
- `toBackendPort()` - frontend
- `port_to_channel()` - backend
- `channel_to_port()` - backend

---

## 3. Requirements

### 3.1 Production Test API Fix (P0)

#### 3.1.1 Frontend Request Alignment
Update `useTestEngine.ts` production test to send correct request format:
```typescript
{
  ports: [toBackendPort(channel)],      // ["port1"] format
  test_duration_seconds: PRODUCTION_TEST_DURATION,
  throughput_threshold_mbps: threshold,
}
```

#### 3.1.2 Frontend Response Handling
Update status polling to handle backend response format:
```typescript
// Backend returns:
{
  session_id: string,
  status: string,
  current_port: string,
  current_metrics: { throughput_mbps: number, ... },
  overall_pass: boolean,
}
```

#### 3.1.3 Endpoint Path Alignment
Frontend calls: `/production-test/status/${testId}`
Backend provides: `/production-test/${session_id}/status`

Fix frontend to use correct path format.

### 3.2 Traffic Type Validation Update (P0)

#### 3.2.1 Update VALID_TRAFFIC_TYPES
In `load_test.py`, update to match frontend:
```python
VALID_TRAFFIC_TYPES = [
    # Bulk traffic
    "bulk-tcp", "bulk-udp",
    "bulk-tcp-bidir", "bulk-udp-bidir",
    # Video profiles (matching frontend)
    "video-4k60", "video-4k30",
    "video-1080p60", "video-1080p30",
    "video-720p30",
    # RS485 profiles
    "rs485-slow", "rs485-standard", "rs485-fast",
    # Lidar profiles
    "lidar-vlp16", "lidar-vlp32", "lidar-os1-64", "lidar-mid360",
    # Control
    "off"
]
```

#### 3.2.2 Update VIDEO_PROFILES Set
```python
VIDEO_PROFILES = {
    "video-4k60", "video-4k30",
    "video-1080p60", "video-1080p30",
    "video-720p30"
}
```

#### 3.2.3 Update TRAFFIC_PROFILES Dictionary
Add missing profiles to `traffic_profiles.py` (values aligned with frontend profiles.ts):
```python
# Video profiles - actual streaming bitrates
"video-4k30": {"protocol": "udp", "bandwidth": "25M", "streams": 1},
"video-4k60": {"protocol": "udp", "bandwidth": "40M", "streams": 1},
"video-1080p60": {"protocol": "udp", "bandwidth": "15M", "streams": 1},
"video-1080p30": {"protocol": "udp", "bandwidth": "8M", "streams": 1},
"video-720p30": {"protocol": "udp", "bandwidth": "4M", "streams": 1},
# Bidirectional profiles
"bulk-tcp-bidir": {"protocol": "tcp", "streams": 4, "bidirectional": True},
"bulk-udp-bidir": {"protocol": "udp", "bandwidth": "1G", "bidirectional": True},
```

#### 3.2.4 Align Lidar/RS485 Profiles (Frontend → Backend)
Update frontend `profiles.ts` to match backend `traffic_profiles.py` values:

**Lidar profiles** (based on actual sensor data rates):
| Profile | Frontend Value | Backend Value |
|---------|----------------|---------------|
| lidar-vlp16 | 7 Mbps | 7M (6.4 actual + overhead) |
| lidar-vlp32 | 14 Mbps | 14M (12.8 actual + overhead) |
| lidar-os1-64 | 40 Mbps | 40M (38 actual + overhead) |
| lidar-mid360 | 25 Mbps | 25M |

**RS485 profiles** (based on actual baud rates):
| Profile | Frontend Label | Backend Baud |
|---------|----------------|--------------|
| rs485-slow | 9600 baud | 9600 (10K) |
| rs485-standard | 115200 baud | 115200 (115K) |
| rs485-fast | 921600 baud | 921600 (921K) |

### 3.3 Feedback Type Synchronization (P1)

#### 3.3.1 Standardize Feedback Types
Align on a single set of feedback types across frontend and backend:

```python
# Backend interference.py - update VALID_FEEDBACK_TYPES
VALID_FEEDBACK_TYPES = [
    "all_good",       # No issues observed
    "video_choppy",   # Video stuttering/artifacts
    "video_frozen",   # Video completely frozen
    "ctrl_lag",       # Control input delayed
    "ctrl_lost",      # Control input not responding
    "lost_conn",      # Complete connection loss
    "audio_issues",   # Audio dropout/distortion
    "custom",         # User-defined feedback
]
```

#### 3.3.2 Update Feedback Processing Logic
In `interference.py`, update the feedback handling:
```python
# Warning-level feedback (degraded but usable)
WARNING_FEEDBACK = {"video_choppy", "ctrl_lag", "audio_issues"}

# Critical-level feedback (unusable)
CRITICAL_FEEDBACK = {"video_frozen", "ctrl_lost", "lost_conn"}

# Positive feedback
POSITIVE_FEEDBACK = {"all_good"}
```

### 3.4 Port/Channel Naming Standardization (P1)

#### 3.4.1 Define Canonical Formats
Establish clear naming conventions:
- **Display format:** `CH 1`, `CH 2`, `CH 3`, `CH 4` (user-facing)
- **API format:** `ch1`, `ch2`, `ch3`, `ch4` (API requests/responses)
- **Backend format:** `port1`, `port2`, `port3`, `port4` (internal backend)
- **Interface format:** `eth1`, `eth2`, `eth3`, `eth4` (system level)

#### 3.4.2 Conversion Function Consolidation
Create single source of truth for conversions in backend:
```python
# In a new file: services/channel_mapping.py
def display_to_api(display: str) -> str:
    """Convert 'CH 1' to 'ch1'"""
    return display.lower().replace(" ", "")

def api_to_port(api: str) -> str:
    """Convert 'ch1' to 'port1'"""
    return f"port{api[2:]}"

def port_to_api(port: str) -> str:
    """Convert 'port1' to 'ch1'"""
    return f"ch{port[4:]}"

def port_to_display(port: str) -> str:
    """Convert 'port1' to 'CH 1'"""
    return f"CH {port[4:]}"
```

#### 3.4.3 Update All Conversion Usages
- Remove duplicate conversion functions
- Use centralized functions throughout codebase

### 3.5 Response Field Standardization (P2)

#### 3.5.1 Standardize on camelCase for API Responses
All API responses should use camelCase for JSON fields:
```python
{
    "sessionId": "...",
    "throughputMbps": 940.5,
    "elapsedSeconds": 10,
    "currentSegment": {...}
}
```

#### 3.5.2 Create Pydantic Response Models
Define proper response models in `schemas.py`:
```python
class PortMetricsResponse(BaseModel):
    port: str
    trafficType: str
    throughputMbps: float
    status: Literal["healthy", "degraded", "failed"]
    jitterMs: Optional[float] = None
    lossPercent: Optional[float] = None

class SegmentResponse(BaseModel):
    index: int
    eventName: str
    startTime: int
    endTime: int
    state: Literal["pending", "testing", "populated", "failed", "skipped"]
    channels: List[PortMetricsResponse]
    skippedChannels: Optional[List[dict]] = None
    aggregate: dict
```

### 3.6 Dead Code Cleanup (P2)

#### 3.6.1 Remove Unused Traffic Types
Remove from `VALID_TRAFFIC_TYPES`:
- `video-hd` (use `video-1080p30` instead)
- `video-4k` (use `video-4k30` instead)
- `lidar-os1` (duplicate of `lidar-os1-64`)

#### 3.6.2 Deprecate Continuous Test Method
Mark `run_load_test()` function as deprecated, or remove if unused:
```python
async def run_load_test(session_id: str) -> None:
    """DEPRECATED: Use run_event_chunked_test() instead.

    This function is maintained for backwards compatibility only.
    """
    warnings.warn("run_load_test is deprecated", DeprecationWarning)
    # ... existing code
```

---

## 4. Implementation Plan

### Phase 1: Critical Fixes (Day 1)
1. Fix Production Test API contract
2. Update VALID_TRAFFIC_TYPES
3. Add missing TRAFFIC_PROFILES entries

### Phase 2: Feedback Alignment (Day 1)
4. Synchronize feedback types
5. Update feedback processing logic

### Phase 3: Standardization (Day 2)
6. Create channel_mapping.py
7. Update all conversion usages
8. Standardize response field names

### Phase 4: Cleanup (Day 2)
9. Remove dead code
10. Add response models
11. Update tests

### Phase 5: Configuration & Resilience (Day 3)
12. Add dynamic interface mapping endpoint
13. Implement WebSocket reconnection logic
14. Add session state locking for concurrent requests
15. Make preflight timeouts configurable

### Phase 6: Robustness & Type Safety (Day 4)
16. Add agent health monitoring during tests
17. Centralize emergency stop in API client
18. Add TypeScript response type definitions
19. Add frontend validation for duplicate event times
20. Implement session cleanup background task

---

## 5. Phase 2 Requirements (Additional Gaps)

### 5.1 Hardcoded Interface Mapping (P1)
**Location:** `interface_manager.py:19-24`

Current hardcoded mapping:
```python
PORT_INTERFACE_MAP = {
    "port1": {"interface": "eth3", "namespace": None, "ip": "10.42.0.50"},
    "port2": {"interface": "eth1", "namespace": None, "ip": "10.42.0.52"},
    ...
}
```

**Problem:** When USB adapters are reconnected, interface enumeration may change but mapping is hardcoded.

**Solution:** Add `/api/v1/config/interfaces` endpoint:
```python
@router.put("/config/interfaces")
async def update_interface_mapping(body: InterfaceMappingRequest):
    """Update port-to-interface mapping at runtime."""
    ...

@router.get("/config/interfaces")
async def get_interface_mapping():
    """Get current port-to-interface mapping."""
    ...
```

Also load initial mapping from config file `/etc/networktester/interfaces.json`.

### 5.2 WebSocket Error Recovery (P1)
**Location:** `useMetricsStream.ts:43-80`

**Problem:** WebSocket connection has no automatic reconnection logic:
- Network drops cause permanent disconnection
- No exponential backoff for failed connections
- No state synchronization after reconnection

**Solution:**
```typescript
// Add reconnection logic to useMetricsStream
const MAX_RETRIES = 5;
const INITIAL_RETRY_DELAY = 1000;

const connectWithRetry = useCallback((retryCount = 0) => {
  const ws = new WebSocket(url);

  ws.onerror = () => {
    if (retryCount < MAX_RETRIES) {
      const delay = INITIAL_RETRY_DELAY * Math.pow(2, retryCount);
      setTimeout(() => connectWithRetry(retryCount + 1), delay);
    } else {
      setError('WebSocket connection failed after max retries');
    }
  };

  ws.onclose = (event) => {
    if (!event.wasClean && retryCount < MAX_RETRIES) {
      connectWithRetry(retryCount + 1);
    }
  };
}, [url]);
```

### 5.3 Session Race Condition (P2)
**Location:** `session_manager.py:156-161`

**Problem:** Multiple concurrent `/stop` requests can race - session state update is not atomic.

**Solution:** Add session locking:
```python
import asyncio
from contextlib import asynccontextmanager

class SessionManager:
    def __init__(self):
        self._locks: Dict[str, asyncio.Lock] = {}

    @asynccontextmanager
    async def session_lock(self, session_id: str):
        if session_id not in self._locks:
            self._locks[session_id] = asyncio.Lock()
        async with self._locks[session_id]:
            yield

    async def stop_session(self, session_id: str) -> bool:
        async with self.session_lock(session_id):
            session = self.get_session(session_id)
            if not session or session.status in ['completed', 'stopped', 'failed']:
                return False  # Already stopped
            session.status = 'stopped'
            return True
```

### 5.4 Preflight Check Timeout Configuration (P2)
**Location:** `health.py:215-430`, `useTestEngine.ts:204-298`

**Problem:** Hardcoded timeouts (2s test duration, 10s overall) may cause false failures on slow networks.

**Solution:** Add configurable timeouts:
```python
class PreflightConfig(BaseModel):
    connectivity_timeout_seconds: int = Field(2, ge=1, le=30)
    overall_timeout_seconds: int = Field(10, ge=5, le=60)

@router.post("/preflight")
async def run_preflight(config: Optional[PreflightConfig] = None):
    timeout = config.overall_timeout_seconds if config else 10
    ...
```

### 5.5 Agent Health Monitoring During Tests (P1)
**Location:** Backend only monitors frontend → backend health, not backend → agent health during tests.

**Problem:** If agent dies mid-test, backend doesn't detect it until next API call.

**Solution:** Add periodic agent health check during test execution:
```python
async def run_event_chunked_test(session_id: str) -> None:
    # Start background health monitor
    health_task = asyncio.create_task(
        monitor_agent_health(session_id)
    )
    try:
        # Run test...
        pass
    finally:
        health_task.cancel()

async def monitor_agent_health(session_id: str, interval: float = 5.0):
    agent_client = get_agent_client()
    session_manager = get_session_manager()

    while True:
        await asyncio.sleep(interval)
        try:
            await agent_client.health_check()
        except AgentClientError:
            session_manager.fail_session("Agent became unreachable")
            break
```

### 5.6 Emergency Stop API Centralization (P2)
**Location:** `kiosk-backend.ts` (missing), `useTestEngine.ts:839`

**Problem:** Emergency stop endpoint not in centralized API client - called directly via `api.post()`.

**Solution:** Add to `kiosk-backend.ts`:
```typescript
export async function emergencyStop(): Promise<void> {
  await api.post('/emergency-stop');
}

export async function getEmergencyStopStatus(): Promise<{
  active: boolean;
  triggered_at?: string;
  reason?: string;
}> {
  const response = await api.get('/emergency-stop/status');
  return response.data;
}

export async function clearEmergencyStop(): Promise<void> {
  await api.post('/emergency-stop/clear');
}
```

### 5.7 Missing TypeScript Response Types (P2)
**Location:** Multiple frontend files

**Problem:** Several API responses lack TypeScript type definitions, causing potential runtime errors.

**Solution:** Add types to `types/api.ts`:
```typescript
export interface PreflightResponse {
  status: 'ok' | 'warn' | 'error';
  checks: {
    agent_reachable: boolean;
    interfaces_up: string[];
    interfaces_down: string[];
    iperf3_available: boolean;
  };
  warnings?: string[];
  errors?: string[];
}

export interface EventChunkedMetrics {
  sessionId: string;
  status: 'running' | 'completed' | 'failed';
  currentSegment: {
    index: number;
    eventName: string;
    state: 'pending' | 'testing' | 'populated' | 'failed' | 'skipped';
    channels: ChannelMetrics[];
  };
  segments: SegmentResult[];
  aggregate: AggregateMetrics;
}

export interface SystemResetResponse {
  success: boolean;
  message: string;
  actions_taken: string[];
}
```

### 5.8 Frontend Event Validation (P3)
**Location:** Frontend timeline editor

**Problem:** Frontend allows creating events with duplicate times, which backend rejects. User sees error late in flow.

**Solution:** Add validation in timeline editor:
```typescript
const validateEventTimes = (events: TimelineEvent[]): string[] => {
  const errors: string[] = [];
  const seenTimes = new Set<number>();

  for (const event of events) {
    if (seenTimes.has(event.time)) {
      errors.push(`Duplicate event time: ${event.time}s`);
    }
    seenTimes.add(event.time);
  }

  return errors;
};

// In timeline editor submit handler:
const errors = validateEventTimes(events);
if (errors.length > 0) {
  setValidationErrors(errors);
  return; // Don't submit
}
```

### 5.9 Agent Port Hardcoding (P3)
**Location:** `emergency_stop.py:61`

**Problem:** Emergency stop hardcodes port 8080 instead of using config service.

```python
# Current (wrong):
agent_url = f"http://{config.get_agent_ip()}:8080"

# Should be:
agent_url = config.get_agent_url()  # Uses configured port
```

### 5.10 Session Cleanup Task (P3)
**Location:** `session_manager.py:143-146`

**Problem:** Session cleanup is defined but never executed:
```python
MAX_STORED_SESSIONS = 100
SESSION_MAX_AGE_HOURS = 24
```

**Solution:** Add background cleanup task:
```python
async def cleanup_old_sessions():
    """Background task to clean up old sessions."""
    while True:
        await asyncio.sleep(3600)  # Run hourly
        cutoff = datetime.utcnow() - timedelta(hours=SESSION_MAX_AGE_HOURS)

        with session_lock:
            # Remove old sessions from history
            _session_history[:] = [
                s for s in _session_history
                if s.created_at > cutoff
            ]
            # Enforce max count
            if len(_session_history) > MAX_STORED_SESSIONS:
                _session_history[:] = _session_history[-MAX_STORED_SESSIONS:]

# Start in main.py on_startup
@app.on_event("startup")
async def startup():
    asyncio.create_task(cleanup_old_sessions())
```

---

## 6. Files to Modify

### Frontend (kiosk-ui)

#### Phase 1 (Complete)
| File | Changes | Status |
|------|---------|--------|
| `src/components/TestPage/hooks/useTestEngine.ts` | Fix production test API calls | ✅ Done |
| `src/types/shared.ts` | Verify feedback types match | ✅ Done |
| `src/api/kiosk-backend.ts` | Verify API paths | ✅ Done |

#### Phase 2 (Pending)
| File | Changes | Status |
|------|---------|--------|
| `src/hooks/useMetricsStream.ts` | Add WebSocket reconnection logic | Pending |
| `src/api/kiosk-backend.ts` | Add emergency stop functions | Pending |
| `src/types/api.ts` | NEW: Add response type definitions | Pending |
| `src/components/ProfileEditor/TimelineTab.tsx` | Add duplicate event time validation | Pending |

### Backend (kiosk-backend)

#### Phase 1 (Complete)
| File | Changes | Status |
|------|---------|--------|
| `src/api/load_test.py` | Update VALID_TRAFFIC_TYPES, VIDEO_PROFILES | ✅ Done |
| `src/api/interference.py` | Update feedback types and processing | ✅ Done |
| `src/api/production_test.py` | Verify endpoint paths | ✅ Done |
| `src/services/traffic_profiles.py` | Add missing profiles | ✅ Done |
| `src/models/schemas.py` | Update InterferenceFeedbackRequest | ✅ Done |

#### Phase 2 (Pending)
| File | Changes | Status |
|------|---------|--------|
| `src/services/interface_manager.py` | Make mapping configurable | Pending |
| `src/api/config.py` | Add interface mapping endpoint | Pending |
| `src/services/session_manager.py` | Add session locking, cleanup task | Pending |
| `src/api/health.py` | Add configurable preflight timeouts | Pending |
| `src/api/load_test.py` | Add agent health monitoring during tests | Pending |
| `src/api/emergency_stop.py` | Fix hardcoded agent port | Pending |
| `src/main.py` | Add startup task for session cleanup | Pending |
| `src/services/channel_mapping.py` | NEW: Centralized conversion functions | Pending |

---

## 7. Acceptance Criteria

### Phase 1 (Complete)

#### 7.1 Production Test ✅
- [x] Frontend sends correct request format to `/production-test/start`
- [x] Frontend polls correct status endpoint
- [x] Frontend correctly parses response fields
- [x] Production test completes successfully for single channel

#### 7.2 Traffic Types ✅
- [x] All frontend video profiles pass backend validation
- [x] Bidirectional traffic types pass validation
- [x] Each traffic type has corresponding TRAFFIC_PROFILES entry
- [x] Load test with video-1080p30 profile completes successfully

#### 7.3 Feedback Types ✅
- [x] All frontend feedback types accepted by backend
- [x] Feedback correctly categorized (warning/critical/positive)
- [x] Interference test feedback submission works

### Phase 2 (Pending)

#### 7.4 Interface Configuration
- [ ] Interface mapping can be viewed via `/config/interfaces`
- [ ] Interface mapping can be updated via PUT `/config/interfaces`
- [ ] Updated mapping persists to config file
- [ ] Backend uses updated mapping for subsequent tests

#### 7.5 WebSocket Resilience
- [ ] WebSocket reconnects automatically after network drop
- [ ] Exponential backoff prevents reconnection flood
- [ ] User sees error after max retries exceeded
- [ ] Metrics continue flowing after successful reconnection

#### 7.6 Session Handling
- [ ] Concurrent stop requests don't cause race conditions
- [ ] Session state transitions are atomic
- [ ] Old sessions are cleaned up automatically (>24h or >100 sessions)
- [ ] Cleanup runs hourly without blocking

#### 7.7 Preflight Robustness
- [ ] Preflight accepts optional timeout configuration
- [ ] Default timeouts work for standard networks
- [ ] Increased timeouts allow slow network tolerance
- [ ] Agent health monitored during long tests

#### 7.8 Type Safety
- [ ] All API responses have TypeScript type definitions
- [ ] Emergency stop has typed API functions
- [ ] Frontend validates duplicate event times before submission
- [ ] Backend agent port comes from config service

### 7.9 No Regressions
- [ ] Load test with event-chunked still works
- [ ] Channel skipping for DOWN interfaces still works
- [ ] Auto-restart on backend death still works
- [ ] Existing tests continue to pass

---

## 8. Testing Plan

### 8.1 Unit Tests (Phase 1)
- Test each conversion function
- Test VALID_TRAFFIC_TYPES contains all frontend types
- Test feedback type validation

### 8.2 Integration Tests (Phase 1)
- Start production test via API
- Start load test with each video profile
- Submit each feedback type to interference test

### 8.3 Manual Validation (Phase 1)
- Run production test on Pi with 1 channel
- Run load test with video-1080p30 profile
- Run interference test and submit feedback

### 8.4 Phase 2 Tests
- Test WebSocket reconnection by dropping network
- Test session cleanup by creating >100 sessions
- Test interface remapping via API
- Test preflight with custom timeouts
- Test agent health monitoring with killed agent

---

## 9. Rollback Plan

If issues are discovered post-deployment:
1. Revert frontend changes (UI will be broken but backend stable)
2. Revert backend VALID_TRAFFIC_TYPES (frontend profiles rejected but no crash)
3. Full rollback via git revert if necessary

For Phase 2:
4. WebSocket changes: Revert to non-reconnecting version
5. Session locking: Remove locks if deadlock occurs
6. Interface mapping: Revert to hardcoded mapping

---

## 10. References

- Phase 1 Audit Report: Agent a239b97 output
- Phase 2 Audit Report: Agent a7a4c29 output (15 additional gaps)
- Frontend types: `packages/kiosk-ui/src/types/profiles.ts`
- Backend schemas: `packages/kiosk-backend/src/models/schemas.py`
- Traffic profiles: `packages/kiosk-backend/src/services/traffic_profiles.py`
- Interface manager: `packages/kiosk-backend/src/services/interface_manager.py`
- Session manager: `packages/kiosk-backend/src/services/session_manager.py`

---

## 11. Change Log

| Date | Phase | Changes |
|------|-------|---------|
| 2026-01-13 | Phase 1 | Initial SOW created, all 13 critical issues fixed |
| 2026-01-13 | Phase 2 | Added 10 additional gaps from deeper analysis |
| 2026-01-13 | Phase 1.1 | Aligned Lidar/RS485 frontend profiles with backend values |
