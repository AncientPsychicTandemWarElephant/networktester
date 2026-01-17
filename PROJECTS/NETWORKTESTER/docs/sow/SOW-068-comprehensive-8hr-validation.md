# SOW-068: Comprehensive 8-Hour System Validation

## Overview

**Status**: DRAFT
**Priority**: HIGH
**Estimated Duration**: 8 hours real-world time
**Type**: Validation & Bug-Fix Session
**Prerequisites**: SOW-067 (bandwidth override) implemented

## Purpose

Conduct an exhaustive 8-hour validation session with all 4 channels connected to find bugs, validate stability, and ensure production readiness. This is **exploratory testing with real-time debugging** - issues found will be investigated and fixed during the session.

### Why 8 Hours?

| Duration | What It Reveals |
|----------|-----------------|
| 5 min | Basic functionality, obvious crashes |
| 30 min | Connection stability, resource leaks starting |
| 2 hr | Memory growth patterns, handle exhaustion |
| 4 hr | Long-duration drift, reconnection issues |
| 8 hr | Full stress endurance, rare edge cases |

Previous testing was limited to single-channel, short-duration tests. This session will:
1. Validate all 4 channels work simultaneously
2. Test all traffic types with real traffic flow
3. Find timing-related bugs that only appear over time
4. Verify fixes made since initial development
5. Identify performance degradation patterns

## Test Environment

```
┌─────────────────────────────────────────────────────────────────┐
│                    TEST NETWORK (100 Mbps Switch)               │
│                                                                 │
│  ┌──────────────┐                      ┌──────────────┐         │
│  │  CONTROLLER  │                      │    AGENT     │         │
│  │   (Pi 4)     │                      │   (Pi 5)     │         │
│  │              │                      │              │         │
│  │  eth0 DIAG ──┼──────────────────────┼── eth0       │         │
│  │  eth4 CH1  ──┼──────────────────────┼── 10.42.0.51 │         │
│  │  eth1 CH2  ──┼──────────────────────┼──            │         │
│  │  eth2 CH3  ──┼──────────────────────┼──            │         │
│  │  eth3 CH4  ──┼──────────────────────┼──            │         │
│  │              │                      │              │         │
│  │  10.0.0.40   │                      │  10.0.0.41   │         │
│  └──────────────┘                      └──────────────┘         │
└─────────────────────────────────────────────────────────────────┘

Channel IPs:
  DIAG: 10.42.0.40 (diagnostics/SSH)
  CH1:  10.42.0.50 (tether)
  CH2:  10.42.0.52
  CH3:  10.42.0.53
  CH4:  10.42.0.54
  Agent: 10.42.0.51
```

## Monitoring Strategy

### What to Watch

| Metric | How to Monitor | Red Flags |
|--------|---------------|-----------|
| **Memory** | `watch -n 30 free -m` on both Pis | RSS growing > 100MB/hr |
| **CPU** | `htop` or `top` | Sustained > 90% |
| **Temperature** | `vcgencmd measure_temp` (Pi) | > 80°C |
| **Processes** | `ps aux \| grep -E 'iperf3\|python'` | Zombie processes, orphans |
| **Connections** | `ss -tunap` | Connection leaks, TIME_WAIT buildup |
| **Disk** | `df -h` | Log files filling disk |
| **Network** | `ip -s link show` | Error/drop counters increasing |
| **Logs** | `journalctl -f -u kiosk-backend` | Exceptions, warnings |

### Log Collection Points

```bash
# Controller logs
journalctl -u kiosk-backend -f          # Backend service
tail -f /tmp/serve.log                   # Frontend server
cat /var/log/syslog | grep -i error      # System errors

# Agent logs
ssh ntrevean@10.0.0.41 "journalctl -f"   # Agent service
ssh ntrevean@10.0.0.41 "dmesg -w"        # Kernel messages (USB issues)

# Test-specific
curl http://localhost:3001/api/v1/load-test/status  # Current test state

# Temperature monitoring (run periodically)
vcgencmd measure_temp                    # Controller
ssh ntrevean@10.0.0.41 "vcgencmd measure_temp"  # Agent
```

### Baseline Capture (Run Before Each Phase)

```bash
#!/bin/bash
# baseline.sh - Capture system state
echo "=== $(date) ===" >> /tmp/baseline.log
echo "Memory:" >> /tmp/baseline.log
free -m >> /tmp/baseline.log
echo "Temperature:" >> /tmp/baseline.log
vcgencmd measure_temp >> /tmp/baseline.log
echo "Processes:" >> /tmp/baseline.log
ps aux | grep -E 'iperf3|python|uvicorn' >> /tmp/baseline.log
echo "Connections:" >> /tmp/baseline.log
ss -tunap | wc -l >> /tmp/baseline.log
echo "Network errors:" >> /tmp/baseline.log
ip -s link show eth1 eth2 eth3 eth4 | grep -E 'errors|dropped' >> /tmp/baseline.log
```

## Phase Schedule

### Overview

| Phase | Duration | Focus | Start Time |
|-------|----------|-------|------------|
| 0 | 15 min | Environment Setup & Baseline | T+0:00 |
| 1 | 45 min | Single-Channel Validation | T+0:15 |
| 2 | 90 min | Multi-Channel Combinations | T+1:00 |
| 3 | 90 min | Traffic Type Deep Dive | T+2:30 |
| 4 | 105 min | Long-Duration Stability | T+4:00 |
| 5 | 60 min | Edge Cases & Error Handling | T+5:45 |
| 6 | 75 min | Stress Test & Breaking Points | T+6:45 |
| -- | -- | Final Analysis & Report | T+8:00 |

**Total: 480 minutes = 8 hours exactly**

---

## Phase 0: Environment Setup & Baseline (15 min)

### Objectives
- Verify all hardware is connected and configured
- Capture baseline system state
- Start monitoring tools

### Checklist

```
□ SSH to Controller (10.0.0.40)
□ SSH to Agent (10.0.0.41)
□ Verify kiosk-backend running: curl http://localhost:3001/
□ Verify agent running: curl http://10.42.0.51:8080/api/v1/health
□ Verify all interfaces up:
    □ DIAG (eth0) - 10.42.0.40
    □ CH1 (eth4) - 10.42.0.50
    □ CH2 (eth1) - 10.42.0.52
    □ CH3 (eth2) - 10.42.0.53
    □ CH4 (eth3) - 10.42.0.54
□ Ping agent from each channel:
    □ ping -c 3 -I eth4 10.42.0.51
    □ ping -c 3 -I eth1 10.42.0.51
    □ ping -c 3 -I eth2 10.42.0.51
    □ ping -c 3 -I eth3 10.42.0.51
□ Check temperatures: vcgencmd measure_temp (both Pis)
□ Capture baseline (memory, processes, connections)
□ Start log monitoring in separate terminals
□ Clear old test results: rm -rf /home/ntrevean/networktester/data/results/*
```

### Expected State
- All 4 channels showing green checkmarks in Settings → Adapter Status
- Agent reachable from all channels
- Memory usage < 500MB on Controller, < 300MB on Agent
- Temperature < 60°C on both Pis
- No orphan iperf3 processes

---

## Phase 1: Single-Channel Validation (45 min)

### Objective
Verify each channel works independently with each traffic type.

### Test Matrix

| Test | CH1 | CH2 | CH3 | CH4 | Duration | Pass Criteria |
|------|-----|-----|-----|-----|----------|---------------|
| 1.1 | bulk-tcp | - | - | - | 60s | >90 Mbps |
| 1.2 | - | bulk-tcp | - | - | 60s | >90 Mbps |
| 1.3 | - | - | bulk-tcp | - | 60s | >90 Mbps |
| 1.4 | - | - | - | bulk-tcp | 60s | >90 Mbps |
| 1.5 | bulk-udp | - | - | - | 60s | >90 Mbps, <1% loss |
| 1.6 | bulk-tcp-bidir | - | - | - | 60s | ~45 Mbps each dir |
| 1.7 | video-4k30 | - | - | - | 60s | 25 Mbps ±5% |
| 1.8 | video-1080p30 | - | - | - | 60s | 5 Mbps ±10% |
| 1.9 | lidar-mid360 | - | - | - | 60s | 25 Mbps, <0.5% loss |
| 1.10 | lidar-vlp16 | - | - | - | 60s | 6.4 Mbps, <0.5% loss |
| 1.11 | rs485-standard | - | - | - | 30s | Response validation |
| 1.12 | rs485-fast | - | - | - | 30s | Response validation |

### How to Run

```bash
# Example: Test 1.1 - CH1 bulk-tcp
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "CH1 bulk-tcp",
      "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]
    }]
  }'

# Check status
curl http://localhost:3001/api/v1/load-test/status

# Watch logs
journalctl -u kiosk-backend -f --no-pager | grep -E 'CH|throughput|error'
```

### Document Findings Template

```markdown
### Test 1.X: [Description]
- **Time**: HH:MM
- **Channel**: CH X
- **Traffic Type**: xxx
- **Duration**: Xs
- **Result**: PASS/FAIL
- **Throughput**: X.X Mbps
- **Packet Loss**: X.X%
- **Issues**: None / [description]
- **Action Taken**: N/A / [fix applied]
```

### Red Flags to Watch
- Throughput significantly below expected
- iperf3 process not starting
- Connection refused errors
- Packet loss > 1% for TCP
- Test hangs (no progress updates)

---

## Phase 2: Multi-Channel Combinations (90 min)

### Objective
Verify multiple channels work simultaneously without interference.

### Test Matrix - Dual Channel (30 min)

| Test | CH1 | CH2 | CH3 | CH4 | Duration | Pass Criteria |
|------|-----|-----|-----|-----|----------|---------------|
| 2.1 | bulk-tcp | bulk-tcp | - | - | 120s | Each >85 Mbps |
| 2.2 | bulk-tcp | - | bulk-tcp | - | 120s | Each >85 Mbps |
| 2.3 | bulk-tcp | - | - | bulk-tcp | 120s | Each >85 Mbps |
| 2.4 | - | bulk-tcp | - | bulk-tcp | 120s | Each >85 Mbps |
| 2.5 | bulk-udp | bulk-udp | - | - | 120s | Each >85 Mbps, <1% loss |
| 2.6 | video-4k30 | bulk-tcp | - | - | 120s | Video 25±2, TCP >70 Mbps |

### Test Matrix - Triple Channel (30 min)

| Test | CH1 | CH2 | CH3 | CH4 | Duration | Pass Criteria |
|------|-----|-----|-----|-----|----------|---------------|
| 2.7 | bulk-tcp | bulk-tcp | bulk-tcp | - | 120s | Aggregate >100 Mbps (switch limit) |
| 2.8 | bulk-tcp | - | bulk-tcp | bulk-tcp | 120s | Aggregate >100 Mbps |
| 2.9 | video-4k30 | lidar-mid360 | bulk-tcp | - | 120s | Video 25±2, Lidar 25±2, TCP fills remainder |

### Test Matrix - All Four Channels (30 min)

| Test | CH1 | CH2 | CH3 | CH4 | Duration | Pass Criteria |
|------|-----|-----|-----|-----|----------|---------------|
| 2.10 | bulk-tcp | bulk-tcp | bulk-tcp | bulk-tcp | 180s | Aggregate ~100 Mbps, fair distribution |
| 2.11 | 25 Mbps | 25 Mbps | 25 Mbps | 25 Mbps | 180s | Each 25±2 Mbps, total 100 Mbps |
| 2.12 | video-4k30 | lidar-mid360 | rs485 | bulk-tcp | 180s | Each at expected rate, no interference |

### Key Questions to Answer
1. Does aggregate throughput match expected? (4 × 25 Mbps = 100 Mbps limited by switch)
2. Do channels interfere with each other?
3. Are there timing issues when starting multiple channels?
4. Does stopping one channel affect others?

### Observations to Record
- Time to start all channels
- Individual channel throughput when others are running
- Aggregate throughput
- Any error messages or warnings
- Memory/CPU increase during multi-channel tests

---

## Phase 3: Traffic Type Deep Dive (90 min)

### Objective
Thoroughly test each traffic type, especially those that had issues previously.

### 3.1 Video Traffic (30 min)

**Known Issues to Verify Fixed:**
- Video validation accuracy
- Frame timing consistency
- Quality metrics calculation

| Test | Config | Duration | Pass Criteria |
|------|--------|----------|---------------|
| 3.1.1 | video-1080p30 × 1 | 5 min | Stable 5 Mbps ±10% |
| 3.1.2 | video-1080p30 × 4 | 5 min | 20 Mbps aggregate ±10% |
| 3.1.3 | video-4k30 × 1 | 5 min | Stable 25 Mbps ±5% |
| 3.1.4 | video-4k30 × 2 | 5 min | 50 Mbps aggregate ±5% |
| 3.1.5 | video-4k60 × 1 | 5 min | Stable 40 Mbps ±5% |
| 3.1.6 | Mixed video types | 5 min | All streams at expected rates |

**Metrics to Check:**
- `framesReceived` vs `framesExpected`
- `qualityScore` > 0.95
- No decoder errors in logs

### 3.2 Lidar Traffic (30 min)

**Known Issues to Verify Fixed:**
- Packet loss at high data rates (MID-360)
- UDP buffer overflow
- Scan completeness validation

| Test | Config | Duration | Pass Criteria |
|------|--------|----------|---------------|
| 3.2.1 | lidar-vlp16 × 1 | 5 min | 6.4 Mbps, <0.5% loss |
| 3.2.2 | lidar-vlp16 × 4 | 5 min | 25.6 Mbps aggregate, <0.5% loss |
| 3.2.3 | lidar-mid360 × 1 | 5 min | 25 Mbps, <1% loss |
| 3.2.4 | lidar-mid360 × 2 | 5 min | 50 Mbps aggregate, <1% loss |
| 3.2.5 | lidar-os1-64 × 1 | 5 min | 38 Mbps, <2% loss |
| 3.2.6 | Mixed lidar types | 5 min | All sensors at expected rates |

**Pre-test Verification:**
```bash
# Verify UDP buffers are set on Agent
ssh ntrevean@10.0.0.41 "cat /proc/sys/net/core/rmem_max"
# Should be 8388608 (8MB)
```

**Metrics to Check:**
- `packetLossPercent` < threshold
- `scansComplete` vs `scansExpected`
- `outOfOrderPercent` < 0.1%

### 3.3 RS485 Traffic (20 min)

**Known Issues to Verify Fixed:**
- Response timeout handling
- Command/response correlation
- Fast polling stability

| Test | Config | Duration | Pass Criteria |
|------|--------|----------|---------------|
| 3.3.1 | rs485-standard × 1 | 3 min | 100% response rate, <50ms latency |
| 3.3.2 | rs485-standard × 4 | 3 min | All channels 100% response |
| 3.3.3 | rs485-fast × 1 | 3 min | >99% response rate, <20ms latency |
| 3.3.4 | rs485-fast × 4 | 3 min | All channels >99% response |
| 3.3.5 | RS485 + bulk-tcp | 5 min | RS485 latency unchanged |

**Metrics to Check:**
- `responsesReceived` vs `commandsSent`
- `avgLatencyMs` < 50ms for standard, < 20ms for fast
- No timeout errors

### 3.4 Bandwidth Override Tests (10 min)

**New Feature (SOW-067) Validation:**

| Test | Config | Pass Criteria |
|------|--------|---------------|
| 3.4.1 | CH1 bulk-tcp @ 25 Mbps | 25 Mbps ±5% |
| 3.4.2 | CH1 bulk-tcp @ 50 Mbps | 50 Mbps ±5% |
| 3.4.3 | CH1 bulk-tcp @ 75 Mbps | 75 Mbps ±5% |
| 3.4.4 | CH1 bulk-tcp @ 100 Mbps | 94-95 Mbps (link limit) |
| 3.4.5 | CH1+CH2 @ 50 Mbps each | 100 Mbps aggregate |
| 3.4.6 | All 4 @ 25 Mbps | 100 Mbps aggregate, fair distribution |

**API Call Example:**
```bash
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "25% test",
      "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]
    }]
  }'
```

**Phase 3 Total: 23 tests**

---

## Phase 4: Long-Duration Stability (105 min)

### Objective
Run extended tests to find timing-related bugs, memory leaks, and stability issues.

### 4.1 Single-Channel Endurance (25 min)

Run one channel continuously for 25 minutes:

```bash
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 1500,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "25min endurance",
      "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]
    }]
  }'
```

**Monitor During Test:**
- Memory every 5 minutes: `free -m`
- Temperature every 5 minutes: `vcgencmd measure_temp`
- Process count: `ps aux | grep iperf3 | wc -l` (should be 1)
- Throughput consistency (should not degrade)
- Log for errors: `journalctl -u kiosk-backend --since "25 minutes ago" | grep -i error`

**Pass Criteria:** Throughput variance <5%, memory growth <20MB, no errors

### 4.2 Four-Channel Endurance (25 min)

Run all four channels for 25 minutes:

```bash
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1", "port2", "port3", "port4"],
    "duration_seconds": 1500,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "4ch endurance",
      "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
        {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
        {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
        {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
      ]
    }]
  }'
```

**Watch For:**
- Aggregate throughput holding at 100 Mbps
- No individual channel dropping
- Memory growth on both Pis
- iperf3 process stability

**Pass Criteria:** Aggregate 100 Mbps ±5%, no channel drops, memory growth <30MB

### 4.3 Event Transition Endurance (30 min)

Run 30 event transitions to test start/stop cycling:

```bash
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1", "port2", "port3", "port4"],
    "duration_seconds": 1800,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "E01-CH1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 60, "name": "E02-CH2", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}]},
      {"time": 120, "name": "E03-CH3", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp"}]},
      {"time": 180, "name": "E04-CH4", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp"}]},
      {"time": 240, "name": "E05-CH1+2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 2", "trafficType": "bulk-tcp"}]},
      {"time": 300, "name": "E06-CH3+4", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]},
      {"time": 360, "name": "E07-CH1+3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}]},
      {"time": 420, "name": "E08-CH2+4", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]},
      {"time": 480, "name": "E09-CH1+2+3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}]},
      {"time": 540, "name": "E10-CH2+3+4", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]},
      {"time": 600, "name": "E11-ALL", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
      {"time": 660, "name": "E12-CH1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 50}]},
      {"time": 720, "name": "E13-CH2", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 50}]},
      {"time": 780, "name": "E14-CH1+2-UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 50}, {"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 50}]},
      {"time": 840, "name": "E15-Video", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]},
      {"time": 900, "name": "E16-Lidar", "channelConfigs": [{"channel": "CH 2", "trafficType": "lidar-mid360"}]},
      {"time": 960, "name": "E17-RS485", "channelConfigs": [{"channel": "CH 3", "trafficType": "rs485-standard"}]},
      {"time": 1020, "name": "E18-Mixed", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "lidar-mid360"}]},
      {"time": 1080, "name": "E19-AllTypes", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "lidar-mid360"}, {"channel": "CH 3", "trafficType": "rs485-standard"}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
      {"time": 1140, "name": "E20-Bidir", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp-bidir"}]},
      {"time": 1200, "name": "E21-CH1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
      {"time": 1260, "name": "E22-CH2", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
      {"time": 1320, "name": "E23-CH3", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
      {"time": 1380, "name": "E24-CH4", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
      {"time": 1440, "name": "E25-ALL-50", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
      {"time": 1500, "name": "E26-Video-x2", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "video-4k30"}]},
      {"time": 1560, "name": "E27-Lidar-x2", "channelConfigs": [{"channel": "CH 3", "trafficType": "lidar-mid360"}, {"channel": "CH 4", "trafficType": "lidar-mid360"}]},
      {"time": 1620, "name": "E28-Video+Lidar", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "video-4k30"}, {"channel": "CH 3", "trafficType": "lidar-mid360"}, {"channel": "CH 4", "trafficType": "lidar-mid360"}]},
      {"time": 1680, "name": "E29-ALL-25", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
      {"time": 1740, "name": "E30-Final", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }'
```

**Watch For:**
- Clean transitions (old iperf3 stopped before new starts)
- No orphan processes
- Event timing accuracy (±2 seconds)
- Plot updates correctly

**Pass Criteria:** All 30 transitions complete, 0 orphan processes, timing ±2s

### 4.4 Mixed Traffic Endurance (25 min)

Run realistic mixed traffic for 25 minutes:

```bash
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1", "port2", "port3", "port4"],
    "duration_seconds": 1500,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "Realistic mix",
      "channelConfigs": [
        {"channel": "CH 1", "trafficType": "video-4k30"},
        {"channel": "CH 2", "trafficType": "lidar-mid360"},
        {"channel": "CH 3", "trafficType": "rs485-standard"},
        {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
      ]
    }]
  }'
```

**Monitor:**
- All four traffic types maintaining expected characteristics
- No cross-talk or interference
- Stable metrics over time

**Pass Criteria:** All traffic types stable, no degradation over 25 min

### Stability Metrics Template

```markdown
### Long-Duration Test: [Name]
- **Duration**: X minutes
- **Start Memory**: Controller X MB, Agent X MB
- **End Memory**: Controller X MB, Agent X MB
- **Memory Growth**: X MB/hr
- **Start Temp**: Controller X°C, Agent X°C
- **End Temp**: Controller X°C, Agent X°C
- **Process Count Start/End**: X / X
- **Throughput Variance**: ±X%
- **Errors in Log**: X
- **Result**: STABLE / DEGRADING / FAILED
```

---

## Phase 5: Edge Cases & Error Handling (60 min)

### Objective
Test error conditions, recovery, and edge cases.

### 5.1 Start/Stop Rapid Cycling (15 min)

Test quick start/stop sequences:

| Test | Scenario | Pass Criteria |
|------|----------|---------------|
| 5.1.1 | Start then immediate stop | Clean stop, 0 orphan processes |
| 5.1.2 | Start, wait 5s, stop | Clean stop, partial results saved |
| 5.1.3 | Start, stop, start, stop (4x rapid) | No process accumulation |
| 5.1.4 | Start new test while previous running | Old test stops, new starts cleanly |

```bash
# Test 5.1.1: Start then immediate stop
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Quick", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]
  }'
curl -X POST 'http://localhost:3001/api/v1/load-test/stop'

# Verify no orphans
ps aux | grep iperf3 | grep -v grep | wc -l  # Should be 0
```

### 5.2 Mid-Test Cancel (15 min)

| Test | Scenario | Pass Criteria |
|------|----------|---------------|
| 5.2.1 | Cancel during single-channel | Immediate stop, results saved |
| 5.2.2 | Cancel during multi-channel | All channels stop within 2s |
| 5.2.3 | Cancel during event transition | Clean abort, no orphans |
| 5.2.4 | Cancel during traffic type switch | No orphan processes |

### 5.3 Connection Failure Simulation (15 min)

**Note**: These tests require manual intervention.

| Test | Scenario | Pass Criteria |
|------|----------|---------------|
| 5.3.1 | Unplug CH2 during 4-channel test | CH2 fails, others continue |
| 5.3.2 | Agent service restart mid-test | Test fails gracefully, can restart |
| 5.3.3 | Network switch power cycle | All channels fail, recover on restore |

### 5.4 Invalid Input Handling (15 min)

Test API error handling:

| Test | Input | Expected Response |
|------|-------|-------------------|
| 5.4.1 | Invalid channel "CH 99" | 400 or 422 error |
| 5.4.2 | Invalid traffic type "invalid" | 400 or 422 error |
| 5.4.3 | bandwidthMbps: 999999 | 422 validation error |
| 5.4.4 | duration_seconds: -100 | 400 or 422 error |

```bash
# Test 5.4.1: Invalid channel
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Invalid", "channelConfigs": [{"channel": "CH 99", "trafficType": "bulk-tcp"}]}]
  }'
# Expected: 400 or 422 error

# Test 5.4.2: Invalid traffic type
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Invalid", "channelConfigs": [{"channel": "CH 1", "trafficType": "invalid-type"}]}]
  }'
# Expected: 400 or 422 error

# Test 5.4.3: Bandwidth out of range
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Invalid", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 999999}]}]
  }'
# Expected: 422 validation error

# Test 5.4.4: Negative duration
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": -100,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Invalid", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]
  }'
# Expected: 400 or 422 error
```

**Phase 5 Total: 15 tests**

---

## Phase 6: Stress Test & Breaking Points (75 min)

### Objective
Push the system to its limits to find breaking points.

### 6.1 Aggregate Throughput Limits (25 min)

Test total throughput capacity:

| Test | Config | Duration | Pass Criteria |
|------|--------|----------|---------------|
| 6.1.1 | 4 × 25 Mbps | 5 min | 100 Mbps total (at switch limit) |
| 6.1.2 | 4 × 50 Mbps | 5 min | ~100 Mbps total (switch bottleneck) |
| 6.1.3 | 4 × 75 Mbps | 5 min | ~100 Mbps total, fair distribution |
| 6.1.4 | 4 × 100 Mbps | 5 min | ~100 Mbps total, packet drops logged |
| 6.1.5 | 2 × 100 Mbps | 5 min | ~100 Mbps total, 50/50 split |

**Questions to Answer:**
- Does the switch distribute bandwidth fairly?
- Are there packet drops at saturation?
- Does TCP back off properly?

### 6.2 CPU/Memory Stress (25 min)

Run high-overhead configurations:

| Test | Config | Duration | Monitor | Pass Criteria |
|------|--------|----------|---------|---------------|
| 6.2.1 | 4 × lidar-mid360 | 10 min | CPU on Agent | CPU <90%, no drops |
| 6.2.2 | 4 × video-4k30 | 10 min | Memory on Controller | Memory growth <50MB |
| 6.2.3 | Rapid event changes (10s intervals) | 5 min | Process count | 0 orphan processes |

### 6.3 Matrix Sweep Sample (25 min)

Run portions of the Matrix Sweep profile:

| Test | Profile Section | Duration | Pass Criteria |
|------|-----------------|----------|---------------|
| 6.3.1 | Phase 1 sample (4 events) | 5 min | All channels baseline OK |
| 6.3.2 | Phase 4 sample (4 events) | 10 min | Aggregate throughput stable |
| 6.3.3 | Phase 5 sample (5 events) | 10 min | All traffic types work |

```bash
# Test 6.3.1: Matrix Sweep Phase 1 sample
curl -X POST 'http://localhost:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1", "port2", "port3", "port4"],
    "duration_seconds": 300,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "CH1 @ 50%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
      {"time": 60, "name": "CH2 @ 50%", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
      {"time": 120, "name": "CH3 @ 50%", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
      {"time": 180, "name": "CH4 @ 50%", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
      {"time": 240, "name": "All @ 25%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]}
    ]
  }'
```

**Phase 6 Total: 11 tests**

---

## Bug Documentation Template

When issues are found, document using this template:

```markdown
## BUG-XXX: [Short Description]

**Found**: Phase X, Test X.X
**Time**: HH:MM
**Severity**: CRITICAL / HIGH / MEDIUM / LOW

### Symptoms
[What was observed]

### Expected Behavior
[What should have happened]

### Reproduction Steps
1. [Step 1]
2. [Step 2]
3. [Step 3]

### Logs/Evidence
```
[Relevant log output]
```

### Root Cause Analysis
[What caused the issue - if determined]

### Fix Applied
- [ ] Not yet
- [ ] Temporary workaround: [description]
- [ ] Permanent fix: [description]

### Verification
- [ ] Fix verified during session
- [ ] Needs follow-up testing

### Files Changed
- `path/to/file.py` - [what was changed]
```

---

## Session Summary Template

At the end of the 8-hour session, complete this summary:

```markdown
# SOW-068 Validation Session Summary

**Date**: YYYY-MM-DD
**Duration**: X hours Y minutes
**Operator**: [Name]

## Test Coverage

| Phase | Tests Planned | Tests Run | Pass | Fail | Skip |
|-------|---------------|-----------|------|------|------|
| 1. Single-Channel | 12 | | | | |
| 2. Multi-Channel | 12 | | | | |
| 3. Traffic Types | 23 | | | | |
| 4. Long-Duration | 4 | | | | |
| 5. Edge Cases | 15 | | | | |
| 6. Stress Test | 11 | | | | |
| **TOTAL** | **77** | | | | |

## Bugs Found

| Bug ID | Severity | Description | Fixed? |
|--------|----------|-------------|--------|
| BUG-001 | HIGH | [desc] | Yes/No |
| ... | | | |

## Key Findings

### What Works Well
1. [Finding]
2. [Finding]

### Issues Requiring Follow-Up
1. [Issue] - SOW-XXX
2. [Issue] - SOW-XXX

### Performance Baseline

| Metric | Value | Notes |
|--------|-------|-------|
| Single CH max throughput | X Mbps | |
| 4-CH aggregate throughput | X Mbps | |
| Memory growth rate | X MB/hr | |
| Event transition time | X ms | |
| Max temperature | X°C | |

## Recommendations

1. [Recommendation]
2. [Recommendation]

## Next Steps

- [ ] Create follow-up SOWs for unresolved issues
- [ ] Update documentation with findings
- [ ] Schedule next validation session
```

---

## Success Criteria

The validation session is successful if:

1. **Core Functionality**: All 4 channels can run simultaneously
2. **Traffic Types**: All supported traffic types work correctly
3. **Stability**: 25-minute tests complete without crashes
4. **Memory**: No significant memory leaks (< 50 MB/hr growth)
5. **Temperature**: Both Pis stay below 75°C throughout
6. **Recovery**: System recovers gracefully from errors
7. **Accuracy**: Throughput measurements within ±5% of expected

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Hardware failure during test | HIGH | Have spare cables, check connections |
| Pi overheating | MEDIUM | Monitor temps every 15 min, ensure ventilation |
| Test data fills disk | MEDIUM | Clear old results, monitor disk space |
| Lost SSH connection | LOW | Use tmux/screen for persistence |
| Power outage | LOW | Document progress frequently |

## Preparation Checklist

Before starting the 8-hour session:

- [ ] Both Pis powered and accessible via SSH
- [ ] All 4 USB-ETH adapters connected and recognized
- [ ] Network switch connected and powered
- [ ] SOW-067 (bandwidth override) implemented and tested
- [ ] Clear old test results to free disk space
- [ ] tmux/screen installed for persistent sessions
- [ ] This SOW document accessible during testing
- [ ] Notepad/doc ready for recording observations
- [ ] 8 hours of uninterrupted time available
- [ ] Verify Agent health endpoint: `curl http://10.42.0.51:8080/api/v1/health`

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
| 1.1 | 2026-01-14 | Claude | Fixed audit findings: timing (8h exact), test counts, test IDs, pass criteria, JSON payloads, temperature monitoring |
