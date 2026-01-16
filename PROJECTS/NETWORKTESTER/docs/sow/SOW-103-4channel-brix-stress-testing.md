# SOW-103: 4-Channel Brix Comprehensive Stress Testing

## Overview

This specification defines a comprehensive stress testing plan for validating the Network Tester against a 4-channel Brix device. Tests cover all traffic types, multi-channel scenarios, bidirectional traffic, long-duration stability, and report generation validation.

## Test Environment

### Hardware Configuration
```
┌─────────────────────────────────────────────────────────────┐
│  CONTROLLER (RPI4)                     BRIX (4-Port DUT)    │
│  10.0.0.40                                                  │
│                                                             │
│  CH 1 (eth4) ─────────────────────────── Port 1            │
│  CH 2 (eth1) ─────────────────────────── Port 2            │
│  CH 3 (eth2) ─────────────────────────── Port 3            │
│  CH 4 (eth3) ─────────────────────────── Port 4            │
│                                                             │
│  AGENT (RPI5)                                               │
│  10.42.0.51 ──────────────────────────── (via tether)      │
└─────────────────────────────────────────────────────────────┘
```

### Channel IP Mapping
| Channel | Interface | IP Address | Purpose |
|---------|-----------|------------|---------|
| CH 1 | eth4 | 10.42.0.50 | Primary test channel (Agent tether) |
| CH 2 | eth1 | 10.42.0.52 | USB-ETH adapter to Brix |
| CH 3 | eth2 | 10.42.0.53 | USB-ETH adapter to Brix |
| CH 4 | eth3 | 10.42.0.54 | USB-ETH adapter to Brix |

### Agent Configuration
- IP: 10.42.0.51
- iperf3 server ports: 5201-5210
- Video validation ports: 5230-5239
- RS485 responder ports: 5220-5229
- Lidar validation ports: 5230-5239

---

## Part 1: Traffic Profile Tests

### Test Category A: Bulk TCP Throughput

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| A1 | CH 1 only | 30s | bulk-tcp | ≥900 Mbps throughput |
| A2 | CH 1+2 | 30s | bulk-tcp | ≥900 Mbps per channel |
| A3 | CH 1+2+3 | 30s | bulk-tcp | ≥800 Mbps per channel |
| A4 | All 4 channels | 60s | bulk-tcp | ≥700 Mbps per channel |
| A5 | All 4 channels | 300s | bulk-tcp | Sustained ≥700 Mbps, no failures |

### Test Category B: Bulk UDP Throughput

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| B1 | CH 1 only | 30s | bulk-udp | ≥950 Mbps, <0.1% loss |
| B2 | CH 1+2 | 30s | bulk-udp | ≥900 Mbps per channel, <0.5% loss |
| B3 | All 4 channels | 60s | bulk-udp | ≥700 Mbps per channel, <1% loss |
| B4 | All 4 channels | 300s | bulk-udp | Sustained ≥700 Mbps, <1% loss |

### Test Category C: Bidirectional Traffic

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| C1 | CH 1 | 30s | bulk-tcp-bidir | ≥450 Mbps each direction |
| C2 | CH 1+2 | 60s | bulk-tcp-bidir | ≥400 Mbps each direction per channel |
| C3 | All 4 channels | 60s | bulk-tcp-bidir | ≥350 Mbps each direction per channel |
| C4 | CH 1 | 30s | bulk-udp-bidir | ≥450 Mbps each direction, <0.5% loss |
| C5 | All 4 channels | 120s | bulk-udp-bidir | ≥350 Mbps each direction, <1% loss |

---

## Part 2: Video Traffic Tests

### Test Category D: Video Stream Profiles

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| D1 | CH 1 | 60s | video-720p30 | 4 Mbps ±10%, <0.1% loss |
| D2 | CH 1 | 60s | video-1080p30 | 8 Mbps ±10%, <0.1% loss |
| D3 | CH 1 | 60s | video-1080p60 | 15 Mbps ±10%, <0.1% loss |
| D4 | CH 1 | 60s | video-4k30 | 25 Mbps ±10%, <0.1% loss |
| D5 | CH 1 | 60s | video-4k60 | 40 Mbps ±10%, <0.1% loss |

### Test Category E: Multi-Channel Video

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| E1 | CH 1+2 | 60s | video-1080p30 each | 8 Mbps each, <0.1% loss |
| E2 | All 4 channels | 60s | video-1080p30 each | 8 Mbps each, <0.5% loss |
| E3 | All 4 channels | 120s | video-4k30 each | 25 Mbps each, <0.5% loss |
| E4 | CH 1: video-4k60, CH 2-4: video-1080p30 | 120s | Mixed | All within spec |

---

## Part 3: Lidar Traffic Tests

### Test Category F: Lidar Profiles

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| F1 | CH 1 | 60s | lidar-vlp16 | 7 Mbps, <0.5% packet loss |
| F2 | CH 1 | 60s | lidar-vlp32 | 14 Mbps, <0.5% packet loss |
| F3 | CH 1 | 60s | lidar-os1-64 | 40 Mbps, <1% packet loss |
| F4 | CH 1 | 60s | lidar-mid360 | 25 Mbps, <1.5% packet loss |
| F5 | All 4 channels | 120s | lidar-mid360 each | 25 Mbps each, <2% packet loss |

---

## Part 4: RS485 Serial Traffic Tests

### Test Category G: RS485 Profiles

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| G1 | CH 1 | 30s | rs485-slow | 9600 baud, <10ms RTT |
| G2 | CH 1 | 30s | rs485-standard | 115200 baud, <5ms RTT |
| G3 | CH 1 | 30s | rs485-fast | 921600 baud, <2ms RTT |
| G4 | All 4 channels | 60s | rs485-standard each | 115200 baud each, <5ms RTT |

---

## Part 5: Mixed Traffic Scenarios

### Test Category H: Real-World Mixed Traffic

These tests simulate real robotics workloads with multiple traffic types simultaneously.

| Test | Description | Duration | Channel Configuration |
|------|-------------|----------|----------------------|
| H1 | Robot base config | 120s | CH 1: lidar-mid360, CH 2: video-1080p30, CH 3: rs485-standard, CH 4: bulk-tcp |
| H2 | Multi-camera | 120s | CH 1: video-4k30, CH 2: video-1080p30, CH 3: video-1080p30, CH 4: video-720p30 |
| H3 | Heavy sensor load | 120s | CH 1: lidar-mid360, CH 2: lidar-vlp16, CH 3: video-4k30, CH 4: bulk-tcp |
| H4 | Control priority | 120s | CH 1: rs485-fast, CH 2: rs485-fast, CH 3: video-1080p30, CH 4: bulk-tcp |
| H5 | Maximum load | 180s | CH 1: bulk-tcp, CH 2: bulk-tcp, CH 3: bulk-tcp, CH 4: bulk-tcp |

### Test Category I: Timeline Event Testing

Multi-event scenarios to test profile switching.

| Test | Events | Total Duration | Description |
|------|--------|----------------|-------------|
| I1 | 3 events | 60s | 0s: bulk-tcp, 20s: video-4k30, 40s: lidar-mid360 |
| I2 | 5 events | 120s | Sweep through all video profiles |
| I3 | 10 events | 180s | Alternating load/idle cycles |
| I4 | 20 events | 300s | Maximum events, 15s each segment |

---

## Part 6: Stability & Endurance Tests

### Test Category J: Long Duration Tests

| Test | Channels | Duration | Traffic Type | Pass Criteria |
|------|----------|----------|--------------|---------------|
| J1 | CH 1 | 600s (10 min) | bulk-tcp | No throughput degradation >10% |
| J2 | All 4 channels | 600s (10 min) | bulk-tcp | Sustained ≥700 Mbps, no failures |
| J3 | All 4 channels | 1800s (30 min) | video-1080p30 | All streams stable, <0.5% loss |
| J4 | CH 1 | 3600s (1 hour) | lidar-mid360 | No packet loss degradation |

### Test Category K: Stress Recovery Tests

| Test | Description | Pass Criteria |
|------|-------------|---------------|
| K1 | Start/stop 10 times rapidly | All sessions start/stop cleanly |
| K2 | Run test, disconnect cable, reconnect | Graceful failure, clean recovery |
| K3 | Run max bandwidth then switch to idle | Clean transition, no hung processes |
| K4 | 50 rapid metrics polling requests | All responses valid |

---

## Part 7: Report Generation Validation

### Test Category L: Results & Export

| Test | Description | Validation |
|------|-------------|------------|
| L1 | Single channel test export | JSON contains all required fields |
| L2 | Multi-channel test export | Per-channel metrics present |
| L3 | Event-chunked test export | Segment data complete |
| L4 | Failed test export | Failure reason captured |
| L5 | 10 tests, export history | All 10 tests in export |

### Required Report Fields

```json
{
  "session_id": "string",
  "test_type": "load-test",
  "start_time": "ISO8601",
  "end_time": "ISO8601",
  "duration_seconds": "number",
  "test_method": "continuous|event-chunked",
  "channels": [{
    "name": "CH 1",
    "traffic_type": "bulk-tcp",
    "status": "ok|warning|failed",
    "metrics": {
      "throughput_mbps": "number",
      "packet_loss_percent": "number",
      "latency_ms": "number",
      "jitter_ms": "number",
      "retransmits": "number"
    }
  }],
  "events": [{
    "time": "number",
    "name": "string",
    "channel_configs": []
  }],
  "segments": [{
    "start_time": "number",
    "end_time": "number",
    "metrics": {}
  }],
  "result": "pass|fail",
  "failure_reason": "string|null"
}
```

---

## Part 8: Test Execution Script

### Script: `scripts/test-brix-stress.sh`

```bash
#!/bin/bash
# SOW-103: 4-Channel Brix Comprehensive Stress Testing
# Usage: ./scripts/test-brix-stress.sh [category] [test_id]
#   Examples:
#     ./scripts/test-brix-stress.sh           # Run all tests
#     ./scripts/test-brix-stress.sh A         # Run category A only
#     ./scripts/test-brix-stress.sh A A1      # Run test A1 only

API="http://localhost:3001/api/v1"
RESULTS_DIR="docs/stress-test-results"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
REPORT_FILE="$RESULTS_DIR/brix-stress-$TIMESTAMP.json"

# Test results tracking
declare -A RESULTS
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Helper function to run a load test
run_load_test() {
    local test_id=$1
    local duration=$2
    local channels=$3  # JSON array
    local events=$4    # JSON array
    local method=${5:-"continuous"}

    echo "Running test $test_id..."

    local response=$(curl -s -X POST "$API/load-test/start" \
        -H "Content-Type: application/json" \
        -d "{
            \"ports\": $channels,
            \"duration_seconds\": $duration,
            \"test_method\": \"$method\",
            \"events\": $events
        }")

    local session_id=$(echo "$response" | jq -r '.session_id')

    if [ "$session_id" == "null" ]; then
        echo "  FAILED: Could not start test"
        return 1
    fi

    # Wait for test to complete
    sleep $((duration + 5))

    # Get final metrics
    local metrics=$(curl -s "$API/load-test/$session_id/metrics")
    echo "$metrics" | jq '.'

    return 0
}

# Category A: Bulk TCP Tests
run_category_A() {
    echo "=== Category A: Bulk TCP Throughput Tests ==="

    # A1: Single channel
    run_load_test "A1" 30 '["port1"]' '[{"time":0,"name":"TCP-Single","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]' "event-chunked"

    # A2: Two channels
    run_load_test "A2" 30 '["port1","port2"]' '[{"time":0,"name":"TCP-Dual","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"}]}]' "event-chunked"

    # A3: Three channels
    run_load_test "A3" 30 '["port1","port2","port3"]' '[{"time":0,"name":"TCP-Triple","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"}]}]' "event-chunked"

    # A4: All four channels - 60s
    run_load_test "A4" 60 '["port1","port2","port3","port4"]' '[{"time":0,"name":"TCP-Quad","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"},{"channel":"CH 4","trafficType":"bulk-tcp"}]}]' "event-chunked"

    # A5: All four channels - 5 minutes sustained
    run_load_test "A5" 300 '["port1","port2","port3","port4"]' '[{"time":0,"name":"TCP-Sustained","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"},{"channel":"CH 4","trafficType":"bulk-tcp"}]}]' "event-chunked"
}

# Additional categories would follow same pattern...

echo "SOW-103: 4-Channel Brix Stress Testing"
echo "======================================"
echo "Started at: $(date)"
echo ""

mkdir -p "$RESULTS_DIR"

case "${1:-all}" in
    A) run_category_A ;;
    B) run_category_B ;;
    C) run_category_C ;;
    D) run_category_D ;;
    E) run_category_E ;;
    F) run_category_F ;;
    G) run_category_G ;;
    H) run_category_H ;;
    I) run_category_I ;;
    J) run_category_J ;;
    K) run_category_K ;;
    L) run_category_L ;;
    all)
        run_category_A
        run_category_B
        run_category_C
        run_category_D
        run_category_E
        run_category_F
        run_category_G
        run_category_H
        run_category_I
        run_category_J
        run_category_K
        run_category_L
        ;;
esac

echo ""
echo "======================================"
echo "Completed at: $(date)"
echo "Results saved to: $REPORT_FILE"
```

---

## Acceptance Criteria

### Must Pass (Core Functionality)
- [ ] A1-A4: Bulk TCP single/multi-channel tests
- [ ] B1-B3: Bulk UDP tests with acceptable loss
- [ ] C1-C3: Bidirectional TCP tests
- [ ] D1-D5: All video profiles at correct bitrates
- [ ] F1-F4: All lidar profiles with acceptable loss
- [ ] H1-H3: Mixed traffic scenarios complete successfully
- [ ] L1-L5: Report generation produces valid JSON

### Should Pass (Extended Validation)
- [ ] A5: 5-minute sustained TCP
- [ ] E3: 4-channel 4K video
- [ ] F5: 4-channel Lidar
- [ ] J1-J2: 10-minute stability tests
- [ ] K1-K4: Stress recovery tests

### May Pass (Endurance - Time Permitting)
- [ ] J3: 30-minute video stability
- [ ] J4: 1-hour Lidar endurance

---

## Test Execution Order

Recommended execution order for systematic validation:

1. **Smoke Test** (5 min): A1, D1, F1, G1
2. **Core Validation** (30 min): A1-A4, B1-B3, C1-C3, D1-D5
3. **Multi-Channel** (30 min): E1-E4, F5, H1-H5
4. **Timeline Events** (15 min): I1-I4
5. **Stability** (varies): J1-J4
6. **Stress Recovery** (10 min): K1-K4
7. **Report Validation** (5 min): L1-L5

---

## Metrics Collection

### During Test
- Poll `/load-test/{session}/metrics` every 1 second
- Log throughput, loss, latency per channel
- Monitor system resources (CPU, memory, temperature)

### Post Test
- Export full results via `/export/results`
- Capture per-segment metrics for event-chunked tests
- Generate summary statistics

### Pass/Fail Thresholds

| Traffic Type | Min Throughput | Max Loss | Max Latency | Max Jitter |
|--------------|----------------|----------|-------------|------------|
| bulk-tcp | 900 Mbps (1ch), 700 Mbps (4ch) | N/A | N/A | N/A |
| bulk-udp | 950 Mbps (1ch), 700 Mbps (4ch) | 1% | N/A | N/A |
| video-* | Profile ±10% | 0.5% | 50ms | 20ms |
| lidar-* | Profile ±10% | 2% | 50ms | 10ms |
| rs485-* | Baud rate | 0.1% | 10ms | 5ms |

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-16 | Claude | Initial specification |
