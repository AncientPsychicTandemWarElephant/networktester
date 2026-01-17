# SOW-039: Video Testing Validation & Bug Fixes

## Overview

This specification validates the video traffic testing implementation and applies bug fixes identified in SOW-038 testing. The video testing feature uses iperf3 to simulate video bandwidth profiles but does not perform actual video frame validation.

## Objectives

1. Validate video profile bandwidth targets are achieved
2. Verify packet loss and jitter metrics are accurately reported
3. Document video testing limitations and actual behavior
4. Apply bug fixes from SOW-038 audit (D4, F001, F003, F004, F005)
5. Create comprehensive test suite for video traffic profiles

---

## Part 1: Video Testing Architecture

### 1.1 What Video Testing Actually Does

The "video" traffic types are **bandwidth simulation profiles** using iperf3 UDP mode:

| Profile | Bandwidth Target | Protocol | Streams | Simulates |
|---------|-----------------|----------|---------|-----------|
| `video-hd` | 25 Mbps | UDP | 1 | 1080p HD camera |
| `video-4k30` | 50 Mbps | UDP | 1 | 4K @ 30fps camera |
| `video-4k60` | 100 Mbps | UDP | 1 | 4K @ 60fps camera |

### 1.2 Execution Flow

```
Frontend: User selects "video-4k30"
    │
    ▼
Backend: Looks up profile → {protocol: "udp", bandwidth: "50M", streams: 1}
    │
    ▼
iperf3 Client (Kiosk): iperf3 -c <agent_ip> -u -b 50M -t <duration> -J
    │
    ▼
iperf3 Server (Agent): Receives UDP packets, measures:
    - Throughput (bits/second)
    - Jitter (ms)
    - Packet loss (count and %)
    │
    ▼
Results: {throughputMbps: 49.2, jitter_ms: 0.5, loss_percent: 0.01}
```

### 1.3 What IS Tested

| Metric | Description | How Measured |
|--------|-------------|--------------|
| Throughput | Achieved bandwidth in Mbps | iperf3 bits_per_second |
| Jitter | Packet inter-arrival variance | iperf3 jitter_ms |
| Packet Loss | Lost packets / total packets | iperf3 lost_packets |
| Total Packets | Packets sent during test | iperf3 packets |

### 1.4 What IS NOT Tested (Documented Limitations)

| Aspect | Status | Reason |
|--------|--------|--------|
| Video frame integrity | Not tested | No actual video data sent |
| Codec validation | Not tested | iperf3 sends random UDP data |
| Frame loss calculation | Not tested | Only raw packet loss reported |
| Burst loss detection | Not tested | Total loss only, no pattern analysis |
| Playback quality | Not tested | No video decoder involved |

**Note:** This is architecturally correct for **network capacity validation** - testing if the network can sustain video bitrates. It does not validate end-to-end video quality.

---

## Part 2: Validation Requirements

### 2.1 Bandwidth Accuracy Tests

Each video profile must achieve within 10% of target bandwidth on a healthy network:

| Profile | Target | Pass Criteria |
|---------|--------|---------------|
| `video-hd` | 25 Mbps | 22.5 - 27.5 Mbps |
| `video-4k30` | 50 Mbps | 45 - 55 Mbps |
| `video-4k60` | 100 Mbps | 90 - 110 Mbps |

### 2.2 Packet Loss Validation

| Scenario | Expected | Test Method |
|----------|----------|-------------|
| Healthy network | <0.1% loss | Run video profile, verify loss_percent |
| Degraded network | 1-5% loss | Simulate congestion, verify detection |
| Metrics presence | loss_percent field exists | Check API response structure |

### 2.3 Jitter Validation

| Scenario | Expected | Test Method |
|----------|----------|-------------|
| Healthy network | <5ms jitter | Run video profile, verify jitter_ms |
| Metrics presence | jitter_ms field exists | Check API response structure |

### 2.4 Profile Differentiation

Tests to verify profiles are NOT identical:

| Test | Expected |
|------|----------|
| video-hd bandwidth | ~25 Mbps (NOT 50 or 100) |
| video-4k30 bandwidth | ~50 Mbps (NOT 25 or 100) |
| video-4k60 bandwidth | ~100 Mbps (NOT 25 or 50) |
| All profiles use UDP | Protocol = UDP for all video types |

---

## Part 3: Bug Fixes (From SOW-038 Audit)

### 3.1 F001: Request Body Size Limit

**Status:** IMPLEMENTED (ready for deployment)

**Implementation:**
- New middleware: `middleware/body_size_limit.py`
- Enforces 64KB max request body
- Returns 413 for oversized requests

### 3.2 F003: Session Age Cleanup

**Status:** IMPLEMENTED (ready for deployment)

**Implementation:**
- `session_manager.py`: Added `_cleanup_old_sessions()` method
- Removes sessions older than 24 hours
- Called during `_archive_session()`

### 3.3 F004: Duplicate Event Time Detection

**Status:** IMPLEMENTED (ready for deployment)

**Implementation:**
- `load_test.py`: Added explicit duplicate time check (lines 202-215)
- Returns clear error: "Duplicate event time: Xs"
- Constraint: "unique_times"

### 3.4 F005: Metrics Rate Limit

**Status:** IMPLEMENTED (ready for deployment)

**Implementation:**
- `load_test.py`: Changed from `100/minute` to `60/minute` (line 872)

### 3.5 D4: Stop Already Stopped Session

**Status:** IMPLEMENTED (ready for deployment)

**Implementation:**
- `load_test.py`: Added check for already stopped sessions (lines 970-976)
- Returns session status idempotently instead of 500 error

---

## Part 4: Test Specifications

### Category V: Video Profile Validation Tests

#### V1: Video HD Bandwidth Target
```bash
# Test: video-hd achieves ~25 Mbps
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":8,"test_method":"event-chunked",
       "events":[{"time":0,"name":"VideoHD","channelConfigs":[
         {"channel":"CH 1","trafficType":"video-hd"}]}]}'
# Wait for completion
# Expected: throughputMbps between 20 and 30
```

#### V2: Video 4K30 Bandwidth Target
```bash
# Test: video-4k30 achieves ~50 Mbps
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":8,"test_method":"event-chunked",
       "events":[{"time":0,"name":"Video4K30","channelConfigs":[
         {"channel":"CH 1","trafficType":"video-4k30"}]}]}'
# Expected: throughputMbps between 45 and 55
```

#### V3: Video 4K60 Bandwidth Target
```bash
# Test: video-4k60 achieves ~100 Mbps
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":8,"test_method":"event-chunked",
       "events":[{"time":0,"name":"Video4K60","channelConfigs":[
         {"channel":"CH 1","trafficType":"video-4k60"}]}]}'
# Expected: throughputMbps between 90 and 110
```

#### V4: Packet Loss Metric Present
```bash
# Test: Verify packet loss metric is returned
# Get metrics after video test
# Expected: segments[0].channels[0] has loss_percent or lossPercent field
```

#### V5: Jitter Metric Present
```bash
# Test: Verify jitter metric is returned
# Get metrics after video test
# Expected: segments[0].channels[0] has jitter_ms or jitterMs field
```

#### V6: Profile Differentiation
```bash
# Test: Each profile produces different bandwidth
# Run video-hd, video-4k30, video-4k60 sequentially
# Expected: Measured bandwidths are distinct (not all 25, 50, or 100)
```

### Category BF: Bug Fix Validation Tests

#### BF1: Body Size Limit (64KB)
```bash
# Test: 100KB payload should be rejected
dd if=/dev/zero bs=100000 count=1 2>/dev/null | base64 > /tmp/bigpayload.txt
BIGDATA=$(cat /tmp/bigpayload.txt)
curl -X POST "$API/load-test/start" \
  -H "Content-Type: application/json" \
  -d "{\"ports\":[\"port1\"],\"duration_seconds\":10,\"test_method\":\"event-chunked\",\"padding\":\"$BIGDATA\"}"
# Expected: 413 Payload Too Large
```

#### BF2: Duplicate Event Times Rejection
```bash
# Test: Two events at same time
curl -X POST "$API/load-test/start" \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked",
       "events":[{"time":0,"name":"A","channelConfigs":[...]},
                 {"time":0,"name":"B","channelConfigs":[...]}]}'
# Expected: 400 with "unique_times" constraint error
```

#### BF3: Rate Limit on Metrics (60/minute)
```bash
# Test: 70 requests in 1 minute should hit rate limit
for i in {1..70}; do
  curl -s -o /dev/null -w "%{http_code}\n" "$API/load-test/test-session/metrics"
done | grep -c "429"
# Expected: Some 429 responses after 60 requests
```

#### BF4: Stop Already Stopped (Idempotent)
```bash
# Test: Double stop should not error
SESSION=$(start_test ... | jq -r '.session_id')
curl -X POST "$API/load-test/$SESSION/stop"
HTTP2=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$API/load-test/$SESSION/stop")
# Expected: HTTP 200 (idempotent), NOT 500
```

#### BF5: Session Cleanup (Documented)
```bash
# Test: Verify session cleanup constants are set
# Check that MAX_STORED_SESSIONS=100 and SESSION_MAX_AGE_HOURS=24
# are defined in session_manager.py
# Expected: Constants present
```

---

## Part 5: Implementation Requirements

### 5.1 Test Script

Create `scripts/test-video-validation.sh` with:
- All Category V tests (V1-V6)
- All Category BF tests (BF1-BF5)
- Pass/fail reporting
- Summary statistics

### 5.2 API Response Enhancement (Optional)

Currently, video metrics may not include jitter/loss in the response. If missing, add to segment result structure:

```python
# In load_test.py, run_segment_tests()
return {
    "port": port,
    "trafficType": traffic_type,
    "throughputMbps": round(throughput, 2),
    "status": status,
    # Add these if available from iperf3 result:
    "jitterMs": result.get("jitter_ms"),
    "lossPercent": result.get("loss_percent"),
    "lostPackets": result.get("lost_packets"),
    "totalPackets": result.get("total_packets"),
}
```

### 5.3 Deployment

Deploy all changes to Pi and verify:
1. Bug fixes (F001, F003, F004, F005, D4) are working
2. Video profiles hit their bandwidth targets
3. Metrics include packet loss and jitter data

---

## Acceptance Criteria

### Must Pass

1. [ ] V1: video-hd achieves 20-30 Mbps
2. [ ] V2: video-4k30 achieves 45-55 Mbps
3. [ ] V3: video-4k60 achieves 90-110 Mbps
4. [ ] V4: Packet loss metric present in response
5. [ ] V5: Jitter metric present in response
6. [ ] V6: Profiles produce different bandwidths
7. [ ] BF1: 100KB payload rejected with 413
8. [ ] BF2: Duplicate times rejected with clear error
9. [ ] BF4: Double stop returns 200 (not 500)

### Should Pass

1. [ ] BF3: Rate limit of 60/minute enforced on metrics
2. [ ] BF5: Session cleanup constants documented

### Documentation

1. [ ] Video testing limitations documented in this SOW
2. [ ] API response structure updated if metrics added

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial specification |
