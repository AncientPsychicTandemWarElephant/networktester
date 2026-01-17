# SOW-051: Extended Load Validation & HD Video Testing

**Status:** Draft
**Priority:** Medium
**Estimated Effort:** 16 hours testing + analysis (can split across sessions)
**Created:** 2026-01-16

---

## 1. Overview

### 1.1 Purpose
Perform deep validation testing to understand system limits, resource consumption patterns, and real-world HD video streaming behavior on the Raspberry Pi hardware.

### 1.2 Goals
1. **Resource Profiling**: Measure CPU, memory, file descriptors, and temperature under sustained load
2. **Duration Limits**: Determine maximum stable test duration before degradation
3. **HD Video Validation**: Validate 1080p video profiles matching real camera deployments
4. **Thermal Behavior**: Document thermal throttling thresholds and impact
5. **Traffic Profile Validation**: Execute all 19 traffic types (×5 each) to validate full functionality
6. **Built-In UI Profiles**: Create and validate 19 predefined test profiles for the UI dropdown menu

### 1.3 Background
Initial 8-hour validation (TEST-PLAN-8HR-VALIDATION.md) confirmed basic functionality. This SOW extends testing to stress the system and validate production-realistic HD video scenarios.

---

## 2. Test Environment

### 2.1 Hardware Configuration
| Component | Specification |
|-----------|---------------|
| Controller Pi | Raspberry Pi 4 @ 10.0.0.40 |
| Agent Pi | Raspberry Pi 5 @ 10.42.0.51 |
| Available Ports | port1 (1Gbps), port2 (100Mbps), port3 (100Mbps) |
| USB Bus Limit | ~280 Mbps aggregate |

### 2.2 Monitoring Tools
```bash
# Resource monitoring script location
/tmp/extended-monitor.sh

# Metrics to capture every 10 seconds:
# - CPU temperature (°C)
# - CPU utilization (%)
# - Memory usage (MB)
# - File descriptor count
# - iperf3 process count
# - Network errors (RX/TX)
```

---

## 2.3 Known Limitations

| Limitation | Value | Impact |
|------------|-------|--------|
| Backend max duration | 7200 seconds (2 hours) | Tests >2hr must be split into segments |
| USB bus aggregate | ~280 Mbps | 3-4 channels at 100Mbps each will contend |
| port4/eth4 | Currently DOWN | Only 3 test ports available |

---

## 2.4 Pre-Flight Checks

Run these checks before starting any phase:

```bash
#!/bin/bash
# /tmp/preflight-check.sh - Run before any SOW-051 phase

echo "=== SOW-051 Pre-Flight Checks ==="
FAIL=0

# 1. Check jq installed
echo -n "jq installed: "
if command -v jq &>/dev/null; then echo "PASS"; else echo "FAIL - install with: sudo apt install jq"; FAIL=1; fi

# 2. Check backend running
echo -n "Kiosk backend: "
if curl -s http://localhost:3001/api/v1/health | jq -e '.status == "ok"' > /dev/null 2>&1; then
    echo "PASS"
else
    echo "FAIL - start backend first"
    FAIL=1
fi

# 3. Check agent reachable
echo -n "Agent reachable: "
if curl -s --connect-timeout 5 http://10.42.0.51:8080/health | jq -e '.status' > /dev/null 2>&1; then
    echo "PASS"
else
    echo "FAIL - agent not responding at 10.42.0.51:8080"
    FAIL=1
fi

# 4. Check disk space (>500MB free)
echo -n "Disk space: "
FREE_MB=$(df /tmp --output=avail -BM | tail -1 | tr -d ' M')
if [ "$FREE_MB" -gt 500 ]; then echo "PASS (${FREE_MB}MB free)"; else echo "FAIL - only ${FREE_MB}MB free"; FAIL=1; fi

# 5. Check iperf3 available
echo -n "iperf3 installed: "
if command -v iperf3 &>/dev/null; then echo "PASS"; else echo "FAIL - install with: sudo apt install iperf3"; FAIL=1; fi

# 6. Check no orphan iperf3 processes
echo -n "No orphan iperf3: "
ORPHANS=$(pgrep -c iperf3 2>/dev/null || echo 0)
if [ "$ORPHANS" -eq 0 ]; then echo "PASS"; else echo "WARN - $ORPHANS processes running"; fi

# 7. Check UDP buffer settings (for Lidar tests)
echo -n "UDP buffer (rmem_max): "
RMEM=$(cat /proc/sys/net/core/rmem_max)
if [ "$RMEM" -ge 8388608 ]; then echo "PASS (${RMEM})"; else echo "WARN - ${RMEM} (recommend 8388608 for Lidar)"; fi

# 8. Check CPU temperature
echo -n "CPU temperature: "
if [ -f /sys/class/thermal/thermal_zone0/temp ]; then
    TEMP=$(($(cat /sys/class/thermal/thermal_zone0/temp) / 1000))
    if [ "$TEMP" -lt 70 ]; then echo "PASS (${TEMP}°C)"; else echo "WARN - ${TEMP}°C (high)"; fi
else
    echo "SKIP - no thermal sensor"
fi

echo ""
if [ $FAIL -eq 0 ]; then
    echo "✓ All critical checks passed - ready to proceed"
    exit 0
else
    echo "✗ Critical checks failed - fix issues before proceeding"
    exit 1
fi
```

---

## 3. Phase 1: Resource Baseline & Profiling

### 3.1 Idle Baseline (5 minutes)
**Objective**: Establish resource consumption when system is idle.

```bash
# Capture 5 minutes of idle metrics
BASELINE_LOG="/tmp/baseline_$(date +%Y%m%d_%H%M%S).csv"
echo "timestamp,cpu_temp,cpu_percent,mem_mb,fd_count,iperf_count" > $BASELINE_LOG

# Function to get CPU usage from /proc/stat (more reliable than top)
get_cpu_usage() {
  local cpu_line1=$(head -1 /proc/stat)
  sleep 0.5
  local cpu_line2=$(head -1 /proc/stat)

  # Parse: cpu user nice system idle iowait irq softirq
  local idle1=$(echo "$cpu_line1" | awk '{print $5}')
  local total1=$(echo "$cpu_line1" | awk '{sum=0; for(i=2;i<=NF;i++) sum+=$i; print sum}')
  local idle2=$(echo "$cpu_line2" | awk '{print $5}')
  local total2=$(echo "$cpu_line2" | awk '{sum=0; for(i=2;i<=NF;i++) sum+=$i; print sum}')

  local idle_delta=$((idle2 - idle1))
  local total_delta=$((total2 - total1))

  if [ "$total_delta" -gt 0 ]; then
    echo $((100 * (total_delta - idle_delta) / total_delta))
  else
    echo 0
  fi
}

for i in $(seq 1 30); do
  TS=$(date +%s)
  TEMP=$(($(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo 0) / 1000))
  CPU=$(get_cpu_usage)
  MEM=$(free -m | awk '/Mem:/ {print $3}')
  BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
  FD=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l || echo 0)
  IPERF=$(pgrep -c iperf3 2>/dev/null || echo 0)
  echo "$TS,$TEMP,$CPU,$MEM,$FD,$IPERF" >> $BASELINE_LOG
  sleep 10
done
```

**Pass Criteria**:
| Metric | Expected Idle Value |
|--------|---------------------|
| CPU Temp | 40-55°C |
| CPU % | < 10% |
| Memory | < 300 MB |
| File Descriptors | < 100 |
| iperf3 processes | 0 |

---

### 3.2 Single Channel Load Profile (30 minutes)
**Objective**: Measure resource growth under sustained single-channel load.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 1800,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "30min Load", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

# Monitor in parallel (run in separate terminal)
/tmp/extended-monitor.sh 1800 $SESSION
```

**Measurements**:
| Metric | Baseline | 10min | 20min | 30min | Growth |
|--------|----------|-------|-------|-------|--------|
| CPU Temp | | | | | |
| CPU % | | | | | |
| Memory MB | | | | | |
| FD Count | | | | | |

**Pass Criteria**:
- Memory growth < 50 MB over 30 minutes
- FD growth < 20 over 30 minutes
- CPU temp < 75°C sustained
- No iperf3 process leaks

---

### 3.3 Multi-Channel Load Profile (30 minutes)
**Objective**: Measure resource consumption under 3-channel simultaneous load.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 1800,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"},
      {"channel": "CH 3", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "3CH 30min", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "bulk-tcp"}
      ]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
- Aggregate throughput stable at ~250-280 Mbps (USB limit)
- Memory growth < 100 MB
- CPU temp < 80°C
- No process leaks

---

## 4. Phase 2: Duration Limit Testing

### 4.1 1-Hour Stability Test
**Objective**: Verify system stability over 1 hour continuous operation.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 3600,
    "ports": ["port1", "port2"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "video-1080p30"}
    ],
    "events": [
      {"time": 0, "name": "1hr Mixed", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "video-1080p30"}
      ]}
    ]
  }' | jq -r '.session_id')

echo "1-hour test session: $SESSION"
echo "Monitor: tail -f /tmp/extended_monitor_*.csv"
```

**Checkpoints**:
| Time | Check | Expected |
|------|-------|----------|
| 15 min | Throughput stable | Within 5% of initial |
| 30 min | Memory growth | < 30 MB from start |
| 45 min | CPU temp | < 75°C |
| 60 min | All metrics | No degradation |

---

### 4.2 2-Hour Endurance Test
**Objective**: Push duration limits and observe long-term behavior.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 7200,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "video-1080p60"}],
    "events": [
      {"time": 0, "name": "2hr Video", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p60"}]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
- Test completes without crash
- Results saved to history
- Resource usage stable (no continuous growth)
- Throughput variance < 15% over duration

---

### 4.3 Maximum Duration Discovery
**Objective**: Find the practical maximum test duration.

> **⚠️ BACKEND LIMIT**: The kiosk-backend enforces `MAX_TOTAL_DURATION = 7200` (2 hours).
> Tests longer than 2 hours must be run as back-to-back segments, or the limit must be
> temporarily increased in `packages/kiosk-backend/src/api/load_test.py`.

#### Option A: Back-to-Back Segments (Recommended)
Run multiple 2-hour tests in sequence with monitoring continuity:

```bash
#!/bin/bash
# 4-hour test via 2x2hr segments

echo "Starting 4-hour segmented test"
MONITOR_LOG="/tmp/extended_4hr_$(date +%Y%m%d_%H%M%S).csv"

for segment in 1 2; do
  echo "=== Segment $segment of 2 ==="

  SESSION=$(curl -sf -X POST http://localhost:3001/api/v1/load-test/start \
    -H "Content-Type: application/json" \
    -d '{
      "test_method": "event-chunked",
      "duration_seconds": 7200,
      "ports": ["port1"],
      "channel_configs": [{"channel": "CH 1", "trafficType": "video-1080p30"}],
      "events": [{"time": 0, "name": "Segment '$segment'", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p30"}]}]
    }' | jq -r '.session_id // empty')

  if [ -z "$SESSION" ]; then
    echo "FAILED to start segment $segment"
    exit 1
  fi

  echo "Session: $SESSION - waiting 2 hours..."
  sleep 7210  # Wait for test + buffer

  # Verify completion
  curl -sf "http://localhost:3001/api/v1/history?limit=1" | jq '.tests[0]'
done

echo "4-hour segmented test complete"
```

#### Option B: Increase Backend Limit (Temporary)
For single continuous tests >2hr, temporarily modify the limit:

```bash
# On controller Pi:
ssh ntrevean@10.0.0.41

# Edit backend limit (TEMPORARY - revert after testing)
sed -i 's/MAX_TOTAL_DURATION = 7200/MAX_TOTAL_DURATION = 28800/' \
  ~/networktester/packages/kiosk-backend/src/api/load_test.py

# Restart backend
pkill -f uvicorn
cd ~/networktester/packages/kiosk-backend && nohup uvicorn src.main:app --host 0.0.0.0 --port 3001 &

# Now run 4-8 hour test
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -d '{"duration_seconds": 14400, ...}'  # 4 hours

# IMPORTANT: Revert after testing
sed -i 's/MAX_TOTAL_DURATION = 28800/MAX_TOTAL_DURATION = 7200/' \
  ~/networktester/packages/kiosk-backend/src/api/load_test.py
```

**Document**:
- Maximum stable duration achieved
- Failure mode if any (OOM, thermal, crash)
- Resource state at end of test
- Segment boundaries (if using Option A)

---

## 5. Phase 3: HD Video Validation (Primary Focus)

### 5.1 Video Profile Reference

| Profile | Resolution | FPS | Target Bitrate | Use Case |
|---------|------------|-----|----------------|----------|
| video-1080p30 | 1920x1080 | 30 | ~8 Mbps | Standard surveillance |
| video-1080p60 | 1920x1080 | 60 | ~12 Mbps | High-motion capture |
| video-720p30 | 1280x720 | 30 | ~5 Mbps | Low-bandwidth camera |
| video-4k30 | 3840x2160 | 30 | ~25 Mbps | High-res inspection |

---

### 5.2 Single HD Camera (1080p30) - 30 minutes
**Objective**: Validate standard HD surveillance camera profile.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 1800,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "video-1080p30"}],
    "events": [
      {"time": 0, "name": "1080p30 30min", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p30"}]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | 7-9 Mbps | 6-7 or 9-10 Mbps | Outside range |
| Frame Loss | < 0.5% | 0.5-1% | > 1% |
| Jitter | < 10ms | 10-20ms | > 20ms |
| Stability | Variance < 10% | 10-15% | > 15% |

---

### 5.3 Single HD Camera (1080p60) - 30 minutes
**Objective**: Validate high-framerate HD profile.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 1800,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "video-1080p60"}],
    "events": [
      {"time": 0, "name": "1080p60 30min", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p60"}]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | 11-13 Mbps | 10-11 or 13-15 Mbps | Outside range |
| Frame Loss | < 0.5% | 0.5-1% | > 1% |
| Jitter | < 8ms | 8-15ms | > 15ms |

---

### 5.4 Multi-Camera Simulation (3x 1080p30) - 1 hour
**Objective**: Simulate 3 HD surveillance cameras simultaneously.

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 3600,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "video-1080p30"},
      {"channel": "CH 2", "trafficType": "video-1080p30"},
      {"channel": "CH 3", "trafficType": "video-1080p30"}
    ],
    "events": [
      {"time": 0, "name": "3x 1080p30", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "video-1080p30"},
        {"channel": "CH 2", "trafficType": "video-1080p30"},
        {"channel": "CH 3", "trafficType": "video-1080p30"}
      ]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
- Each channel: ~8 Mbps stable
- Aggregate: ~24 Mbps total
- Frame loss per channel: < 1%
- No channel interference

---

### 5.5 Mixed HD + Bulk Traffic - 1 hour
**Objective**: Simulate camera + data traffic (realistic robot scenario).

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 3600,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "video-1080p30"},
      {"channel": "CH 2", "trafficType": "video-1080p60"},
      {"channel": "CH 3", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "HD + Data", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "video-1080p30"},
        {"channel": "CH 2", "trafficType": "video-1080p60"},
        {"channel": "CH 3", "trafficType": "bulk-tcp"}
      ]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
- CH 1 (1080p30): ~8 Mbps, < 1% frame loss
- CH 2 (1080p60): ~12 Mbps, < 1% frame loss
- CH 3 (bulk): Fills remaining bandwidth
- Video prioritized (no starvation)

---

### 5.6 HD Video Under Network Stress - 30 minutes
**Objective**: Test HD video stability when network is saturated.

```bash
# First fill the network, then add video
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 1800,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"},
      {"channel": "CH 3", "trafficType": "video-1080p30"}
    ],
    "events": [
      {"time": 0, "name": "Saturate", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "off"}
      ]},
      {"time": 60, "name": "Add Video", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "video-1080p30"}
      ]},
      {"time": 900, "name": "Video Only", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "off"},
        {"channel": "CH 2", "trafficType": "off"},
        {"channel": "CH 3", "trafficType": "video-1080p30"}
      ]}
    ]
  }' | jq -r '.session_id')
```

**Pass Criteria**:
- Video maintains stream during saturation
- Frame loss < 5% under stress
- Video recovers to < 1% loss after bulk stops

---

## 6. Phase 4: Thermal Stress Testing

### 6.1 Thermal Throttling Discovery
**Objective**: Find the temperature at which Pi throttles performance.

```bash
# Run maximum load until thermal throttle detected
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 3600,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"},
      {"channel": "CH 3", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "Max Load", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "bulk-tcp"}
      ]}
    ]
  }' | jq -r '.session_id')

# Monitor temperature closely
watch -n 5 'cat /sys/class/thermal/thermal_zone0/temp | awk "{print \$1/1000}"; vcgencmd get_throttled'
```

**Document**:
| Temperature | Throttle Status | Throughput Impact |
|-------------|-----------------|-------------------|
| 60°C | | |
| 70°C | | |
| 75°C | | |
| 80°C | | |
| 85°C | | |

---

## 7. Phase 5: Comprehensive Traffic Profile Validation

### 7.1 Overview
**Objective**: Execute every traffic profile (presets and custom) at least 5 times each to validate:
- Test starts successfully
- Test completes without errors
- Results are saved to history
- Results appear in the results table

### 7.2 Traffic Profile Inventory

#### 7.2.1 Bulk Traffic Profiles (4 profiles)
| Profile | Description | Expected Throughput | Test Duration |
|---------|-------------|---------------------|---------------|
| `bulk-tcp` | TCP throughput test | ~95 Mbps per 100M link | 30s |
| `bulk-udp` | UDP throughput test | ~95 Mbps per 100M link | 30s |
| `bulk-tcp-bidir` | Bidirectional TCP | ~45 Mbps each direction | 30s |
| `bulk-udp-bidir` | Bidirectional UDP | ~45 Mbps each direction | 30s |

#### 7.2.2 Video Profiles (7 profiles)
| Profile | Resolution | Bitrate | FPS | Test Duration |
|---------|------------|---------|-----|---------------|
| `video-4k60` | 3840x2160 | 40 Mbps | 60 | 120s |
| `video-4k30` | 3840x2160 | 25 Mbps | 30 | 120s |
| `video-1080p60` | 1920x1080 | 15 Mbps | 60 | 120s |
| `video-1080p30` | 1920x1080 | 8 Mbps | 30 | 120s |
| `video-720p30` | 1280x720 | 4 Mbps | 30 | 120s |
| `video-hd` | Legacy HD | 25 Mbps | - | 120s |
| `video-4k` | Legacy 4K | 50 Mbps | - | 120s |

> **Note**: Bitrates match `traffic_profiles.py` backend definitions. Test duration increased
> to 120s for video profiles to allow sufficient warmup and steady-state measurement.

#### 7.2.3 RS485 Profiles (3 profiles)
| Profile | Baud Rate | Commands/sec | Test Duration |
|---------|-----------|--------------|---------------|
| `rs485-slow` | 9600 | ~10 | 30s |
| `rs485-standard` | 115200 | ~50 | 30s |
| `rs485-fast` | 921600 | ~100 | 30s |

#### 7.2.4 LiDAR Profiles (5 profiles)
| Profile | Sensor | Data Rate | Test Duration |
|---------|--------|-----------|---------------|
| `lidar-vlp16` | Velodyne VLP-16 | ~6.4 Mbps | 30s |
| `lidar-vlp32` | Velodyne VLP-32 | ~12.8 Mbps | 30s |
| `lidar-os1-64` | Ouster OS1-64 | ~38 Mbps | 30s |
| `lidar-os1` | Ouster OS1 | ~20 Mbps | 30s |
| `lidar-mid360` | Livox MID-360 | ~25 Mbps | 30s |

**Total: 19 traffic profiles × 5 runs = 95 test executions**

---

### 7.3 Automated Test Execution Script

Save as `/tmp/profile-validation.sh`:

```bash
#!/bin/bash
# Comprehensive Traffic Profile Validation Script
# Runs each traffic profile 5 times and validates results

REPORT_FILE="/tmp/profile_validation_$(date +%Y%m%d_%H%M%S).csv"
RUNS_PER_PROFILE=5
TEST_DURATION=30  # Default, overridden for video profiles

# All traffic profiles
BULK_PROFILES="bulk-tcp bulk-udp bulk-tcp-bidir bulk-udp-bidir"
VIDEO_PROFILES="video-4k60 video-4k30 video-1080p60 video-1080p30 video-720p30 video-hd video-4k"
RS485_PROFILES="rs485-slow rs485-standard rs485-fast"
LIDAR_PROFILES="lidar-vlp16 lidar-vlp32 lidar-os1-64 lidar-os1 lidar-mid360"

ALL_PROFILES="$BULK_PROFILES $VIDEO_PROFILES $RS485_PROFILES $LIDAR_PROFILES"

# Initialize report
echo "profile,run,session_id,status,duration_s,throughput_mbps,history_id,timestamp" > "$REPORT_FILE"

# Count initial history entries
INITIAL_HISTORY=$(curl -s "http://localhost:3001/api/v1/history" | jq '.pagination.total')
echo "Initial history count: $INITIAL_HISTORY"
echo ""

run_test() {
    local profile=$1
    local run_num=$2
    local duration=$3

    echo "[$profile] Run $run_num of $RUNS_PER_PROFILE..."

    # Clean state
    pkill -9 iperf3 2>/dev/null || true
    sleep 2

    # Start test (use -sf for silent + fail on HTTP error)
    START_TIME=$(date +%s)
    RESPONSE=$(curl -sf -X POST http://localhost:3001/api/v1/load-test/start \
      -H "Content-Type: application/json" \
      -d "{
        \"test_method\": \"event-chunked\",
        \"duration_seconds\": $duration,
        \"ports\": [\"port1\"],
        \"channel_configs\": [{\"channel\": \"CH 1\", \"trafficType\": \"$profile\"}],
        \"events\": [
          {\"time\": 0, \"name\": \"$profile test\", \"channelConfigs\": [{\"channel\": \"CH 1\", \"trafficType\": \"$profile\"}]}
        ]
      }" 2>&1)

    CURL_EXIT=$?
    if [ $CURL_EXIT -ne 0 ]; then
        echo "  FAILED: HTTP error (curl exit code: $CURL_EXIT)"
        echo "$profile,$run_num,HTTP_ERROR,failed,0,0,0,$(date -Iseconds)" >> "$REPORT_FILE"
        return 1
    fi

    SESSION=$(echo "$RESPONSE" | jq -r '.session_id // empty')
    if [ -z "$SESSION" ]; then
        ERROR_MSG=$(echo "$RESPONSE" | jq -r '.detail // .error // "unknown"')
        echo "  FAILED: Could not start test - $ERROR_MSG"
        echo "$profile,$run_num,API_ERROR,failed,0,0,0,$(date -Iseconds)" >> "$REPORT_FILE"
        return 1
    fi

    echo "  Session: $SESSION"

    # Wait for test to complete
    sleep $((duration + 10))

    # Stop and get results (use -sf and check return)
    STOP_RESULT=$(curl -sf -X POST "http://localhost:3001/api/v1/load-test/$SESSION/stop" 2>/dev/null)
    if [ $? -ne 0 ]; then
        echo "  WARN: Stop request failed, checking status..."
        STOP_RESULT='{"status":"unknown"}'
    fi
    STATUS=$(echo "$STOP_RESULT" | jq -r '.status // "unknown"')

    END_TIME=$(date +%s)
    ACTUAL_DURATION=$((END_TIME - START_TIME))

    # Get from history (with error handling)
    sleep 2
    LATEST=$(curl -sf "http://localhost:3001/api/v1/history?limit=1" 2>/dev/null | jq '.tests[0] // {}')
    HISTORY_ID=$(echo "$LATEST" | jq -r '.id // "none"')

    THROUGHPUT=0
    if [ "$HISTORY_ID" != "none" ] && [ "$HISTORY_ID" != "null" ]; then
        THROUGHPUT=$(curl -sf "http://localhost:3001/api/v1/history/$HISTORY_ID" 2>/dev/null | \
                     jq -r '.port_results[0].throughput_mbps // 0')
    fi

    echo "  Status: $STATUS, Throughput: ${THROUGHPUT}Mbps, History ID: $HISTORY_ID"
    echo "$profile,$run_num,$SESSION,$STATUS,$ACTUAL_DURATION,$THROUGHPUT,$HISTORY_ID,$(date -Iseconds)" >> "$REPORT_FILE"

    # Brief pause between runs
    sleep 3
}

# Main execution
echo "=========================================="
echo "Traffic Profile Validation Test"
echo "Profiles: $(echo $ALL_PROFILES | wc -w)"
echo "Runs per profile: $RUNS_PER_PROFILE"
echo "Total tests: $(($(echo $ALL_PROFILES | wc -w) * RUNS_PER_PROFILE))"
echo "Report: $REPORT_FILE"
echo "=========================================="
echo ""

PROFILE_NUM=0
TOTAL_PROFILES=$(echo $ALL_PROFILES | wc -w)

for profile in $ALL_PROFILES; do
    PROFILE_NUM=$((PROFILE_NUM + 1))
    echo ""
    echo "=== Profile $PROFILE_NUM/$TOTAL_PROFILES: $profile ==="

    # Set duration based on profile type (video needs longer for warmup)
    case $profile in
        video-*) duration=120 ;;  # 120s for video profiles per SOW spec
        *) duration=30 ;;
    esac

    for run in $(seq 1 $RUNS_PER_PROFILE); do
        run_test "$profile" "$run" "$duration"
    done
done

# Final summary
echo ""
echo "=========================================="
echo "VALIDATION COMPLETE"
echo "=========================================="

FINAL_HISTORY=$(curl -s "http://localhost:3001/api/v1/history" | jq '.pagination.total')
NEW_TESTS=$((FINAL_HISTORY - INITIAL_HISTORY))

echo "Tests executed: $(grep -c "," "$REPORT_FILE" | awk '{print $1-1}')"
echo "Tests in history: $NEW_TESTS (expected: $(($(echo $ALL_PROFILES | wc -w) * RUNS_PER_PROFILE)))"
echo ""

# Count results by status
echo "Results by status:"
awk -F',' 'NR>1 {status[$4]++} END {for(s in status) print "  "s": "status[s]}' "$REPORT_FILE"

echo ""
echo "Results by profile:"
awk -F',' 'NR>1 {profile[$1]++; if($4=="stopped" || $4=="completed") pass[$1]++}
    END {for(p in profile) print "  "p": "pass[p]"/"profile[p]" passed"}' "$REPORT_FILE"

echo ""
echo "Full report: $REPORT_FILE"
```

---

### 7.4 Manual Validation Commands

For manual testing of individual profiles:

```bash
# Run single profile test
run_profile_test() {
    local PROFILE=$1
    local DURATION=${2:-30}

    pkill -9 iperf3 2>/dev/null; sleep 2

    SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
      -H "Content-Type: application/json" \
      -d "{
        \"test_method\": \"event-chunked\",
        \"duration_seconds\": $DURATION,
        \"ports\": [\"port1\"],
        \"channel_configs\": [{\"channel\": \"CH 1\", \"trafficType\": \"$PROFILE\"}],
        \"events\": [
          {\"time\": 0, \"name\": \"$PROFILE\", \"channelConfigs\": [{\"channel\": \"CH 1\", \"trafficType\": \"$PROFILE\"}]}
        ]
      }" | jq -r '.session_id')

    echo "Session: $SESSION"
    sleep $((DURATION + 5))

    curl -s -X POST "http://localhost:3001/api/v1/load-test/$SESSION/stop" | jq '{status, results: .results.segments[0].channels}'
}

# Examples:
# run_profile_test "bulk-tcp" 30
# run_profile_test "video-1080p30" 60
# run_profile_test "lidar-mid360" 30
```

---

### 7.5 Validation Criteria

#### Per-Test Pass Criteria:
| Check | Pass | Fail |
|-------|------|------|
| Test starts | session_id returned | ERROR or null |
| Test completes | status = "stopped" or "completed" | timeout, crash |
| Data captured | throughput > 0 | throughput = 0 |
| History saved | history_id > 0 | no history entry |

#### Per-Profile Pass Criteria (5 runs):
| Check | Pass | Warn | Fail |
|-------|------|------|------|
| Success rate | 5/5 (100%) | 4/5 (80%) | < 4/5 |
| Throughput variance | < 20% | 20-30% | > 30% |
| All in history | 5/5 entries | - | Missing entries |

#### Overall Validation Pass Criteria:
- [ ] All 19 profiles complete at least 4/5 runs successfully
- [ ] All 95 test results appear in history table
- [ ] No profiles have 0% success rate
- [ ] No orphan iperf3 processes after completion

---

### 7.6 Results Report Template

After running the validation script, generate summary:

```bash
# Generate summary report
echo "=== PROFILE VALIDATION REPORT ===" > /tmp/profile_report.md
echo "Date: $(date)" >> /tmp/profile_report.md
echo "" >> /tmp/profile_report.md

# Overall stats
echo "## Overall Statistics" >> /tmp/profile_report.md
TOTAL=$(awk -F',' 'NR>1 {count++} END {print count}' /tmp/profile_validation_*.csv)
PASSED=$(awk -F',' 'NR>1 && ($4=="stopped" || $4=="completed") {count++} END {print count+0}' /tmp/profile_validation_*.csv)
echo "- Total runs: $TOTAL" >> /tmp/profile_report.md
echo "- Passed: $PASSED" >> /tmp/profile_report.md
echo "- Failed: $((TOTAL - PASSED))" >> /tmp/profile_report.md
echo "- Success rate: $(awk "BEGIN {printf \"%.1f\", ($PASSED/$TOTAL)*100}")%" >> /tmp/profile_report.md
echo "" >> /tmp/profile_report.md

# Per-category breakdown
echo "## Results by Category" >> /tmp/profile_report.md
echo "" >> /tmp/profile_report.md
echo "### Bulk Traffic" >> /tmp/profile_report.md
awk -F',' 'NR>1 && $1~/^bulk-/ {print "- "$1": "$4}' /tmp/profile_validation_*.csv >> /tmp/profile_report.md

echo "" >> /tmp/profile_report.md
echo "### Video Profiles" >> /tmp/profile_report.md
awk -F',' 'NR>1 && $1~/^video-/ {print "- "$1": "$4}' /tmp/profile_validation_*.csv >> /tmp/profile_report.md

echo "" >> /tmp/profile_report.md
echo "### RS485 Profiles" >> /tmp/profile_report.md
awk -F',' 'NR>1 && $1~/^rs485-/ {print "- "$1": "$4}' /tmp/profile_validation_*.csv >> /tmp/profile_report.md

echo "" >> /tmp/profile_report.md
echo "### LiDAR Profiles" >> /tmp/profile_report.md
awk -F',' 'NR>1 && $1~/^lidar-/ {print "- "$1": "$4}' /tmp/profile_validation_*.csv >> /tmp/profile_report.md

cat /tmp/profile_report.md
```

---

### 7.7 Expected Timeline

| Activity | Duration |
|----------|----------|
| Bulk profiles (4 × 5 × 30s) | ~15 minutes |
| Video profiles (7 × 5 × 120s) | ~90 minutes |
| RS485 profiles (3 × 5 × 30s) | ~10 minutes |
| LiDAR profiles (5 × 5 × 30s) | ~15 minutes |
| Inter-test gaps | ~30 minutes |
| **Total** | **~2.5 hours** |

---

## 8. Phase 6: Built-In Profile Creation & Validation

### 8.1 Overview
**Objective**: Create additional built-in test profiles for the profile dropdown menu and validate:
- All profiles appear in the UI dropdown
- Each profile executes successfully (run 5 times each)
- Results are saved to history
- Results appear in the results table

### 8.2 Current State
Only ONE built-in profile exists:
- `matrix-sweep-100mbps.json` - 72-event comprehensive stress test (80 min)

Loaded via `useProfiles.ts`:
```typescript
const BUILTIN_PROFILE_FILES = [
  'matrix-sweep-100mbps.json',
];
```

### 8.3 New Built-In Profiles to Create

Create these profile JSON files in `/packages/kiosk-ui/public/profiles/`:

#### 8.3.1 Quick Validation Profiles

| Profile | File Name | Duration | Description |
|---------|-----------|----------|-------------|
| Quick TCP Check | `quick-tcp-check.json` | 60s | Single channel bulk-tcp validation |
| Quick Video Check | `quick-video-check.json` | 60s | Single 1080p30 video validation |
| Quick Lidar Check | `quick-lidar-check.json` | 60s | Single MID-360 lidar validation |
| Quick RS485 Check | `quick-rs485-check.json` | 60s | Single RS485-standard validation |

#### 8.3.2 HD Video Profiles (Primary Use Case)

| Profile | File Name | Duration | Description |
|---------|-----------|----------|-------------|
| Single HD Camera | `single-hd-camera.json` | 300s | One 1080p30 stream for 5 min |
| Dual HD Camera | `dual-hd-camera.json` | 300s | Two 1080p30 streams |
| Triple HD Camera | `triple-hd-camera.json` | 300s | Three 1080p30 streams |
| HD + 4K Mixed | `hd-4k-mixed.json` | 300s | 1080p30 + 4K30 combination |
| HD Video Stress | `hd-video-stress.json` | 600s | Max HD video load (3x 1080p60) |

#### 8.3.3 Lidar Profiles

| Profile | File Name | Duration | Description |
|---------|-----------|----------|-------------|
| MID-360 Single | `lidar-mid360-single.json` | 120s | Single Livox MID-360 |
| MID-360 Dual | `lidar-mid360-dual.json` | 120s | Two MID-360 sensors |
| VLP-16 Array | `lidar-vlp16-array.json` | 120s | Four VLP-16 sensors |
| OS1-64 Stress | `lidar-os1-stress.json` | 120s | High bandwidth OS1-64 test |

#### 8.3.4 RS485/Control Profiles

| Profile | File Name | Duration | Description |
|---------|-----------|----------|-------------|
| RS485 Standard | `rs485-standard-single.json` | 120s | Single 115200 baud channel |
| RS485 Multi-Device | `rs485-multi-device.json` | 120s | Four RS485 channels |
| RS485 Fast Array | `rs485-fast-array.json` | 120s | Four fast (921600) channels |

#### 8.3.5 Mixed/Realistic Profiles

| Profile | File Name | Duration | Description |
|---------|-----------|----------|-------------|
| Robot Basic | `robot-basic.json` | 300s | Camera + Lidar + Control |
| Robot Full Load | `robot-full-load.json` | 300s | 2x Camera + Lidar + 2x RS485 |
| Production Baseline | `production-baseline.json` | 600s | Realistic production scenario |
| Max Stress All Types | `max-stress-all-types.json` | 300s | All traffic types at high load |

**Total: 18 new profiles + 1 existing = 19 profiles**

### 8.4 Profile JSON Template

Example structure for `quick-video-check.json`:
```json
{
  "name": "Quick Video Check",
  "description": "60-second single 1080p30 video stream validation",
  "version": "1.0",
  "durationSeconds": 60,
  "eventCount": 2,
  "events": [
    {
      "time": 0,
      "name": "Start 1080p30",
      "channelConfigs": [
        {"channel": "CH 1", "trafficType": "video-1080p30"}
      ]
    },
    {
      "time": 55,
      "name": "Test Complete",
      "channelConfigs": []
    }
  ]
}
```

### 8.5 Implementation Steps

1. **Create Profile JSON Files**
   ```bash
   # Create profiles directory if not exists
   mkdir -p packages/kiosk-ui/public/profiles/

   # Create each profile JSON file
   # (use profile templates below)
   ```

2. **Update BUILTIN_PROFILE_FILES**
   Edit `packages/kiosk-ui/src/hooks/useProfiles.ts`:
   ```typescript
   const BUILTIN_PROFILE_FILES = [
     // Existing
     'matrix-sweep-100mbps.json',
     // Quick checks
     'quick-tcp-check.json',
     'quick-video-check.json',
     'quick-lidar-check.json',
     'quick-rs485-check.json',
     // HD Video
     'single-hd-camera.json',
     'dual-hd-camera.json',
     'triple-hd-camera.json',
     'hd-4k-mixed.json',
     'hd-video-stress.json',
     // Lidar
     'lidar-mid360-single.json',
     'lidar-mid360-dual.json',
     'lidar-vlp16-array.json',
     'lidar-os1-stress.json',
     // RS485
     'rs485-standard-single.json',
     'rs485-multi-device.json',
     'rs485-fast-array.json',
     // Mixed
     'robot-basic.json',
     'robot-full-load.json',
     'production-baseline.json',
     'max-stress-all-types.json',
   ];
   ```

3. **Rebuild and Deploy UI**
   ```bash
   cd packages/kiosk-ui && npm run build
   rsync -avz --delete dist/ ntrevean@10.0.0.41:/home/ntrevean/networktester/packages/kiosk-ui/dist/
   ssh ntrevean@10.0.0.41 "sudo reboot"
   ```

### 8.6 Validation Script

Save as `/tmp/profile-ui-validation.sh`:

```bash
#!/bin/bash
# Validate all built-in profiles appear and execute

REPORT_FILE="/tmp/profile_ui_validation_$(date +%Y%m%d_%H%M%S).csv"
RUNS_PER_PROFILE=5

# All expected profiles (after adding new ones)
PROFILES=(
  "Matrix Sweep - 100Mbps"
  "Quick TCP Check"
  "Quick Video Check"
  "Quick Lidar Check"
  "Quick RS485 Check"
  "Single HD Camera"
  "Dual HD Camera"
  "Triple HD Camera"
  "HD + 4K Mixed"
  "HD Video Stress"
  "MID-360 Single"
  "MID-360 Dual"
  "VLP-16 Array"
  "OS1-64 Stress"
  "RS485 Standard"
  "RS485 Multi-Device"
  "RS485 Fast Array"
  "Robot Basic"
  "Robot Full Load"
  "Production Baseline"
  "Max Stress All Types"
)

echo "profile_name,run,session_id,status,history_saved,timestamp" > "$REPORT_FILE"

# Get all profiles from localStorage via API (need to implement)
# For now, we'll validate via direct load test API calls

echo "=========================================="
echo "Built-In Profile UI Validation"
echo "Profiles to validate: ${#PROFILES[@]}"
echo "Runs per profile: $RUNS_PER_PROFILE"
echo "Total tests: $(( ${#PROFILES[@]} * RUNS_PER_PROFILE ))"
echo "=========================================="

# Note: This validation requires the UI to be running
# Manual steps:
# 1. Open Load Test page in browser
# 2. Click PROFILES dropdown
# 3. Verify all profiles appear
# 4. Select each profile and run test
# 5. Verify results in history

echo ""
echo "MANUAL VALIDATION CHECKLIST:"
echo "[ ] All ${#PROFILES[@]} profiles visible in dropdown"
echo "[ ] Production Baseline has star (★) icon"
echo "[ ] Each profile loads without error"
echo "[ ] Each profile runs successfully"
echo "[ ] Results appear in history table"
```

### 8.7 Validation Criteria

#### Per-Profile Pass Criteria:
| Check | Pass | Fail |
|-------|------|------|
| Appears in dropdown | Visible with correct name | Missing or wrong name |
| Loads successfully | Events populate | Error or empty |
| Executes 5/5 times | All runs complete | Any run fails |
| Results saved | 5 history entries | Missing entries |

#### Overall Pass Criteria:
- [ ] All 19 profiles appear in dropdown menu
- [ ] All 19 profiles execute successfully (5× each = 95 runs)
- [ ] All 95 test results saved to history
- [ ] Production Baseline marked with star (★)

### 8.8 Expected Timeline

| Activity | Duration |
|----------|----------|
| Create 18 JSON profile files | 30 min |
| Update BUILTIN_PROFILE_FILES | 5 min |
| Build and deploy UI | 10 min |
| Verify profiles in dropdown | 10 min |
| Run 95 tests (quick profiles ~1min, longer ~5min) | ~3 hours |
| Generate report | 15 min |
| **Total** | **~4 hours** |

---

## 9. Monitoring Script

Save as `/tmp/extended-monitor.sh`:

```bash
#!/bin/bash
# Extended resource monitoring for load validation

DURATION=${1:-3600}
SESSION_ID=${2:-"unknown"}
INTERVAL=10
LOG_FILE="/tmp/extended_monitor_${SESSION_ID}_$(date +%Y%m%d_%H%M%S).csv"

echo "timestamp,elapsed_s,cpu_temp_c,cpu_percent,mem_used_mb,mem_avail_mb,fd_count,iperf_count,rx_errors,tx_errors,throughput_mbps" > "$LOG_FILE"

BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
START_TIME=$(date +%s)
MEM_START=$(free -m | awk '/Mem:/ {print $3}')
FD_START=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l)

echo "Extended monitoring started"
echo "  Session: $SESSION_ID"
echo "  Duration: ${DURATION}s"
echo "  Log: $LOG_FILE"
echo "  Baseline - Memory: ${MEM_START}MB, FDs: $FD_START"
echo ""

END_TIME=$((START_TIME + DURATION))
while [ $(date +%s) -lt $END_TIME ]; do
    TS=$(date +%s)
    ELAPSED=$((TS - START_TIME))

    # CPU temperature
    TEMP=$(($(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo 0) / 1000))

    # CPU utilization (using /proc/stat for reliability)
    CPU_LINE1=$(head -1 /proc/stat)
    sleep 0.3
    CPU_LINE2=$(head -1 /proc/stat)
    IDLE1=$(echo "$CPU_LINE1" | awk '{print $5}')
    TOTAL1=$(echo "$CPU_LINE1" | awk '{sum=0; for(i=2;i<=NF;i++) sum+=$i; print sum}')
    IDLE2=$(echo "$CPU_LINE2" | awk '{print $5}')
    TOTAL2=$(echo "$CPU_LINE2" | awk '{sum=0; for(i=2;i<=NF;i++) sum+=$i; print sum}')
    CPU=$((100 * (TOTAL2 - TOTAL1 - IDLE2 + IDLE1) / (TOTAL2 - TOTAL1 + 1)))

    # Memory
    MEM_USED=$(free -m | awk '/Mem:/ {print $3}')
    MEM_AVAIL=$(free -m | awk '/Mem:/ {print $7}')

    # File descriptors
    BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
    FD_COUNT=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l)

    # iperf3 processes
    IPERF_COUNT=$(pgrep -c iperf3 2>/dev/null || echo 0)

    # Network errors (aggregate across all interfaces, excluding lo)
    RX_ERR=$(ip -s link show 2>/dev/null | awk '/RX:/{getline; total+=$3} END{print total+0}')
    TX_ERR=$(ip -s link show 2>/dev/null | awk '/TX:/{getline; total+=$3} END{print total+0}')

    # Get current throughput from API (if session active)
    THROUGHPUT=$(curl -s "http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics" 2>/dev/null | \
                 jq -r '[.liveMetrics[]?.throughputMbps // 0] | add' 2>/dev/null || echo 0)

    echo "$TS,$ELAPSED,$TEMP,$CPU,$MEM_USED,$MEM_AVAIL,$FD_COUNT,$IPERF_COUNT,$RX_ERR,$TX_ERR,$THROUGHPUT" >> "$LOG_FILE"

    # Alerts
    MEM_GROWTH=$((MEM_USED - MEM_START))
    FD_GROWTH=$((FD_COUNT - FD_START))

    [ $TEMP -gt 80 ] && echo "[ALERT] CPU temp ${TEMP}°C - throttling likely!"
    [ $MEM_GROWTH -gt 100 ] && echo "[ALERT] Memory growth ${MEM_GROWTH}MB exceeds threshold!"
    [ $FD_GROWTH -gt 50 ] && echo "[ALERT] FD growth $FD_GROWTH exceeds threshold!"
    [ $IPERF_COUNT -gt 10 ] && echo "[ALERT] $IPERF_COUNT iperf3 processes - possible leak!"

    # Progress every 5 minutes
    if [ $((ELAPSED % 300)) -lt $INTERVAL ]; then
        echo "[${ELAPSED}s] Temp: ${TEMP}°C, CPU: ${CPU}%, Mem: ${MEM_USED}MB (+${MEM_GROWTH}), FDs: ${FD_COUNT} (+${FD_GROWTH}), Throughput: ${THROUGHPUT}Mbps"
    fi

    sleep $INTERVAL
done

echo ""
echo "=== Final Analysis ==="
MEM_FINAL=$(free -m | awk '/Mem:/ {print $3}')
FD_FINAL=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l)
echo "Memory growth: $((MEM_FINAL - MEM_START))MB"
echo "FD growth: $((FD_FINAL - FD_START))"
echo "Log saved: $LOG_FILE"
```

---

## 9. Results Template

### 9.1 Resource Summary
| Metric | Baseline | After 30min | After 1hr | After 2hr | Max Observed |
|--------|----------|-------------|-----------|-----------|--------------|
| CPU Temp (°C) | | | | | |
| CPU % | | | | | |
| Memory (MB) | | | | | |
| FD Count | | | | | |
| iperf3 procs | | | | | |

### 9.2 HD Video Summary
| Test | Duration | Throughput | Frame Loss | Jitter | Result |
|------|----------|------------|------------|--------|--------|
| 1080p30 single | 30min | | | | |
| 1080p60 single | 30min | | | | |
| 3x 1080p30 | 1hr | | | | |
| HD + Bulk | 1hr | | | | |
| HD under stress | 30min | | | | |

### 9.3 Duration Limits
| Duration | Status | Notes |
|----------|--------|-------|
| 1 hour | | |
| 2 hours | | |
| 4 hours | | |
| 8 hours | | |

### 9.4 Thermal Profile
| Temp Range | Throttle | Throughput Impact |
|------------|----------|-------------------|
| < 70°C | None | 100% |
| 70-75°C | | |
| 75-80°C | | |
| > 80°C | | |

---

## 10. Acceptance Criteria

### 10.1 Minimum Requirements
- [ ] 1-hour continuous operation with stable metrics
- [ ] HD video (1080p30) frame loss < 1% for 30 minutes
- [ ] Memory growth < 100MB over 1 hour
- [ ] No file descriptor leaks
- [ ] No orphan processes after test completion
- [ ] All 19 traffic types complete at least 4/5 runs (80% success)
- [ ] All 95 traffic type test results saved to history
- [ ] All 18 new profile JSON files created
- [ ] All 19 UI profiles visible in dropdown menu

### 10.2 Target Requirements
- [ ] 2-hour continuous operation stable
- [ ] 3x HD camera simulation stable for 1 hour
- [ ] Thermal throttling documented
- [ ] Resource monitoring automated
- [ ] All 19 traffic types complete 5/5 runs (100% success)
- [ ] Traffic type throughput variance < 20% across runs
- [ ] All 19 UI profiles execute 5/5 runs (100% success)
- [ ] All 95 UI profile test results saved to history

### 10.3 Stretch Goals
- [ ] 4+ hour continuous operation
- [ ] Mixed traffic scenarios validated
- [ ] Automated alerting for resource thresholds
- [ ] All traffic types pass with 0% variance
- [ ] All UI profiles pass with 0% variance

---

## 11. Deliverables

1. **Resource Profile Report**: CSV data and analysis of resource consumption
2. **HD Video Validation Report**: Frame loss, throughput, stability metrics
3. **Duration Limits Document**: Maximum stable test durations
4. **Thermal Profile**: Temperature vs performance curve
5. **Traffic Type Validation Report**: All 19 traffic types × 5 runs results with pass/fail summary
6. **Built-In Profile JSON Files**: 18 new profile files in `/public/profiles/`
7. **UI Profile Validation Report**: All 19 UI profiles × 5 runs results
8. **History Verification**: Screenshot/export showing all test results in history table
9. **Updated CLAUDE.md**: Document any discovered limits or recommendations

---

## 12. Timeline

| Phase | Duration | Focus |
|-------|----------|-------|
| Phase 1 | 2 hours | Resource baseline & profiling |
| Phase 2 | 3 hours | Duration limit testing (including segmented 4hr test) |
| Phase 3 | 3 hours | HD video validation |
| Phase 4 | 1 hour | Thermal stress testing |
| Phase 5 | 2.5 hours | Traffic type validation (19 types × 5 runs = 95 tests) |
| Phase 6 | 4 hours | Built-in profile creation & validation (19 profiles × 5 runs) |
| Analysis | 1 hour | Report generation |

**Total**: ~16.5 hours (can be split across sessions)

---

## 13. Execution Order (Recommended)

For optimal testing, execute phases in this order:

1. **Phase 6** (Built-In Profiles) - Create profile JSON files first (development work)
2. **Phase 1** (Resource Baseline) - Establish baseline metrics
3. **Phase 5** (Traffic Type Validation) - Validate all 19 traffic types work
4. **Phase 6 cont.** (Profile Validation) - Run each UI profile 5× after deployment
5. **Phase 3** (HD Video) - Primary focus per user requirements
6. **Phase 2** (Duration Limits) - Extended tests after profiles validated
7. **Phase 4** (Thermal Stress) - Run last as it pushes hardware limits

This order ensures:
- Profile JSON files created before deployment
- Baseline established before any stress testing
- All traffic types validated before using in profiles
- UI profiles tested after deployment
- HD video (primary use case) tested thoroughly
- Thermal stress doesn't affect subsequent tests
