# SOW-034: Test Methods and Enhanced Metrics Collection

## Overview

**Status**: Phase 1 IMPLEMENTED
**Priority**: HIGH
**Estimated Complexity**: High
**Affected Components**: Backend (load_test.py, schemas.py, agent), Frontend (profiles, useTestEngine)
**Dependencies**: SOW-033 (Load Test API Alignment) - Phase 1 COMPLETE

## Problem Statement

The current load test implementation has fundamental limitations:

1. **Single Test Method**: Only runs continuous 5-second intervals (Method A), no event-chunked option
2. **Basic Metrics Only**: iperf3 provides throughput/loss but not application-specific metrics
3. **No Event Synchronization**: Timeline events are visual only, not tied to test segments
4. **RS485 Unsupported**: Request/response latency testing requires different approach than bulk transfer
5. **No Threshold Monitoring**: No way to detect/warn when metrics exceed acceptable limits

## Current State (from SOW-033)

Method A (Continuous) is **already partially implemented**:
- Backend runs 5-second iperf3 intervals in a loop
- Metrics update after each interval
- Frontend polls every 500ms

What's missing:
- `test_method` field in API (defaults to continuous behavior)
- Method C (Event-Chunked) implementation
- Enhanced metrics from Agent
- Threshold configuration and monitoring

## Requirements

### REQ-1: Dual Test Methods

Support two test execution methods, selectable per profile:

#### Method A: Continuous (EXISTING - needs polish)
```
[5-sec test] → metrics → [5-sec test] → metrics → [5-sec test] → ...
```

**Characteristics:**
- Runs 5-second iperf3 tests in a loop
- Updates metrics after each interval
- Provides near-real-time throughput visibility
- Small gaps between tests (~0.5 sec)

**Best For:**
- Continuous monitoring
- Detecting intermittent issues
- Production pass/fail tests
- When timeline events are not critical

**Current Implementation:** `load_test.py` lines 70-193

#### Method C: Event-Chunked Tests (NEW)
```
Event 1 (0:00-1:00) → [full test] → collect metrics → record
Event 2 (1:00-2:30) → [full test] → collect metrics → record
...
```

**Characteristics:**
- Runs complete iperf3 test for each event segment
- Collects full bidirectional metrics between events
- Perfect alignment with timeline events
- Complete packet loss/jitter data per segment

**Best For:**
- Scenario comparison testing
- Before/after configuration changes
- Video/LiDAR quality testing
- When event segmentation matters

### REQ-2: API Schema Updates

#### 2.1 Start Request Schema

**Backend Changes** (`schemas.py`):

```python
from enum import Enum

class TestMethod(str, Enum):
    CONTINUOUS = "continuous"
    EVENT_CHUNKED = "event-chunked"

class LoadTestStartRequest(BaseModel):
    duration_seconds: int
    ports: list[str]
    traffic_type: str = "tcp"
    traffic_pattern: str = "constant"
    parallel_streams: int = 4
    test_method: TestMethod = TestMethod.CONTINUOUS  # NEW
    events: list[dict] | None = None  # NEW: Timeline events for event-chunked
    channel_configs: list[dict] | None = None  # NEW: Per-channel traffic types
```

**Frontend Changes** (`useTestEngine.ts`):

```typescript
const response = await api.post('/load-test/start', {
  duration_seconds: plan.duration,
  ports: ports,
  traffic_type: trafficType,
  traffic_pattern: 'constant',
  parallel_streams: 4,
  test_method: profile?.settings?.testMethod || 'continuous',  // NEW
  events: plan.events,  // NEW: Send timeline events
  channel_configs: channelConfigs.slice(0, channelCount).map(c => ({
    channel: toBackendPort(c.channel),
    trafficType: c.trafficType,
  })),  // NEW: Per-channel config
});
```

#### 2.2 Metrics Response Schema

**Continuous Method Response:**
```json
{
  "session_id": "load_xxx",
  "status": "running",
  "test_method": "continuous",
  "elapsed_seconds": 45.2,
  "total_seconds": 300,
  "channels": [
    {
      "channel": "ch1",
      "trafficType": "video-4k30",
      "throughputMbps": 24.8,
      "jitterMs": 1.2,
      "lossPercent": 0.02,
      "status": "ok",
      "warnings": []
    }
  ],
  "aggregate": {
    "throughput_mbps": 1757,
    "efficiency_percent": 87.85
  },
  "metrics": {
    "interval": 5,
    "total_intervals": 60
  }
}
```

**Event-Chunked Method Response:**
```json
{
  "session_id": "load_xxx",
  "status": "running",
  "test_method": "event-chunked",
  "elapsed_seconds": 75.0,
  "total_seconds": 180,
  "current_segment": {
    "index": 1,
    "event_name": "Add Interference",
    "start_time": 60,
    "end_time": 150,
    "state": "testing",
    "progress_percent": 16.7
  },
  "segments": [
    {
      "index": 0,
      "event_name": "Baseline",
      "start_time": 0,
      "end_time": 60,
      "state": "populated",
      "channels": [
        {
          "channel": "ch1",
          "trafficType": "video-4k30",
          "throughputMbps": 24.8,
          "jitterMs": 1.2,
          "lossPercent": 0.02,
          "burstLossEvents": 0,
          "status": "ok",
          "warnings": []
        }
      ],
      "aggregate": {
        "throughput_mbps": 34.6,
        "efficiency_percent": 95.2
      }
    },
    {
      "index": 1,
      "event_name": "Add Interference",
      "start_time": 60,
      "end_time": 150,
      "state": "testing",
      "channels": null
    },
    {
      "index": 2,
      "event_name": "Recovery",
      "start_time": 150,
      "end_time": 180,
      "state": "pending",
      "channels": null
    }
  ]
}
```

### REQ-3: Profile Settings Extension

**Frontend Changes** (`profiles.ts`):

```typescript
export type TestMethod = 'continuous' | 'event-chunked';

export interface ThresholdConfig {
  // Video/LiDAR thresholds
  jitterMs?: number;        // e.g., 5ms - warn if exceeded
  lossPercent?: number;     // e.g., 0.1% - warn if exceeded
  burstLossMax?: number;    // e.g., 3 - warn if burst loss events exceed

  // RS485 thresholds
  rttMs?: number;           // e.g., 20ms - warn if exceeded
  successRateMin?: number;  // e.g., 99% - warn if below

  // Bulk thresholds
  throughputMinMbps?: number;  // e.g., 800 - warn if below
}

export interface ProfileSettings {
  testMode: TestMode;
  testMethod: TestMethod;     // NEW: 'continuous' | 'event-chunked'
  duration: number;
  thresholds?: ThresholdConfig;  // NEW: Threshold configuration
  // ... existing fields
}

export const DEFAULT_PROFILE_SETTINGS: ProfileSettings = {
  testMode: 'sequential',
  testMethod: 'continuous',
  duration: 60,
  thresholds: {
    jitterMs: 5,
    lossPercent: 0.1,
    throughputMinMbps: 800,
  },
};
```

**UI Changes** (Profile Editor):
- Add test method selector (radio buttons or dropdown)
- Show description of each method
- Add threshold configuration fields
- Recommend method based on traffic types in profile

### REQ-4: Enhanced Metrics by Traffic Type

#### 4.1 Bulk TCP Metrics (iperf3 native)
```typescript
interface BulkTcpMetrics {
  throughputMbps: number;
  retransmits: number;
  rttMs: number;
}
```
**Collection**: iperf3 client output (already available)

#### 4.2 Bulk UDP Metrics (iperf3 native)
```typescript
interface BulkUdpMetrics {
  throughputMbps: number;
  packetLossPercent: number;
  jitterMs: number;
  outOfOrder: number;
}
```
**Collection**: iperf3 client output includes server stats

#### 4.3 Video Metrics (REQUIRES AGENT ENHANCEMENT)
```typescript
interface VideoMetrics {
  // From iperf3
  throughputMbps: number;
  packetLossPercent: number;
  jitterMs: number;

  // ENHANCED - Agent must track
  burstLossEvents: number;      // Consecutive packets lost (>3)
  maxBurstLength: number;       // Longest burst loss sequence
  interPacketJitterMs: number;  // Variation between packets
  estimatedFrameLoss: number;   // Based on packet grouping
}
```
**Collection**: Agent tracks packet sequences during test

#### 4.4 LiDAR Metrics (REQUIRES AGENT ENHANCEMENT)
```typescript
interface LidarMetrics {
  // From iperf3
  throughputMbps: number;
  packetLossPercent: number;

  // ENHANCED - Agent must track
  outOfOrderPercent: number;    // Sequence number violations
  scanLineGaps: number;         // Missing segments per rotation
  maxGapDurationMs: number;     // Longest gap in data
  rotationIntegrity: number;    // % of complete rotations (20Hz)
}
```
**Collection**: Agent tracks sequence numbers and timing

#### 4.5 RS485 Metrics (NEW PROTOCOL REQUIRED)
```typescript
interface Rs485Metrics {
  // NOT from iperf3 - custom request/response test
  avgRttMs: number;
  minRttMs: number;
  maxRttMs: number;
  jitterPercent: number;        // RTT variation
  commandsSent: number;
  commandsAcknowledged: number;
  successRate: number;          // % acknowledged
  timeouts: number;             // No response within threshold
}
```
**Collection**: Custom ping-pong protocol between Controller and Agent

### REQ-5: Threshold Monitoring

**Backend Implementation** (`load_test.py`):

```python
def check_thresholds(channel_metrics: dict, thresholds: dict) -> list[dict]:
    """Check metrics against thresholds, return warnings."""
    warnings = []

    if thresholds.get("jitterMs") and channel_metrics.get("jitterMs"):
        if channel_metrics["jitterMs"] > thresholds["jitterMs"]:
            warnings.append({
                "metric": "jitter",
                "value": channel_metrics["jitterMs"],
                "threshold": thresholds["jitterMs"],
                "severity": "warning" if channel_metrics["jitterMs"] < thresholds["jitterMs"] * 1.5 else "error"
            })

    if thresholds.get("lossPercent") and channel_metrics.get("lossPercent"):
        if channel_metrics["lossPercent"] > thresholds["lossPercent"]:
            warnings.append({
                "metric": "packetLoss",
                "value": channel_metrics["lossPercent"],
                "threshold": thresholds["lossPercent"],
                "severity": "warning" if channel_metrics["lossPercent"] < thresholds["lossPercent"] * 2 else "error"
            })

    # ... similar for other thresholds

    return warnings
```

**Channel Status Calculation:**
```python
def get_channel_status(warnings: list[dict]) -> str:
    if any(w["severity"] == "error" for w in warnings):
        return "error"
    if any(w["severity"] == "warning" for w in warnings):
        return "warning"
    return "ok"
```

### REQ-6: Agent Enhanced Metrics API

**New Agent Endpoints:**

```python
# Start metrics collection for a test session
POST /api/v1/metrics/start
{
  "session_id": "load_xxx",
  "traffic_types": ["video-4k30", "lidar-vlp16"],
  "ports": [5201, 5202]
}

# Get collected metrics (call at end of test segment)
GET /api/v1/metrics/{session_id}
Response:
{
  "session_id": "load_xxx",
  "ports": [
    {
      "port": 5201,
      "traffic_type": "video-4k30",
      "packets_received": 125000,
      "packets_expected": 125500,
      "burst_loss_events": 3,
      "max_burst_length": 5,
      "out_of_order": 12,
      "jitter_samples": [0.2, 0.3, 0.1, ...],
      "inter_packet_gaps_ms": [...]
    }
  ]
}

# Stop metrics collection
POST /api/v1/metrics/stop
{
  "session_id": "load_xxx"
}
```

### REQ-7: RS485 Request/Response Test

Since iperf3 doesn't support request/response latency testing, implement a custom protocol:

**Controller Side:**
```python
async def run_rs485_test(
    agent_ip: str,
    port: int,
    duration_seconds: int,
    message_size: int = 100,
    interval_ms: int = 100,
) -> Rs485Metrics:
    """Send request, wait for response, measure RTT."""
    results = []

    start_time = time.time()
    while time.time() - start_time < duration_seconds:
        request_time = time.time()
        await send_request(agent_ip, port, message_size)

        try:
            response = await wait_for_response(timeout_ms=50)
            rtt = (time.time() - request_time) * 1000
            results.append({"rtt_ms": rtt, "success": True})
        except TimeoutError:
            results.append({"rtt_ms": None, "success": False})

        await asyncio.sleep(interval_ms / 1000)

    return calculate_rs485_metrics(results)
```

**Agent Side:**
```python
@router.post("/api/v1/rs485/echo")
async def rs485_echo(request: Request):
    """Echo back request data for RTT measurement."""
    data = await request.body()
    return Response(content=data, media_type="application/octet-stream")
```

### REQ-8: Backend Test Orchestration

**Method A Implementation** (`load_test.py` - existing, needs enhancement):

```python
async def run_continuous_test(session_id: str, thresholds: dict) -> None:
    """Method A: Short sequential tests with live metrics."""
    INTERVAL_SECONDS = 5

    while elapsed < total_duration:
        results = await run_iperf3_interval(INTERVAL_SECONDS)

        # Check thresholds and add warnings
        for channel in results["channels"]:
            channel["warnings"] = check_thresholds(channel, thresholds)
            channel["status"] = get_channel_status(channel["warnings"])

        session.results = results

        if session.status != "running":
            break
```

**Method C Implementation** (`load_test.py` - new):

```python
async def run_event_chunked_test(session_id: str, events: list, thresholds: dict) -> None:
    """Method C: Full test per timeline event."""
    events = sorted(events, key=lambda e: e["time"])
    events.append({"time": total_duration, "name": "END"})

    segments = []
    previous_time = 0

    for i, event in enumerate(events):
        segment_duration = event["time"] - previous_time

        if segment_duration > 0:
            # Update current segment state
            session.results["current_segment"] = {
                "index": i,
                "event_name": event["name"],
                "start_time": previous_time,
                "end_time": event["time"],
                "state": "testing",
            }

            # Start enhanced metrics collection on Agent
            await agent_client.start_metrics(session_id, traffic_types)

            # Run iperf3 for this segment
            results = await run_iperf3_segment(segment_duration)

            # Collect enhanced metrics from Agent
            agent_metrics = await agent_client.get_metrics(session_id)

            # Stop Agent metrics collection
            await agent_client.stop_metrics(session_id)

            # Merge iperf3 + agent metrics
            merged = merge_metrics(results, agent_metrics)

            # Check thresholds
            for channel in merged["channels"]:
                channel["warnings"] = check_thresholds(channel, thresholds)
                channel["status"] = get_channel_status(channel["warnings"])

            # Store segment results
            segments.append({
                "index": i,
                "event_name": event["name"],
                "start_time": previous_time,
                "end_time": event["time"],
                "state": "populated",
                "channels": merged["channels"],
                "aggregate": merged["aggregate"],
            })

            session.results["segments"] = segments

        previous_time = event["time"]
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND                                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  Profile Settings                    useTestEngine                       │
│  ┌──────────────┐                   ┌──────────────────────────┐        │
│  │ testMethod   │───────────────────▶│ POST /load-test/start   │        │
│  │ thresholds   │                   │ { test_method, events,   │        │
│  │ events       │                   │   channel_configs, ... } │        │
│  └──────────────┘                   └──────────────────────────┘        │
│                                              │                           │
│                                              ▼                           │
│                                     ┌──────────────────────────┐        │
│                                     │ Poll GET /metrics        │        │
│                                     │ every 500ms              │        │
│                                     └──────────────────────────┘        │
│                                              │                           │
│                    ┌─────────────────────────┼─────────────────────────┐│
│                    ▼                         ▼                         ▼│
│            ┌─────────────┐          ┌─────────────┐          ┌─────────┐│
│            │ Plot        │          │ Log         │          │ Status  ││
│            │ (SOW-035)   │          │ (SOW-035)   │          │ Table   ││
│            └─────────────┘          └─────────────┘          └─────────┘│
└─────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              BACKEND                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     load_test.py                                 │    │
│  │  ┌─────────────────────┐    ┌─────────────────────────────────┐ │    │
│  │  │ run_continuous_test │    │ run_event_chunked_test          │ │    │
│  │  │ (Method A)          │    │ (Method C)                      │ │    │
│  │  │                     │    │                                 │ │    │
│  │  │ • 5-sec intervals   │    │ • Full test per event          │ │    │
│  │  │ • Live metrics      │    │ • Segment-based results        │ │    │
│  │  │ • No Agent metrics  │    │ • Agent metrics integration    │ │    │
│  │  └─────────────────────┘    └─────────────────────────────────┘ │    │
│  │                                       │                          │    │
│  │                                       ▼                          │    │
│  │                          ┌─────────────────────────┐             │    │
│  │                          │ check_thresholds()      │             │    │
│  │                          │ → warnings[], status    │             │    │
│  │                          └─────────────────────────┘             │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                       │                                  │
└───────────────────────────────────────┼──────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              AGENT                                       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐  │
│  │ iperf3 server   │  │ /metrics/start  │  │ /rs485/echo            │  │
│  │ (existing)      │  │ /metrics/{id}   │  │ (new - RTT test)       │  │
│  │                 │  │ /metrics/stop   │  │                         │  │
│  │                 │  │ (new - enhanced)│  │                         │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────┘  │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

## Implementation Order

### Phase 1: API Schema & Method Selection

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 1.1 | Backend | Add `test_method` to LoadTestStartRequest schema | HIGH |
| 1.2 | Backend | Add `test_method` to metrics response | HIGH |
| 1.3 | Frontend | Add `testMethod` to ProfileSettings type | HIGH |
| 1.4 | Frontend | Send `test_method` in start request | HIGH |
| 1.5 | Frontend | Add method selector UI in profile editor | MEDIUM |

### Phase 2: Event-Chunked Method (C)

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 2.1 | Backend | Implement `run_event_chunked_test()` | HIGH |
| 2.2 | Backend | Add segment state tracking | HIGH |
| 2.3 | Backend | Route to correct method based on `test_method` | HIGH |
| 2.4 | Frontend | Handle segment-based metrics response | HIGH |
| 2.5 | Frontend | Send events array in start request | HIGH |

### Phase 3: Threshold Monitoring

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 3.1 | Frontend | Add `ThresholdConfig` to profile settings | HIGH |
| 3.2 | Frontend | Threshold configuration UI | MEDIUM |
| 3.3 | Backend | Implement `check_thresholds()` | HIGH |
| 3.4 | Backend | Add warnings to channel metrics | HIGH |
| 3.5 | Backend | Calculate channel status from warnings | HIGH |

### Phase 4: Enhanced Agent Metrics

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 4.1 | Agent | Add /metrics/start endpoint | HIGH |
| 4.2 | Agent | Implement packet sequence tracking | HIGH |
| 4.3 | Agent | Implement burst loss detection | MEDIUM |
| 4.4 | Agent | Add /metrics/{session_id} endpoint | HIGH |
| 4.5 | Backend | Integrate agent metrics into results | MEDIUM |

### Phase 5: RS485 Support

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 5.1 | Agent | Add /rs485/echo endpoint | MEDIUM |
| 5.2 | Backend | Implement RS485 request/response test | MEDIUM |
| 5.3 | Frontend | RS485 metrics display | LOW |

## Traffic Type Support Matrix

| Traffic Type | iperf3 | Method A | Method C | Agent Enhanced | Custom Protocol |
|--------------|--------|----------|----------|----------------|-----------------|
| bulk-tcp | ✅ | ✅ | ✅ | ❌ | ❌ |
| bulk-tcp-bidir | ✅ | ✅ | ✅ | ❌ | ❌ |
| bulk-udp | ✅ | ✅ | ✅ | ❌ | ❌ |
| bulk-udp-bidir | ✅ | ✅ | ✅ | ❌ | ❌ |
| video-* | ✅ | ⚠️ | ✅ | ✅ Required | ❌ |
| lidar-* | ✅ | ⚠️ | ✅ | ✅ Required | ❌ |
| rs485-* | ❌ | ❌ | ❌ | ❌ | ✅ Required |

Legend:
- ✅ Fully supported
- ⚠️ Basic support (no advanced metrics)
- ❌ Not applicable

## Acceptance Criteria

### Phase 1 Complete When:
- [ ] Backend accepts `test_method` in start request
- [ ] Metrics response includes `test_method` field
- [ ] Profile settings include `testMethod` field
- [ ] Frontend sends `test_method` in start request
- [ ] Profile editor shows method selector

### Phase 2 Complete When:
- [ ] Method C runs complete test per event segment
- [ ] Segments have state: pending/testing/populated
- [ ] Metrics response includes `segments[]` array
- [ ] Frontend receives and stores segment data
- [ ] `current_segment` shows progress during test

### Phase 3 Complete When:
- [ ] Thresholds configurable per profile
- [ ] Backend checks metrics against thresholds
- [ ] Warnings included in channel metrics
- [ ] Channel status reflects warning state (ok/warning/error)

### Phase 4 Complete When:
- [ ] Agent tracks packet sequences during test
- [ ] Burst loss events detected and counted
- [ ] Out-of-order packets tracked
- [ ] Enhanced metrics returned via API
- [ ] Video/LiDAR tests show advanced metrics

### Phase 5 Complete When:
- [ ] RS485 request/response test works
- [ ] RTT latency measured accurately
- [ ] Command success rate tracked
- [ ] Results display RS485-specific metrics

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Agent packet tracking overhead | Medium | Profile to enable/disable per traffic type |
| Event-chunked has gaps between segments | Low | Document as expected behavior |
| RS485 test different from iperf3 | Low | Clear UI distinction |
| Complex results structure | Medium | Phase implementation, validate each step |
| Threshold config complexity | Low | Provide sensible defaults |

## Dependencies

- SOW-033 (Load Test API Alignment) - Phase 1 COMPLETE
- Agent service must be updated and deployed for Phase 4+
- Frontend profile editor needs enhancement
- SOW-035 depends on this for visualization

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-10 | Claude | Initial SOW based on brainstorm session |
| 2.0 | 2026-01-10 | Claude | Added: API schemas, threshold monitoring, data flow diagram, segment states, SOW-033/035 alignment |
