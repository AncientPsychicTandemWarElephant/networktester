# Network Tester 8-Hour Validation Test Plan

**Version:** 2.0 (Revised based on multi-agent review)
**Last Updated:** 2026-01-16
**Hardware:** 3-channel Brix (100Mbps per channel), 1000Mbps tether to agent

---

## Executive Summary

This document outlines a comprehensive 8-hour test plan to validate all traffic types, metrics collection, plotting, and result persistence following recent refactoring. Testing is conducted via direct API calls mimicking frontend behavior.

## Hardware Configuration

| Component | Specification |
|-----------|---------------|
| Agent Pi | Raspberry Pi at 10.0.0.40 |
| Brix Device | 3-channel configuration |
| Channel Links | 100 Mbps each (CH1, CH2, CH3) |
| Tether Link | 1000 Mbps to agent |
| USB Bus Limit | ~280 Mbps aggregate (USB 2.0 shared) |
| Expected Max Per-Channel | 90-95 Mbps (protocol overhead) |

## Architecture

```
┌─────────────────┐     1000 Mbps      ┌─────────────────┐
│   Kiosk Backend │◄──────────────────►│   Agent Pi      │
│   Port 3001     │                    │   10.0.0.40     │
└─────────────────┘                    └────────┬────────┘
                                                │
                         ┌──────────────────────┼──────────────────────┐
                         │                      │                      │
                   100 Mbps                100 Mbps               100 Mbps
                         │                      │                      │
                   ┌─────▼─────┐          ┌─────▼─────┐          ┌─────▼─────┐
                   │   CH 1    │          │   CH 2    │          │   CH 3    │
                   └───────────┘          └───────────┘          └───────────┘
```

---

## API Reference (Corrected)

### Ports
| Service | Port |
|---------|------|
| Kiosk Backend | **3001** |
| Agent API | 8080 |
| Kiosk UI | 3000 |

### Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/health` | GET | System health |
| `/api/v1/devices/agent` | GET | Agent status (no /status suffix) |
| `/api/v1/devices/ports` | GET | Channel/port info |
| `/api/v1/load-test/start` | POST | Start load test |
| `/api/v1/load-test/{session_id}/metrics` | GET | Stream metrics (SSE) |
| `/api/v1/load-test/{session_id}/stop` | POST | Stop test (returns results) |

### Valid Traffic Types
```
bulk-tcp, bulk-udp, bulk-tcp-bidir, bulk-udp-bidir,
video-4k60, video-4k30, video-1080p60, video-1080p30, video-720p30,
lidar-vlp16, lidar-vlp32, lidar-os1-64, lidar-os1, lidar-mid360,
rs485-slow, rs485-standard, rs485-fast,
off
```

### Correct Request Schema
```json
{
  "test_method": "event-chunked",
  "duration_seconds": 60,
  "ports": ["port1", "port2", "port3"],
  "channel_configs": [
    {"channel": "CH 1", "trafficType": "bulk-tcp"}
  ],
  "events": [
    {"time": 0, "name": "Event Name", "channelConfigs": [...]}
  ]
}
```

---

## Test Isolation Protocol

**CRITICAL: Run before EACH test to ensure clean state**

```bash
# 1. Check for active sessions
ACTIVE=$(curl -s http://localhost:3001/api/v1/load-test/active 2>/dev/null | jq -r '.sessions // empty')
if [ -n "$ACTIVE" ]; then
  echo "WARNING: Active sessions found, stopping..."
  curl -s -X POST http://localhost:3001/api/v1/emergency-stop
  sleep 2
fi

# 2. Kill orphan iperf3 processes
ssh pi@10.0.0.40 "pkill -9 iperf3 2>/dev/null || true"

# 3. Verify clean state
IPERF_COUNT=$(ssh pi@10.0.0.40 "pgrep -c iperf3 2>/dev/null || echo 0")
if [ "$IPERF_COUNT" -gt 0 ]; then
  echo "ERROR: $IPERF_COUNT orphan iperf3 processes remain"
  exit 1
fi

echo "Clean state verified"
```

---

## Resource Monitoring Script

Save as `/tmp/monitor-resources.sh` and run in background during extended tests:

```bash
#!/bin/bash
# Resource monitoring during extended tests

DURATION=${1:-7200}  # 2 hours default
INTERVAL=30
LOG_FILE="/tmp/resource_monitor_$(date +%Y%m%d_%H%M%S).csv"

echo "timestamp,cpu_percent,memory_mb,fd_count,iperf3_procs,temp_c,net_rx_errors,net_tx_errors" > "$LOG_FILE"

# Get baseline
BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
FD_BASELINE=$( [ -n "$BACKEND_PID" ] && ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l || echo 0)
MEM_BASELINE=$(free -m | awk '/Mem:/ {print $3}')

echo "Baseline - FD: $FD_BASELINE, Memory: ${MEM_BASELINE}MB"
echo "Logging to: $LOG_FILE"

END_TIME=$((SECONDS + DURATION))
while [ $SECONDS -lt $END_TIME ]; do
    TS=$(date +%s)
    CPU=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)
    MEM_MB=$(free -m | awk '/Mem:/ {print $3}')

    BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
    FD_COUNT=$( [ -n "$BACKEND_PID" ] && ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l || echo 0)

    IPERF_COUNT=$(pgrep -c iperf3 2>/dev/null || echo 0)
    TEMP_C=$(($(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo 0) / 1000))

    # Network errors
    NET_RX_ERR=$(ip -s link show eth0 2>/dev/null | awk '/RX:/{getline; print $3}' || echo 0)
    NET_TX_ERR=$(ip -s link show eth0 2>/dev/null | awk '/TX:/{getline; print $3}' || echo 0)

    echo "$TS,$CPU,$MEM_MB,$FD_COUNT,$IPERF_COUNT,$TEMP_C,$NET_RX_ERR,$NET_TX_ERR" >> "$LOG_FILE"

    # Alert thresholds
    FD_GROWTH=$((FD_COUNT - FD_BASELINE))
    MEM_GROWTH=$((MEM_MB - MEM_BASELINE))

    [ $FD_GROWTH -gt 50 ] && echo "ALERT: FD growth $FD_GROWTH exceeds threshold"
    [ $MEM_GROWTH -gt 200 ] && echo "ALERT: Memory growth ${MEM_GROWTH}MB exceeds threshold"
    [ $TEMP_C -gt 75 ] && echo "ALERT: CPU temp ${TEMP_C}C - thermal throttling likely"
    [ $IPERF_COUNT -gt 10 ] && echo "ALERT: $IPERF_COUNT iperf3 processes - possible leak"

    sleep $INTERVAL
done

# Final analysis
echo ""
echo "=== Resource Analysis ==="
FD_FINAL=$(tail -1 "$LOG_FILE" | cut -d',' -f4)
MEM_FINAL=$(tail -1 "$LOG_FILE" | cut -d',' -f3)
echo "FD growth: $((FD_FINAL - FD_BASELINE)) (threshold: 50)"
echo "Memory growth: $((MEM_FINAL - MEM_BASELINE))MB (threshold: 200MB)"
echo "Log saved to: $LOG_FILE"
```

---

## PHASE 1: System Health Validation (30 minutes)

### Test 1.1: Agent Connectivity

```bash
curl -s http://localhost:3001/api/v1/devices/agent | jq
```

**Expected Response:**
```json
{
  "connected": true,
  "ip": "10.42.0.51",
  "pingMs": 1.23,
  "status": "healthy"
}
```

**Pass Criteria:**
- [ ] `connected` is `true`
- [ ] `pingMs` < 10ms
- [ ] HTTP status 200

---

### Test 1.2: Health Check with CPU Stats

```bash
curl -s http://localhost:3001/api/v1/health | jq
```

**Expected Response:**
```json
{
  "status": "healthy",
  "kiosk": {
    "cpu_temp": 45.5,
    "cpu_percent": 10.5,
    "memory_percent": 45.2
  }
}
```

**Pass Criteria:**
- [ ] `status` is `"healthy"`
- [ ] `kiosk.cpu_temp` is 30-75 (PASS), 76-85 (WARN), >85 (FAIL)
- [ ] `kiosk.cpu_percent` < 90%
- [ ] `kiosk.memory_percent` < 90%

---

### Test 1.3: Channel/Port Detection

```bash
curl -s http://localhost:3001/api/v1/devices/ports | jq
```

**Pass Criteria:**
- [ ] Returns `ports` array
- [ ] At least 3 ports detected for 3-channel Brix
- [ ] Each port has interface assignment

---

### Test 1.4: UDP Buffer Verification (Agent)

```bash
ssh pi@10.0.0.40 "sysctl net.core.rmem_max net.core.rmem_default"
```

**Pass Criteria:**
- [ ] `rmem_max` >= 8388608 (8MB)
- [ ] `rmem_default` >= 4194304 (4MB)

**If FAIL:** Run on agent:
```bash
sudo sysctl -w net.core.rmem_max=8388608
sudo sysctl -w net.core.rmem_default=4194304
```

---

### Test 1.5: Baseline Resource Snapshot

```bash
# Memory
MEM_BASELINE=$(free -m | awk '/Mem:/ {print $3}')
echo "Memory baseline: ${MEM_BASELINE}MB"

# File descriptors
BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
FD_BASELINE=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l)
echo "FD baseline: $FD_BASELINE"

# iperf3 processes (should be 0)
IPERF_COUNT=$(pgrep -c iperf3 2>/dev/null || echo 0)
echo "iperf3 processes: $IPERF_COUNT"

# Save for later comparison
echo "$MEM_BASELINE,$FD_BASELINE" > /tmp/resource_baseline.txt
```

**Pass Criteria:**
- [ ] Memory baseline recorded
- [ ] FD baseline recorded
- [ ] iperf3 process count is 0

---

## PHASE 2: Traffic Type Validation (4 hours)

### Test 2.1.1: Single Channel Bulk TCP (TX)

```bash
# Clean state
pkill -9 iperf3 2>/dev/null || true

SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "Bulk TCP TX", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

echo "Session: $SESSION"

# Capture metrics for 60 seconds
timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_1_1.jsonl

# Analyze
AVG_THROUGHPUT=$(cat /tmp/metrics_2_1_1.jsonl | jq -s '[.[].liveMetrics[]?.tx_bps // 0] | add / length / 1000000' 2>/dev/null)
echo "Average throughput: ${AVG_THROUGHPUT} Mbps"
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | >= 90 Mbps | 85-90 Mbps | < 85 Mbps |
| Packet Loss | 0% | < 0.1% | >= 0.1% |

---

### Test 2.1.2: Multi-Channel Bulk TCP (3 Channels)

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 120,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"},
      {"channel": "CH 3", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "3-Channel TCP", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "bulk-tcp"}
      ]}
    ]
  }' | jq -r '.session_id')

timeout 125 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_1_2.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Per-channel | >= 85 Mbps each | 75-85 Mbps | < 75 Mbps |
| Aggregate | >= 255 Mbps | 225-255 Mbps | < 225 Mbps |
| USB Saturation | N/A | Aggregate ~280 Mbps (USB limit) | N/A |

---

### Test 2.1.3: USB Bus Saturation Test

**Purpose:** Document maximum achievable aggregate throughput limited by USB 2.0 bus.

```bash
# Request 100 Mbps per channel (300 Mbps total, exceeds USB 2.0 ~280 Mbps)
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1", "port2", "port3"],
    "bandwidth_target": {"value": 100, "unit": "mbps"},
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"},
      {"channel": "CH 3", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "USB Saturation", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "bulk-tcp"},
        {"channel": "CH 3", "trafficType": "bulk-tcp"}
      ]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_usb_sat.jsonl

# Document actual achieved throughput
echo "USB Bus Saturation Results:"
cat /tmp/metrics_usb_sat.jsonl | tail -10 | jq '.liveMetrics'
```

**Pass Criteria:**
- [ ] System remains stable (no crashes)
- [ ] Document actual aggregate throughput achieved (expected ~280 Mbps)
- [ ] No channel drops below 70 Mbps under contention

---

### Test 2.2.1: Bulk UDP

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-udp"}],
    "events": [
      {"time": 0, "name": "Bulk UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_2_1.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | >= 90 Mbps | 85-90 Mbps | < 85 Mbps |
| Jitter | < 5ms | 5-10ms | > 10ms |
| Packet Loss | < 0.5% | 0.5-1% | > 1% |

---

### Test 2.3.1: Bidirectional TCP

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp-bidir"}],
    "events": [
      {"time": 0, "name": "Bidir TCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp-bidir"}]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_3_1.jsonl

# Verify both TX and RX present
echo "TX samples:"
cat /tmp/metrics_2_3_1.jsonl | jq '.liveMetrics[]?.tx_bps' | head -5
echo "RX samples:"
cat /tmp/metrics_2_3_1.jsonl | jq '.liveMetrics[]?.rx_bps' | head -5
```

**Pass Criteria:**
- [ ] Both TX and RX metrics present
- [ ] TX throughput >= 45 Mbps (half-duplex expectation)
- [ ] RX throughput >= 45 Mbps

---

### Test 2.4.1: Video 4K30 Stream

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 120,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "video-4k30"}],
    "events": [
      {"time": 0, "name": "4K30 Video", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]}
    ]
  }' | jq -r '.session_id')

timeout 125 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_4_1.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | 23-27 Mbps (target 25) | 20-23 or 27-30 Mbps | < 20 or > 30 Mbps |
| Jitter | < 10ms | 10-20ms | > 20ms |
| Stability | Variance < 10% | Variance 10-20% | Variance > 20% |

---

### Test 2.4.2: Multi-Camera Simulation

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 180,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "video-1080p60"},
      {"channel": "CH 3", "trafficType": "video-720p30"}
    ],
    "events": [
      {"time": 0, "name": "Multi-Camera", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "video-4k30"},
        {"channel": "CH 2", "trafficType": "video-1080p60"},
        {"channel": "CH 3", "trafficType": "video-720p30"}
      ]}
    ]
  }' | jq -r '.session_id')

timeout 185 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_4_2.jsonl
```

**Pass Criteria:**
- [ ] CH 1: ~25 Mbps (4K30)
- [ ] CH 2: ~12 Mbps (1080p60)
- [ ] CH 3: ~5 Mbps (720p30)
- [ ] Total: ~42 Mbps aggregate
- [ ] All streams stable (variance < 15%)

---

### Test 2.5.1: LiDAR VLP-16

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}],
    "events": [
      {"time": 0, "name": "VLP-16", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_5_1.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | 6.0-6.8 Mbps | 5.5-6.0 or 6.8-7.2 Mbps | Outside range |
| Packet Loss | < 0.5% | 0.5-1.0% | > 1.0% |
| Jitter | < 2ms | 2-5ms | > 5ms |

---

### Test 2.5.2: LiDAR MID-360

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "lidar-mid360"}],
    "events": [
      {"time": 0, "name": "MID-360", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-mid360"}]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_5_2.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Throughput | 23-27 Mbps (target 25) | 20-23 Mbps | < 20 Mbps |
| Packet Loss | < 1.5% | 1.5-2.5% | > 2.5% |
| Scan Loss | < 1% | 1-5% | > 5% |

---

### Test 2.6.1: RS-485 Standard

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "rs485-standard"}],
    "events": [
      {"time": 0, "name": "RS485 Std", "channelConfigs": [{"channel": "CH 1", "trafficType": "rs485-standard"}]}
    ]
  }' | jq -r '.session_id')

timeout 65 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_2_6_1.jsonl
```

**Pass Criteria:**
- [ ] Low-rate traffic stable
- [ ] Packet timing consistent
- [ ] No dropped packets

---

## PHASE 3: Complex Scenario Testing (2 hours)

### Test 3.1: Segment Transitions

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 180,
    "ports": ["port1", "port2"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "bulk-tcp"}
    ],
    "events": [
      {"time": 0, "name": "Segment 1 - Low", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp", "targetMbps": 50},
        {"channel": "CH 2", "trafficType": "bulk-tcp", "targetMbps": 50}
      ]},
      {"time": 60, "name": "Segment 2 - High/Low", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp", "targetMbps": 95},
        {"channel": "CH 2", "trafficType": "bulk-tcp", "targetMbps": 25}
      ]},
      {"time": 120, "name": "Segment 3 - Low/High", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp", "targetMbps": 25},
        {"channel": "CH 2", "trafficType": "bulk-tcp", "targetMbps": 95}
      ]}
    ]
  }' | jq -r '.session_id')

timeout 185 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_3_1.jsonl
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Transition time | < 3s to new rate | 3-5s | > 5s |
| Throughput variance during transition | < 20% | 20-30% | > 30% |
| Metric gaps | None | 1-2 gaps | > 2 gaps |

---

### Test 3.2: Mixed Traffic Types

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 120,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "video-1080p30"},
      {"channel": "CH 3", "trafficType": "lidar-vlp16"}
    ],
    "events": [
      {"time": 0, "name": "Mixed Traffic", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "video-1080p30"},
        {"channel": "CH 3", "trafficType": "lidar-vlp16"}
      ]}
    ]
  }' | jq -r '.session_id')

timeout 125 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_3_2.jsonl
```

**Pass Criteria:**
- [ ] CH 1 (bulk-tcp): >= 85 Mbps
- [ ] CH 2 (video): ~8 Mbps stable
- [ ] CH 3 (lidar): ~6.4 Mbps stable
- [ ] No interference between traffic types

---

### Test 3.3: Extended Stability Test (2 hours)

**Start resource monitoring first:**
```bash
# In terminal 1: Start resource monitor
chmod +x /tmp/monitor-resources.sh
/tmp/monitor-resources.sh 7200 &
MONITOR_PID=$!
echo "Monitor PID: $MONITOR_PID"
```

**Run extended test:**
```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 7200,
    "ports": ["port1", "port2", "port3"],
    "channel_configs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp"},
      {"channel": "CH 2", "trafficType": "video-4k30"},
      {"channel": "CH 3", "trafficType": "lidar-mid360"}
    ],
    "events": [
      {"time": 0, "name": "2hr Stability", "channelConfigs": [
        {"channel": "CH 1", "trafficType": "bulk-tcp"},
        {"channel": "CH 2", "trafficType": "video-4k30"},
        {"channel": "CH 3", "trafficType": "lidar-mid360"}
      ]}
    ]
  }' | jq -r '.session_id')

echo "2-hour stability test started: $SESSION"
echo "Monitor progress with: tail -f /tmp/resource_monitor_*.csv"
```

**Pass Criteria (Enhanced):**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Memory growth | < 50 MB | 50-100 MB | > 100 MB |
| FD growth | < 10 | 10-30 | > 30 |
| CPU temp | < 75C | 75-80C | > 80C (throttling) |
| Orphan iperf3 | 0 | 1-2 | > 2 |
| Throughput variance | < 10% | 10-15% | > 15% |
| Metric gaps | 0 | 1-3 | > 3 |

---

## PHASE 4: Metrics & Plot Validation (1 hour)

### Test 4.1: Metrics Stream Format

```bash
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 30,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "Metrics Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

timeout 35 curl -N http://localhost:3001/api/v1/load-test/$SESSION/metrics > /tmp/metrics_4_1.jsonl

# Validate format
echo "=== Sample metric entry ==="
head -3 /tmp/metrics_4_1.jsonl | jq

echo "=== Required fields check ==="
FIRST=$(head -1 /tmp/metrics_4_1.jsonl)
echo "$FIRST" | jq 'has("sessionId", "status", "elapsedSeconds", "totalSeconds")'
```

**Pass Criteria:**
- [ ] All entries are valid JSON
- [ ] Contains: `sessionId`, `status`, `elapsedSeconds`, `totalSeconds`
- [ ] `elapsedSeconds` increases monotonically
- [ ] No malformed entries

---

### Test 4.2: Data Point Interval

```bash
# Calculate intervals
cat /tmp/metrics_4_1.jsonl | jq -s '
  [.[0:-1], .[1:]] | transpose |
  map((.[1].elapsedSeconds - .[0].elapsedSeconds)) |
  {
    min: min,
    max: max,
    avg: (add / length),
    count: length
  }
'
```

**Pass Criteria:**
| Metric | PASS | WARN | FAIL |
|--------|------|------|------|
| Interval avg | 0.8-1.2s | 0.5-0.8 or 1.2-1.5s | Outside range |
| Max gap | < 3s | 3-5s | > 5s |
| Point count | ~30 for 30s test | 25-35 | < 25 |

---

### Test 4.3: Data Ordering Validation

```bash
# Verify timestamps are sequential
ORDERED=$(cat /tmp/metrics_4_1.jsonl | jq -s '
  . as $data |
  reduce range(1; length) as $i (
    true;
    . and ($data[$i].elapsedSeconds >= $data[$i-1].elapsedSeconds)
  )
')
echo "Data properly ordered: $ORDERED"
```

**Pass Criteria:**
- [ ] Output is `true`

---

## PHASE 5: Result Persistence (30 minutes)

### Test 5.1: Stop Returns Results

```bash
# Run short test
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 15,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "Results Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 20

# Stop and get results
RESULTS=$(curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION/stop)
echo "$RESULTS" | jq
```

**Pass Criteria:**
- [ ] Returns JSON with results
- [ ] Contains channel metrics
- [ ] Contains duration/timestamps

---

### Test 5.2: Database Persistence

```bash
# Check SQLite on agent
ssh pi@10.0.0.40 "sqlite3 /var/lib/networktester/results.db 'SELECT COUNT(*) FROM test_results;'"
```

**Pass Criteria:**
- [ ] Query succeeds
- [ ] Recent tests present in database

---

## PHASE 6: Error Handling & Edge Cases (1 hour)

### Test 6.1: Test Cancellation

```bash
# Start long test
SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 300,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "Cancel Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 10

# Cancel
STOP_RESULT=$(curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION/stop)
echo "Stop result:"
echo "$STOP_RESULT" | jq '.status'

# Verify cleanup
sleep 2
IPERF_COUNT=$(pgrep -c iperf3 2>/dev/null || echo 0)
echo "Remaining iperf3 processes: $IPERF_COUNT"
```

**Pass Criteria:**
- [ ] Stop completes within 5 seconds
- [ ] Status shows "stopped" or "cancelled"
- [ ] No orphan iperf3 processes

---

### Test 6.2: Invalid Configuration

```bash
# Invalid channel
curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 10,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 99", "trafficType": "bulk-tcp"}],
    "events": []
  }'
```

**Pass Criteria:**
- [ ] Returns HTTP 400 or 422
- [ ] Error message explains issue

---

### Test 6.3: Invalid Traffic Type

```bash
curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 10,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "invalid-type"}],
    "events": []
  }'
```

**Pass Criteria:**
- [ ] Returns HTTP 400 or 422
- [ ] Error mentions valid traffic types

---

### Test 6.4: Concurrent Test Prevention

```bash
# Start first test
SESSION1=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "First", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }' | jq -r '.session_id')

sleep 2

# Try to start second
SECOND_RESPONSE=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 60,
    "ports": ["port2"],
    "channel_configs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}],
    "events": [
      {"time": 0, "name": "Second", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}]}
    ]
  }')

echo "Second test response:"
echo "$SECOND_RESPONSE" | jq

# Cleanup
curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION1/stop > /dev/null
```

**Pass Criteria:**
- [ ] Second test rejected with 409 Conflict OR queued
- [ ] First test unaffected

---

### Test 6.5: Boundary Values

```bash
# Zero duration
echo "Testing zero duration..."
curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 0,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": []
  }' | jq '.detail // .error // "No error returned"'

# Empty ports
echo "Testing empty ports..."
curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 10,
    "ports": [],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": []
  }' | jq '.detail // .error // "No error returned"'

# Empty events
echo "Testing empty events..."
curl -s -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "test_method": "event-chunked",
    "duration_seconds": 10,
    "ports": ["port1"],
    "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
    "events": []
  }' | jq '.detail // .error // .session_id'
```

**Pass Criteria:**
- [ ] Zero duration: Returns validation error
- [ ] Empty ports: Returns validation error
- [ ] Empty events: Either error or uses channel_configs defaults

---

### Test 6.6: Rapid Start/Stop

```bash
echo "Running 10 rapid start/stop cycles..."
ERRORS=0
for i in {1..10}; do
  SESSION=$(curl -s -X POST http://localhost:3001/api/v1/load-test/start \
    -H "Content-Type: application/json" \
    -d '{
      "test_method": "event-chunked",
      "duration_seconds": 60,
      "ports": ["port1"],
      "channel_configs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}],
      "events": [{"time": 0, "name": "Rapid", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]
    }' | jq -r '.session_id // "ERROR"')

  if [ "$SESSION" = "ERROR" ]; then
    ((ERRORS++))
  else
    curl -s -X POST http://localhost:3001/api/v1/load-test/$SESSION/stop > /dev/null
  fi
  sleep 0.5
done

echo "Errors: $ERRORS/10"

# Verify no orphans
sleep 2
IPERF_COUNT=$(pgrep -c iperf3 2>/dev/null || echo 0)
echo "Orphan iperf3: $IPERF_COUNT"
```

**Pass Criteria:**
- [ ] < 2 errors out of 10 cycles
- [ ] 0 orphan iperf3 processes after completion

---

## Final Resource Check

Run after all tests complete:

```bash
# Compare to baseline
read MEM_BASELINE FD_BASELINE < /tmp/resource_baseline.txt

MEM_FINAL=$(free -m | awk '/Mem:/ {print $3}')
BACKEND_PID=$(pgrep -f 'uvicorn.*kiosk-backend' | head -1)
FD_FINAL=$(ls /proc/$BACKEND_PID/fd 2>/dev/null | wc -l)
IPERF_FINAL=$(pgrep -c iperf3 2>/dev/null || echo 0)

echo "=== Final Resource Report ==="
echo "Memory: ${MEM_BASELINE}MB -> ${MEM_FINAL}MB (growth: $((MEM_FINAL - MEM_BASELINE))MB)"
echo "File descriptors: ${FD_BASELINE} -> ${FD_FINAL} (growth: $((FD_FINAL - FD_BASELINE)))"
echo "Orphan iperf3: $IPERF_FINAL"

# Pass/fail
MEM_GROWTH=$((MEM_FINAL - MEM_BASELINE))
FD_GROWTH=$((FD_FINAL - FD_BASELINE))

[ $MEM_GROWTH -lt 200 ] && echo "Memory: PASS" || echo "Memory: FAIL (>${MEM_GROWTH}MB)"
[ $FD_GROWTH -lt 50 ] && echo "FD: PASS" || echo "FD: FAIL (>$FD_GROWTH)"
[ $IPERF_FINAL -eq 0 ] && echo "Orphans: PASS" || echo "Orphans: FAIL ($IPERF_FINAL)"
```

---

## Test Execution Checklist

```
Date: _______________
Tester: _______________

Phase 1 - System Health (30 min)
[ ] 1.1 Agent Connectivity     Pass/Fail  pingMs: ___
[ ] 1.2 Health Check           Pass/Fail  CPU: ___C
[ ] 1.3 Channel Detection      Pass/Fail  Channels: ___
[ ] 1.4 UDP Buffer             Pass/Fail  rmem_max: ___
[ ] 1.5 Baseline Resources     Recorded   MEM: ___ FD: ___

Phase 2 - Traffic Types (4 hours)
[ ] 2.1.1 Single TCP TX        Pass/Fail  Mbps: ___
[ ] 2.1.2 Multi-Channel TCP    Pass/Fail  Aggregate: ___
[ ] 2.1.3 USB Saturation       Documented Max: ___
[ ] 2.2.1 Bulk UDP             Pass/Fail  Jitter: ___ms
[ ] 2.3.1 Bidirectional TCP    Pass/Fail  TX: ___ RX: ___
[ ] 2.4.1 Video 4K30           Pass/Fail  Mbps: ___
[ ] 2.4.2 Multi-Camera         Pass/Fail  Total: ___
[ ] 2.5.1 LiDAR VLP-16         Pass/Fail  Loss: ___%
[ ] 2.5.2 LiDAR MID-360        Pass/Fail  Loss: ___%
[ ] 2.6.1 RS-485 Standard      Pass/Fail

Phase 3 - Complex Scenarios (2 hours)
[ ] 3.1 Segment Transitions    Pass/Fail  Transition: ___s
[ ] 3.2 Mixed Traffic          Pass/Fail
[ ] 3.3 Extended Stability     Pass/Fail  Duration: ___hrs

Phase 4 - Metrics (1 hour)
[ ] 4.1 Format Validation      Pass/Fail
[ ] 4.2 Interval Check         Pass/Fail  Avg: ___s
[ ] 4.3 Data Ordering          Pass/Fail

Phase 5 - Persistence (30 min)
[ ] 5.1 Stop Returns Results   Pass/Fail
[ ] 5.2 Database Check         Pass/Fail  Records: ___

Phase 6 - Error Handling (1 hour)
[ ] 6.1 Cancellation           Pass/Fail  Orphans: ___
[ ] 6.2 Invalid Channel        Pass/Fail
[ ] 6.3 Invalid Traffic Type   Pass/Fail
[ ] 6.4 Concurrent Prevention  Pass/Fail
[ ] 6.5 Boundary Values        Pass/Fail
[ ] 6.6 Rapid Start/Stop       Pass/Fail  Errors: ___

Final Resources
[ ] Memory growth < 200MB      Pass/Fail  Growth: ___MB
[ ] FD growth < 50             Pass/Fail  Growth: ___
[ ] No orphan processes        Pass/Fail  Count: ___

OVERALL: ___ / 28 tests passed
```

---

## Known Limitations

1. **USB 2.0 Bus Limit:** ~280 Mbps aggregate across all USB-ETH adapters
2. **100 Mbps Links:** Max ~95 Mbps per channel due to protocol overhead
3. **1-second Intervals:** Sub-second variations not captured
4. **SOW-055 Cooldown:** 5-second cooldown for RX metrics after TX stops
5. **3-Channel Hardware:** Tests designed for 3-channel Brix (CH 1-3 only)
