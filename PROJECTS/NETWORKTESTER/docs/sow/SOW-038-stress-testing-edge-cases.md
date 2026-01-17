# SOW-038: Stress Testing, Edge Cases & Input Validation

## Overview

This specification defines comprehensive stress testing, edge case handling, and input validation for the Load Test feature. It establishes limits, error handling behaviors, and resilience requirements to ensure robust operation under adverse conditions.

## Objectives

1. Define and enforce input validation limits
2. Handle agent/network failures gracefully
3. Prevent resource exhaustion
4. Ensure data integrity under stress
5. Provide clear error messages for all failure modes

---

## Part 1: Input Validation & Limits

### 1.1 Event Limits

| Parameter | Limit | Validation |
|-----------|-------|------------|
| `max_events` | 20 | Reject requests with >20 events |
| `min_segment_duration` | 2 seconds | Reject if any segment < 2s |
| `max_total_duration` | 3600 seconds (1 hour) | Reject if duration > 3600 |
| `min_total_duration` | 5 seconds | Reject if duration < 5 |
| `max_event_name_length` | 50 characters | Truncate or reject |
| `max_request_body_size` | 64KB | Reject larger payloads |

### 1.2 Event Time Validation

| Rule | Behavior |
|------|----------|
| Negative time values | Reject with error |
| Time > total duration | Reject with error |
| Duplicate times | Merge events or reject |
| Non-integer times | Round to nearest second |
| Events creating <2s segments | Reject with error explaining minimum |

### 1.3 Channel Configuration Validation

| Scenario | Behavior |
|----------|----------|
| Empty `channelConfigs` array | Default to bulk-tcp for all ports |
| Null `channelConfigs` | Default to bulk-tcp for all ports (with warning log) |
| Invalid `trafficType` | Reject with list of valid types |
| Unknown channel name | Reject with list of valid channels |
| Duplicate channel entries | Last entry wins |

### 1.4 Required Field Validation

All requests to `/load-test/start` must include:

```typescript
interface StartLoadTestRequest {
  ports: string[];              // Required, non-empty array
  duration_seconds: number;     // Required, 5-3600
  test_method: "continuous" | "event-chunked";  // Required
  events?: EventConfig[];       // Optional for continuous, required for event-chunked
}

interface EventConfig {
  time: number;                 // Required, 0 to duration_seconds
  name: string;                 // Required, 1-50 chars
  channelConfigs: ChannelConfig[];  // Optional, defaults applied
}

interface ChannelConfig {
  channel: string;              // Required, must match port
  trafficType: TrafficType;     // Required, must be valid type
}

type TrafficType =
  | "bulk-tcp" | "bulk-udp"
  | "video-hd" | "video-4k30" | "video-4k60"
  | "lidar-vlp16" | "lidar-os1"
  | "off";
```

### 1.5 Error Response Format

All validation errors must return:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human readable message",
    "details": {
      "field": "events",
      "constraint": "max_events",
      "value": 25,
      "limit": 20
    }
  }
}
```

HTTP Status Codes:
- 400: Validation errors
- 409: Concurrent test conflict
- 429: Rate limit exceeded
- 500: Internal server error
- 503: Agent unavailable

---

## Part 2: Agent & Network Failure Handling

### 2.1 Agent Connectivity

| Scenario | Detection | Response |
|----------|-----------|----------|
| Agent unreachable at test start | Connection timeout (5s) | Return 503 with "Agent unavailable" |
| Agent disconnect mid-segment | iperf3 exit/timeout | Mark segment as "failed", continue to next |
| Agent disconnect mid-test | Multiple segment failures | Mark test as "failed" after 3 consecutive failures |
| iperf3 process crash | Non-zero exit code | Mark segment "failed", log error, continue |

### 2.2 Segment Failure States

Segments can have these states:

```typescript
type SegmentState =
  | "pending"      // Not yet started
  | "testing"      // Currently executing
  | "populated"    // Completed successfully
  | "failed"       // Execution error
  | "skipped";     // Skipped due to early stop or previous failures
```

### 2.3 Failure Recovery Rules

1. **Single segment failure**: Log error, continue to next segment
2. **Two consecutive failures**: Log warning, continue with caution
3. **Three consecutive failures**: Stop test, mark as "failed"
4. **Agent timeout**: 10-second timeout per iperf3 connection attempt

### 2.4 Graceful Degradation

When agent issues detected:

```json
{
  "session_id": "...",
  "status": "failed",
  "error": {
    "code": "AGENT_CONNECTION_LOST",
    "message": "Lost connection to agent after segment 2",
    "last_successful_segment": 1,
    "failed_segments": [2, 3, 4]
  },
  "segments": [...]
}
```

---

## Part 3: Resource Management

### 3.1 Session Cleanup

| Rule | Implementation |
|------|----------------|
| Max session age | 24 hours |
| Max stored sessions | 100 |
| Cleanup trigger | On new test start |
| Cleanup strategy | Delete oldest first |

### 3.2 Memory Limits

| Resource | Limit |
|----------|-------|
| Max results per session | 1MB JSON |
| Max log retention | 1000 lines per session |
| iperf3 output buffer | 64KB |

### 3.3 Rate Limiting

| Endpoint | Limit |
|----------|-------|
| POST /load-test/start | 5 per minute |
| GET /load-test/:id/metrics | 60 per minute |
| POST /load-test/:id/stop | 10 per minute |

---

## Part 4: Test Specifications

### Category A: Input Validation Tests

#### A1: Event Count Limit
```bash
# Test: 21 events should be rejected
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":60,"test_method":"event-chunked",
       "events":[/* 21 events */]}'
# Expected: 400 with VALIDATION_ERROR, max_events exceeded
```

#### A2: Minimum Segment Duration
```bash
# Test: Events at t=0 and t=1 create 1s segment (below minimum)
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"A","channelConfigs":[...]},
                 {"time":1,"name":"B","channelConfigs":[...]}]}'
# Expected: 400 with error about minimum 2s segment duration
```

#### A3: Maximum Duration
```bash
# Test: 3601 seconds should be rejected
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":3601,"test_method":"event-chunked",...}'
# Expected: 400 with VALIDATION_ERROR, max duration exceeded
```

#### A4: Negative Event Time
```bash
# Test: Event with negative time
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":-5,"name":"Invalid",...}]}'
# Expected: 400 with VALIDATION_ERROR, time must be >= 0
```

#### A5: Event Time Beyond Duration
```bash
# Test: Event time exceeds total duration
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":15,"name":"TooLate",...}]}'
# Expected: 400 with VALIDATION_ERROR, time exceeds duration
```

#### A6: Invalid Traffic Type
```bash
# Test: Unknown traffic type
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"Test","channelConfigs":[
         {"channel":"CH 1","trafficType":"invalid-type"}]}]}'
# Expected: 400 with list of valid traffic types
```

#### A7: Event Name Too Long
```bash
# Test: 100-character event name
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"A...100 chars...Z",...}]}'
# Expected: 400 or truncated to 50 chars
```

#### A8: Empty Ports Array
```bash
# Test: No ports specified
curl -X POST "$API/load-test/start" \
  -d '{"ports":[],"duration_seconds":10,"test_method":"event-chunked",...}'
# Expected: 400 with VALIDATION_ERROR, ports required
```

#### A9: Missing Required Fields
```bash
# Test: No duration_seconds
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"test_method":"event-chunked",...}'
# Expected: 400 with VALIDATION_ERROR, duration_seconds required
```

#### A10: Invalid JSON
```bash
# Test: Malformed JSON
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1",}'
# Expected: 400 with JSON parse error
```

### Category B: Timing Edge Cases

#### B1: Zero-Second Segment
```bash
# Test: Two events at same time
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"A",...},{"time":0,"name":"B",...}]}'
# Expected: Merged into single event or rejected
```

#### B2: Fractional Times
```bash
# Test: Non-integer times
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0.5,"name":"Half",...}]}'
# Expected: Rounded to 1 or 0, or rejected
```

#### B3: Minimum Duration Test
```bash
# Test: 5-second test (minimum)
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked",
       "events":[{"time":0,"name":"Quick",...}]}'
# Expected: Succeeds
```

#### B4: Below Minimum Duration
```bash
# Test: 4-second test (below minimum)
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":4,...}'
# Expected: 400 with minimum duration error
```

### Category C: Agent Failure Simulation

#### C1: Agent Unreachable
```bash
# Precondition: Agent not running or unreachable
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,...}'
# Expected: 503 with AGENT_UNAVAILABLE error within 10s
```

#### C2: Segment Failure Handling
```bash
# Test: Start test, kill iperf3 on agent mid-segment
# Expected: Segment marked "failed", test continues
# Expected: Metrics show failed segment with error details
```

#### C3: Consecutive Failure Stop
```bash
# Test: Configure agent to fail all connections
# Expected: After 3 consecutive failures, test status = "failed"
```

### Category D: Concurrent Request Tests

#### D1: Double Start
```bash
# Test: Two start requests with same session in flight
curl -X POST "$API/load-test/start" ... &
curl -X POST "$API/load-test/start" ...
# Expected: Second request gets 409 Conflict
```

#### D2: Stop Non-Existent Session
```bash
curl -X POST "$API/load-test/fake-session-id/stop"
# Expected: 404 Not Found
```

#### D3: Metrics for Non-Existent Session
```bash
curl "$API/load-test/fake-session-id/metrics"
# Expected: 404 Not Found
```

#### D4: Stop Already Stopped
```bash
# Start and stop test
SESSION=$(curl -X POST "$API/load-test/start" ... | jq -r '.session_id')
curl -X POST "$API/load-test/$SESSION/stop"
curl -X POST "$API/load-test/$SESSION/stop"
# Expected: Second stop returns success (idempotent) or 400
```

### Category E: Security & Sanitization

#### E1: XSS in Event Name
```bash
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"<script>alert(1)</script>",...}]}'
# Expected: Name sanitized or rejected, no script execution
```

#### E2: SQL Injection Attempt
```bash
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"'; DROP TABLE sessions; --",...}]}'
# Expected: Treated as literal string, no SQL execution
```

#### E3: Command Injection Attempt
```bash
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"; rm -rf /",...}]}'
# Expected: Treated as literal string, no command execution
```

#### E4: Oversized Payload
```bash
# Test: Send 100KB JSON body
dd if=/dev/zero bs=100000 count=1 | curl -X POST "$API/load-test/start" \
  -H "Content-Type: application/json" --data-binary @-
# Expected: 413 Payload Too Large or 400
```

### Category F: Stress Tests

#### F1: Maximum Events
```bash
# Test: Exactly 20 events (at limit)
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":60,"test_method":"event-chunked",
       "events":[/* exactly 20 events, 3s apart */]}'
# Expected: Succeeds, all 20 segments execute
```

#### F2: Rapid Metrics Polling
```bash
# Test: 100 metrics requests in 10 seconds
for i in {1..100}; do
  curl -s "$API/load-test/$SESSION/metrics" &
done
wait
# Expected: All requests succeed or rate-limited gracefully
```

#### F3: Long-Running Test
```bash
# Test: 1-hour test with events every 3 minutes
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":3600,"test_method":"event-chunked",
       "events":[/* 20 events at 0, 180, 360, ... */]}'
# Expected: Completes without memory growth, all segments populated
```

---

## Part 5: Implementation Requirements

### 5.1 Backend Changes (load_test.py)

1. Add validation function `validate_load_test_request()`
2. Add constants for all limits
3. Implement segment failure handling with retry logic
4. Add session cleanup on startup
5. Implement proper error response format

### 5.2 Validation Constants

```python
# Validation limits
MAX_EVENTS = 20
MIN_SEGMENT_DURATION = 2  # seconds
MAX_TOTAL_DURATION = 3600  # 1 hour
MIN_TOTAL_DURATION = 5  # seconds
MAX_EVENT_NAME_LENGTH = 50
MAX_REQUEST_BODY_SIZE = 65536  # 64KB
MAX_STORED_SESSIONS = 100
SESSION_MAX_AGE_HOURS = 24

# Valid traffic types
VALID_TRAFFIC_TYPES = [
    "bulk-tcp", "bulk-udp",
    "video-hd", "video-4k30", "video-4k60",
    "lidar-vlp16", "lidar-os1",
    "off"
]
```

### 5.3 Error Codes

```python
class ErrorCode(Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CONCURRENT_TEST = "CONCURRENT_TEST"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    AGENT_UNAVAILABLE = "AGENT_UNAVAILABLE"
    AGENT_CONNECTION_LOST = "AGENT_CONNECTION_LOST"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    INTERNAL_ERROR = "INTERNAL_ERROR"
```

---

## Part 6: Test Script Requirements

### 6.1 Automated Test Script

Create `scripts/test-stress-validation.sh` with:
- All Category A-F tests
- Pass/fail reporting
- Summary statistics
- Exit code = number of failures

### 6.2 Test Categories in Script

```bash
# Structure:
# - Input validation tests (A1-A10)
# - Timing edge cases (B1-B4)
# - Agent failure tests (C1-C3) - may require manual setup
# - Concurrent tests (D1-D4)
# - Security tests (E1-E4)
# - Stress tests (F1-F3)
```

---

## Acceptance Criteria

### Must Pass

1. [ ] All 10 input validation tests (A1-A10) pass
2. [ ] All 4 timing edge case tests (B1-B4) pass
3. [ ] All 4 concurrent request tests (D1-D4) pass
4. [ ] All 4 security tests (E1-E4) pass
5. [ ] Stress test F1 (20 events) passes
6. [ ] Error responses match specified format
7. [ ] All validation limits enforced as specified

### Should Pass (Environment Dependent)

1. [ ] Agent failure tests (C1-C3) if agent can be controlled
2. [ ] Long-running test F3 (time permitting)

### Documentation

1. [ ] All error codes documented in AGENT_REFERENCE.md
2. [ ] Validation limits documented in API docs

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial specification |
