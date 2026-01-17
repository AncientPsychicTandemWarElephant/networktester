# SOW-037: Comprehensive Load Test Validation Suite

## Overview

**Status**: NOT STARTED
**Priority**: HIGH
**Estimated Duration**: ~15 minutes test execution
**Prerequisites**: SOW-036 (Event-Chunked Implementation) COMPLETE
**Hardware**: Single port (port1/eth3) connected to Agent

## Objective

Exhaustively validate all load test functionality including:
- Event-chunked execution
- State machine transitions
- Progress tracking
- Error handling
- Traffic profile bandwidth limiting
- Edge cases
- API response format compliance

---

## Test Categories

| Category | Tests | Description |
|----------|-------|-------------|
| A | State Machine | Segment state transitions |
| B | Progress Tracking | Real-time metrics updates |
| C | Early Stop | Graceful termination handling |
| D | Concurrent Rejection | Session conflict handling |
| E | Traffic Profiles | All 7 traffic types |
| F | Complex Timelines | Multi-event execution |
| G | Edge Cases | Boundary conditions |
| H | API Compliance | Response format validation |

---

## Category A: State Machine Tests

### A1: Full State Transition Flow

**Objective**: Verify segments transition through all expected states

**Test**:
```bash
# Start 3-segment test (5s each = 15s total)
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 15,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Phase1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 5, "name": "Phase2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "Phase3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }'
```

**Verification Points**:
| Time | Segment 0 | Segment 1 | Segment 2 |
|------|-----------|-----------|-----------|
| t=0s | pending | pending | pending |
| t=1s | testing | pending | pending |
| t=6s | populated | testing | pending |
| t=11s | populated | populated | testing |
| t=16s | populated | populated | populated |

**Pass Criteria**:
- [ ] All segments start as `pending`
- [ ] Only one segment is `testing` at a time
- [ ] Completed segments become `populated`
- [ ] Final status is `completed`

---

### A2: Initial State Verification

**Objective**: Verify initial results structure is correct

**Test**:
```bash
# Start test and immediately poll
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 30,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 15, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Immediately poll (within 500ms)
sleep 0.5
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics
```

**Pass Criteria**:
- [ ] `status` = "running"
- [ ] `test_method` = "event-chunked"
- [ ] `segments` array has 2 elements
- [ ] `segments[0].state` = "testing" (already started)
- [ ] `segments[1].state` = "pending"
- [ ] `current_segment.index` = 0
- [ ] `current_segment.state` = "testing"

---

## Category B: Progress Tracking Tests

### B1: Current Segment Updates

**Objective**: Verify `current_segment` updates as test progresses

**Test**:
```bash
# Start 40s test with 2 segments (20s each)
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 40,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "FirstHalf", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 20, "name": "SecondHalf", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Poll every 5 seconds
for i in 1 2 3 4 5 6 7 8; do
  sleep 5
  echo "=== t=$((i*5))s ==="
  curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
    jq '{current_index: .current_segment.index, current_name: .current_segment.event_name, elapsed: .elapsed_seconds}'
done
```

**Pass Criteria**:
- [ ] t=5s: current_segment.index = 0, event_name = "FirstHalf"
- [ ] t=10s: current_segment.index = 0
- [ ] t=15s: current_segment.index = 0
- [ ] t=25s: current_segment.index = 1, event_name = "SecondHalf"
- [ ] t=30s: current_segment.index = 1
- [ ] t=35s: current_segment.index = 1
- [ ] t=45s: status = "completed", current_segment = null

---

### B2: Elapsed Seconds Accuracy

**Objective**: Verify elapsed_seconds increments correctly

**Test**:
```bash
# Start 20s test
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 20,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Poll every 2 seconds, record elapsed
for i in 1 2 3 4 5 6 7 8 9 10; do
  sleep 2
  ELAPSED=$(curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.elapsed_seconds')
  echo "Poll $i (t=$((i*2))s): elapsed=$ELAPSED"
done
```

**Pass Criteria**:
- [ ] elapsed_seconds increases monotonically
- [ ] elapsed_seconds roughly matches wall clock time (within 1s tolerance)
- [ ] Final elapsed_seconds >= duration_seconds

---

### B3: Segments Array Real-time Updates

**Objective**: Verify segments array updates as each segment completes

**Test**:
```bash
# Start 3-segment test
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 18,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 6, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 12, "name": "Seg3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Check after each segment should complete
sleep 7
echo "=== After Seg1 (t=7s) ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.segments[] | {index, state, throughput: .channels[0].throughputMbps?}'

sleep 6
echo "=== After Seg2 (t=13s) ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.segments[] | {index, state, throughput: .channels[0].throughputMbps?}'

sleep 6
echo "=== After Seg3 (t=19s) ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.segments[] | {index, state, throughput: .channels[0].throughputMbps?}'
```

**Pass Criteria**:
- [ ] After t=7s: Seg0 has `state=populated` with throughput > 0
- [ ] After t=13s: Seg0 and Seg1 have `state=populated`
- [ ] After t=19s: All 3 segments have `state=populated`
- [ ] Each populated segment has `channels` array with results

---

## Category C: Early Stop Tests

### C1: Stop Mid-Segment

**Objective**: Verify stopping during a segment marks remaining as skipped

**Test**:
```bash
# Start 45s test with 3 segments (15s each)
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 45,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Phase1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 15, "name": "Phase2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 30, "name": "Phase3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

echo "Started: $SESSION_ID"

# Wait until Phase2 is running (t=20s)
sleep 20

# Stop the test
echo "=== Stopping test at t=20s ==="
curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION_ID/stop

# Check final state
sleep 1
echo "=== Final State ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.segments[] | {index, event_name, state}'
```

**Pass Criteria**:
- [ ] Segment 0 (Phase1): state = "populated" (completed before stop)
- [ ] Segment 1 (Phase2): state = "populated" OR "testing" (was running)
- [ ] Segment 2 (Phase3): state = "skipped" (never started)
- [ ] Overall status = "stopped"

---

### C2: Stop Before First Segment Completes

**Objective**: Verify stopping very early

**Test**:
```bash
# Start 30s test
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 30,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 15, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Stop after only 3 seconds
sleep 3
curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION_ID/stop

# Check state
sleep 1
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.segments[] | {index, state}'
```

**Pass Criteria**:
- [ ] Segment 0: state = "testing" OR "skipped" (was interrupted)
- [ ] Segment 1: state = "skipped"
- [ ] No crash or error

---

## Category D: Concurrent Rejection Tests

### D1: Reject Second Test While Running

**Objective**: Verify 409 Conflict when test already running

**Test**:
```bash
# Start first test (20s)
FIRST=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 20,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Running", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }')

echo "First test: $FIRST"
sleep 2

# Try to start second test - should fail
echo "=== Attempting second test ==="
SECOND=$(curl -s -w "\nHTTP_CODE:%{http_code}" -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Blocked", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }')

echo "Second test response: $SECOND"

# Verify first test still running
sleep 2
FIRST_ID=$(echo $FIRST | jq -r '.session_id')
curl -s http://localhost:3001/api/v1/load-test/$FIRST_ID/metrics | jq '{status, elapsed_seconds}'

# Clean up - stop first test
curl -s -X POST http://localhost:3001/api/v1/load-test/$FIRST_ID/stop > /dev/null
```

**Pass Criteria**:
- [ ] Second test returns HTTP 409 Conflict
- [ ] Error message indicates test already running
- [ ] First test continues unaffected
- [ ] First test can be stopped normally

---

### D2: Start After Previous Completes

**Objective**: Verify can start new test after previous completes

**Test**:
```bash
# Start and complete a short test
FIRST_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Quick", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

echo "First test: $FIRST_ID"
sleep 8

# Verify first completed
FIRST_STATUS=$(curl -s http://localhost:3001/api/v1/load-test/$FIRST_ID/metrics | jq -r '.status')
echo "First test status: $FIRST_STATUS"

# Start second test - should succeed
SECOND=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Second", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }')

echo "Second test: $SECOND"

# Clean up
SECOND_ID=$(echo $SECOND | jq -r '.session_id')
sleep 8
curl -s http://localhost:3001/api/v1/load-test/$SECOND_ID/metrics | jq '{status}'
```

**Pass Criteria**:
- [ ] First test completes with status = "completed"
- [ ] Second test starts successfully (returns session_id)
- [ ] Second test completes normally

---

## Category E: Traffic Profile Tests

### E1: Video HD Profile (25 Mbps)

**Objective**: Verify video-hd uses UDP at 25 Mbps

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 8,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "VideoHD", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-hd"}]}
    ]
  }' | jq -r '.session_id')

sleep 10
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {event_name, trafficType: .channels[0].trafficType, throughput: .channels[0].throughputMbps}'
```

**Pass Criteria**:
- [ ] trafficType = "video-hd"
- [ ] throughputMbps ~= 25 (within 20-30 range)
- [ ] Protocol used = UDP

---

### E2: Video 4K60 Profile (100 Mbps)

**Objective**: Verify video-4k60 uses UDP at 100 Mbps

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 8,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Video4K60", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k60"}]}
    ]
  }' | jq -r '.session_id')

sleep 10
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {event_name, trafficType: .channels[0].trafficType, throughput: .channels[0].throughputMbps}'
```

**Pass Criteria**:
- [ ] trafficType = "video-4k60"
- [ ] throughputMbps ~= 100 (within 90-110 range)

---

### E3: LiDAR VLP-16 Profile (100 Mbps)

**Objective**: Verify lidar-vlp16 uses UDP at 100 Mbps

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 8,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "LidarVLP16", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}
    ]
  }' | jq -r '.session_id')

sleep 10
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {event_name, trafficType: .channels[0].trafficType, throughput: .channels[0].throughputMbps}'
```

**Pass Criteria**:
- [ ] trafficType = "lidar-vlp16"
- [ ] throughputMbps ~= 100 (within 90-110 range)

---

### E4: LiDAR OS1 Profile (200 Mbps)

**Objective**: Verify lidar-os1 uses UDP at 200 Mbps

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 8,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "LidarOS1", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-os1"}]}
    ]
  }' | jq -r '.session_id')

sleep 10
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {event_name, trafficType: .channels[0].trafficType, throughput: .channels[0].throughputMbps}'
```

**Pass Criteria**:
- [ ] trafficType = "lidar-os1"
- [ ] throughputMbps ~= 200 (within 180-220 range)

---

### E5: All Profiles Sequential Test

**Objective**: Test all traffic profiles in one test with switching

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 42,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "BulkTCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 6, "name": "BulkUDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]},
      {"time": 12, "name": "VideoHD", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-hd"}]},
      {"time": 18, "name": "Video4K30", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]},
      {"time": 24, "name": "Video4K60", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k60"}]},
      {"time": 30, "name": "LidarVLP16", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]},
      {"time": 36, "name": "LidarOS1", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-os1"}]}
    ]
  }' | jq -r '.session_id')

echo "Started all-profiles test: $SESSION_ID"
echo "Waiting 50 seconds..."
sleep 50

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[] | {name: .event_name, type: .channels[0].trafficType, throughput: .channels[0].throughputMbps, state}'
```

**Pass Criteria**:
| Segment | Traffic Type | Expected Throughput |
|---------|--------------|---------------------|
| BulkTCP | bulk-tcp | ~940 Mbps |
| BulkUDP | bulk-udp | ~957 Mbps |
| VideoHD | video-hd | ~25 Mbps |
| Video4K30 | video-4k30 | ~50 Mbps |
| Video4K60 | video-4k60 | ~100 Mbps |
| LidarVLP16 | lidar-vlp16 | ~100 Mbps |
| LidarOS1 | lidar-os1 | ~200 Mbps |

- [ ] All 7 segments complete with state = "populated"
- [ ] Each segment reports correct trafficType
- [ ] Each segment throughput within expected range

---

## Category F: Complex Timeline Tests

### F1: Many Short Segments

**Objective**: Test with 6 short segments (3s each)

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 18,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 3, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 6, "name": "Seg3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 9, "name": "Seg4", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 12, "name": "Seg5", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 15, "name": "Seg6", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

echo "Started 6-segment test: $SESSION_ID"
sleep 22

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '{status, segment_count: (.segments | length), populated: [.segments[] | select(.state=="populated")] | length}'
```

**Pass Criteria**:
- [ ] 6 segments created
- [ ] All 6 segments reach "populated" state
- [ ] Each segment has throughput > 0
- [ ] Test completes without errors

---

### F2: Uneven Segment Durations

**Objective**: Test segments with varying durations

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 25,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Short2s", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 2, "name": "Medium8s", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "Long15s", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

echo "Started uneven-duration test: $SESSION_ID"
sleep 28

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[] | {name: .event_name, start: .start_time, end: .end_time, duration: (.end_time - .start_time), state}'
```

**Pass Criteria**:
- [ ] Segment 0: duration = 2s (0-2)
- [ ] Segment 1: duration = 8s (2-10)
- [ ] Segment 2: duration = 15s (10-25)
- [ ] All segments complete successfully

---

### F3: Unsorted Events (Backend Should Sort)

**Objective**: Verify backend sorts events by time

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 15,
    "test_method": "event-chunked",
    "events": [
      {"time": 10, "name": "Third", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 0, "name": "First", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 5, "name": "Second", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 18

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[] | {index, name: .event_name, start: .start_time}'
```

**Pass Criteria**:
- [ ] Segment 0: "First" at start_time=0
- [ ] Segment 1: "Second" at start_time=5
- [ ] Segment 2: "Third" at start_time=10
- [ ] Events sorted correctly regardless of input order

---

## Category G: Edge Case Tests

### G1: Minimum Duration Segment (2 seconds)

**Objective**: Test very short segment still captures data

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 4,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "TwoSec", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 2, "name": "TwoSecMore", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 6

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[] | {name: .event_name, duration: (.end_time - .start_time), throughput: .channels[0].throughputMbps, state}'
```

**Pass Criteria**:
- [ ] Both 2-second segments complete
- [ ] Both have throughput > 0 (iperf3 can measure in 2s)
- [ ] State = "populated" for both

---

### G2: Single Event at Time Zero

**Objective**: Test simplest event-chunked case

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "OnlyEvent", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq '.'
```

**Pass Criteria**:
- [ ] Single segment created (0-6s)
- [ ] event_name = "OnlyEvent"
- [ ] Segment completes with state = "populated"
- [ ] Throughput > 900 Mbps (bulk-tcp)

---

### G3: Traffic Type "off" (Skip Channel)

**Objective**: Verify "off" traffic type skips the channel

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "OffTest", "channelConfigs": [{"channel": "CH 1", "trafficType": "off"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {name: .event_name, state, channels, aggregate}'
```

**Pass Criteria**:
- [ ] Segment completes (state = "populated")
- [ ] channels array is empty (no active ports)
- [ ] aggregate throughput = 0
- [ ] No errors or crashes

---

### G4: Invalid/Unknown Traffic Type (Should Default)

**Objective**: Verify unknown traffic type defaults gracefully

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "InvalidType", "channelConfigs": [{"channel": "CH 1", "trafficType": "unknown-type-xyz"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {name: .event_name, state, trafficType: .channels[0].trafficType, throughput: .channels[0].throughputMbps}'
```

**Pass Criteria**:
- [ ] Test does not crash
- [ ] Defaults to bulk-tcp (fallback profile)
- [ ] Segment completes with throughput > 0

---

### G5: Channel Name Formats

**Objective**: Verify various channel name formats are parsed

**Test**:
```bash
# Test different channel name formats in sequence
for FORMAT in "CH 1" "ch1" "CH1" "ch 1"; do
  echo "=== Testing format: '$FORMAT' ==="
  SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
    -H "Content-Type: application/json" \
    -d "{
      \"ports\": [\"port1\"],
      \"duration_seconds\": 5,
      \"test_method\": \"event-chunked\",
      \"events\": [
        {\"time\": 0, \"name\": \"Test\", \"channelConfigs\": [{\"channel\": \"$FORMAT\", \"trafficType\": \"bulk-tcp\"}]}
      ]
    }" | jq -r '.session_id')

  sleep 7
  RESULT=$(curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | jq -r '.segments[0].channels[0].throughputMbps // "FAILED"')
  echo "Result: $RESULT Mbps"
  echo ""
done
```

**Pass Criteria**:
- [ ] "CH 1" → works, throughput > 0
- [ ] "ch1" → works, throughput > 0
- [ ] "CH1" → works, throughput > 0
- [ ] "ch 1" → works, throughput > 0

---

## Category H: API Compliance Tests

### H1: Response Field Completeness

**Objective**: Verify all required fields present in response

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

echo "=== Checking all required fields ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '{
    has_session_id: has("session_id"),
    has_status: has("status"),
    has_test_method: has("test_method"),
    has_elapsed_seconds: has("elapsed_seconds"),
    has_total_seconds: has("total_seconds"),
    has_current_segment: has("current_segment"),
    has_segments: has("segments"),
    test_method_value: .test_method,
    status_value: .status
  }'
```

**Pass Criteria**:
- [ ] has_session_id = true
- [ ] has_status = true
- [ ] has_test_method = true
- [ ] has_elapsed_seconds = true
- [ ] has_total_seconds = true
- [ ] has_current_segment = true
- [ ] has_segments = true
- [ ] test_method_value = "event-chunked"

---

### H2: Segment Object Structure

**Objective**: Verify segment objects have all required fields

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

echo "=== Checking segment structure ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0] | {
    has_index: has("index"),
    has_event_name: has("event_name"),
    has_start_time: has("start_time"),
    has_end_time: has("end_time"),
    has_state: has("state"),
    has_channels: has("channels"),
    has_aggregate: has("aggregate")
  }'
```

**Pass Criteria**:
- [ ] All segment fields present
- [ ] index is integer
- [ ] event_name is string
- [ ] start_time/end_time are integers
- [ ] state is valid enum value
- [ ] channels is array
- [ ] aggregate is object

---

### H3: Channel Object Structure

**Objective**: Verify channel result objects have all required fields

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

echo "=== Checking channel structure ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0].channels[0] | {
    has_port: has("port"),
    has_trafficType: has("trafficType"),
    has_throughputMbps: has("throughputMbps"),
    has_status: has("status"),
    port_value: .port,
    trafficType_value: .trafficType,
    status_value: .status
  }'
```

**Pass Criteria**:
- [ ] has_port = true, port = "port1"
- [ ] has_trafficType = true
- [ ] has_throughputMbps = true, is number
- [ ] has_status = true, value in ["healthy", "degraded", "failed"]

---

### H4: Aggregate Object Structure

**Objective**: Verify aggregate calculations are present and correct

**Test**:
```bash
SESSION_ID=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 6,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 8

echo "=== Checking aggregate structure ==="
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
  jq '.segments[0].aggregate | {
    has_throughput_mbps: has("throughput_mbps"),
    has_theoretical_max: has("theoretical_max_mbps"),
    has_efficiency: has("efficiency_percent"),
    throughput: .throughput_mbps,
    max: .theoretical_max_mbps,
    efficiency: .efficiency_percent
  }'
```

**Pass Criteria**:
- [ ] throughput_mbps is number > 0
- [ ] theoretical_max_mbps = 1000 (single port)
- [ ] efficiency_percent = throughput_mbps / 10 (roughly)
- [ ] All values are rounded to 2 decimal places

---

## Automated Test Script

**File**: `scripts/test-load-validation.sh`

```bash
#!/bin/bash
# SOW-037: Comprehensive Load Test Validation
# Usage: ./scripts/test-load-validation.sh

API_BASE="http://localhost:3001/api/v1"
PASS=0
FAIL=0
SKIP=0

log() { echo "[$(date +%H:%M:%S)] $1"; }
pass() { ((PASS++)); log "PASS: $1"; }
fail() { ((FAIL++)); log "FAIL: $1"; }
skip() { ((SKIP++)); log "SKIP: $1"; }

wait_for_completion() {
  local session_id=$1
  local timeout=$2
  local elapsed=0
  while [ $elapsed -lt $timeout ]; do
    STATUS=$(curl -s "$API_BASE/load-test/$session_id/metrics" | jq -r '.status')
    if [ "$STATUS" = "completed" ] || [ "$STATUS" = "stopped" ] || [ "$STATUS" = "failed" ]; then
      return 0
    fi
    sleep 1
    ((elapsed++))
  done
  return 1
}

echo "========================================"
echo "SOW-037: Load Test Validation Suite"
echo "========================================"
echo ""

# E1: Video HD Profile
log "E1: Video HD Profile (25 Mbps)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":6,"test_method":"event-chunked","events":[{"time":0,"name":"VideoHD","channelConfigs":[{"channel":"CH 1","trafficType":"video-hd"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 10
THROUGHPUT=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels[0].throughputMbps')
if (( $(echo "$THROUGHPUT > 20 && $THROUGHPUT < 30" | bc -l) )); then
  pass "E1: video-hd = $THROUGHPUT Mbps"
else
  fail "E1: video-hd = $THROUGHPUT Mbps (expected ~25)"
fi

# E2: Video 4K60 Profile
log "E2: Video 4K60 Profile (100 Mbps)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":6,"test_method":"event-chunked","events":[{"time":0,"name":"Video4K60","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k60"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 10
THROUGHPUT=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels[0].throughputMbps')
if (( $(echo "$THROUGHPUT > 90 && $THROUGHPUT < 110" | bc -l) )); then
  pass "E2: video-4k60 = $THROUGHPUT Mbps"
else
  fail "E2: video-4k60 = $THROUGHPUT Mbps (expected ~100)"
fi

# E3: LiDAR VLP-16
log "E3: LiDAR VLP-16 Profile (100 Mbps)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":6,"test_method":"event-chunked","events":[{"time":0,"name":"LidarVLP16","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 10
THROUGHPUT=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels[0].throughputMbps')
if (( $(echo "$THROUGHPUT > 90 && $THROUGHPUT < 110" | bc -l) )); then
  pass "E3: lidar-vlp16 = $THROUGHPUT Mbps"
else
  fail "E3: lidar-vlp16 = $THROUGHPUT Mbps (expected ~100)"
fi

# E4: LiDAR OS1
log "E4: LiDAR OS1 Profile (200 Mbps)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":6,"test_method":"event-chunked","events":[{"time":0,"name":"LidarOS1","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-os1"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 10
THROUGHPUT=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels[0].throughputMbps')
if (( $(echo "$THROUGHPUT > 180 && $THROUGHPUT < 220" | bc -l) )); then
  pass "E4: lidar-os1 = $THROUGHPUT Mbps"
else
  fail "E4: lidar-os1 = $THROUGHPUT Mbps (expected ~200)"
fi

# G1: Minimum Duration Segment
log "G1: Minimum Duration Segment (2s)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":4,"test_method":"event-chunked","events":[{"time":0,"name":"Short","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":2,"name":"Short2","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 8
POPULATED=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '[.segments[] | select(.state=="populated")] | length')
if [ "$POPULATED" = "2" ]; then
  pass "G1: Both 2s segments completed"
else
  fail "G1: Only $POPULATED/2 segments completed"
fi

# G3: Traffic Type "off"
log "G3: Traffic Type 'off' (skip channel)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"OffTest","channelConfigs":[{"channel":"CH 1","trafficType":"off"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 8
STATE=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq -r '.segments[0].state')
CHANNELS=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels | length')
if [ "$STATE" = "populated" ] && [ "$CHANNELS" = "0" ]; then
  pass "G3: 'off' skipped channel correctly"
else
  fail "G3: state=$STATE channels=$CHANNELS"
fi

# D1: Concurrent Rejection
log "D1: Concurrent Test Rejection"
FIRST=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":15,"test_method":"event-chunked","events":[{"time":0,"name":"First","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}' | jq -r '.session_id')
sleep 1
HTTP_CODE=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"Second","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
curl -s -X POST "$API_BASE/load-test/$FIRST/stop" > /dev/null
if [ "$HTTP_CODE" = "409" ]; then
  pass "D1: Concurrent test rejected (409)"
else
  fail "D1: Expected 409, got $HTTP_CODE"
fi

# F3: Unsorted Events
log "F3: Unsorted Events (backend sorts)"
SESSION=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":9,"test_method":"event-chunked","events":[{"time":6,"name":"Third","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":0,"name":"First","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":3,"name":"Second","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}' | jq -r '.session_id')
wait_for_completion $SESSION 12
FIRST_NAME=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq -r '.segments[0].event_name')
if [ "$FIRST_NAME" = "First" ]; then
  pass "F3: Events sorted correctly"
else
  fail "F3: First segment is '$FIRST_NAME' (expected 'First')"
fi

echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
echo "========================================"

exit $FAIL
```

---

## Acceptance Criteria

### All Tests Pass When:

**Category A (State Machine)**:
- [ ] A1: Full state transition verified
- [ ] A2: Initial state correct

**Category B (Progress Tracking)**:
- [ ] B1: current_segment updates
- [ ] B2: elapsed_seconds accurate
- [ ] B3: segments array updates in real-time

**Category C (Early Stop)**:
- [ ] C1: Stop mid-segment marks remaining as skipped
- [ ] C2: Very early stop handled

**Category D (Concurrent)**:
- [ ] D1: Second test rejected with 409
- [ ] D2: Can start after previous completes

**Category E (Traffic Profiles)**:
- [ ] E1: video-hd ~25 Mbps
- [ ] E2: video-4k60 ~100 Mbps
- [ ] E3: lidar-vlp16 ~100 Mbps
- [ ] E4: lidar-os1 ~200 Mbps
- [ ] E5: All profiles sequential test

**Category F (Complex Timelines)**:
- [ ] F1: 6 short segments complete
- [ ] F2: Uneven durations handled
- [ ] F3: Unsorted events sorted by backend

**Category G (Edge Cases)**:
- [ ] G1: 2-second segments work
- [ ] G2: Single event works
- [ ] G3: "off" traffic type skips channel
- [ ] G4: Unknown traffic type defaults gracefully
- [ ] G5: All channel name formats work

**Category H (API Compliance)**:
- [ ] H1: All response fields present
- [ ] H2: Segment structure correct
- [ ] H3: Channel structure correct
- [ ] H4: Aggregate calculations correct

---

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial comprehensive test suite |
