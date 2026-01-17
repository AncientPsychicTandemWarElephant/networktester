# SOW-058: API Integration Testing & Troubleshooting

## Overview

**Status**: IN PROGRESS
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Agent API, Kiosk Backend API, Network Configuration
**Dependencies**: All previous SOWs

## Problem Statement

After deployment, the system may experience connectivity issues between:
1. Controller (kiosk-backend) and Agent
2. Frontend and Backend
3. Test network interfaces

This SOW provides:
1. A systematic troubleshooting checklist
2. API-level integration tests (no Puppeteer/browser automation)
3. Validation of all major functions via curl/HTTP

## Part 1: Troubleshooting Checklist

### 1.1 Network Connectivity Matrix

| Source | Destination | IP | Port | Protocol | Test Command |
|--------|-------------|-----|------|----------|--------------|
| Controller | Agent (test network) | 10.42.0.51 | 8080 | HTTP | `curl http://10.42.0.51:8080/api/v1/health` |
| Controller | Agent (mgmt network) | 10.0.0.41 | 8080 | HTTP | `curl http://10.0.0.41:8080/api/v1/health` |
| Local | Kiosk Backend | 10.0.0.40 | 3001 | HTTP | `curl http://10.0.0.40:3001/api/v1/health` |
| Local | Kiosk UI | 10.0.0.40 | 3000 | HTTP | `curl http://10.0.0.40:3000/` |

### 1.2 Service Status Checks

```bash
# On Controller Pi (10.0.0.40)
ssh ntrevean@10.0.0.40 "ps aux | grep -E 'uvicorn|python.*serve' | grep -v grep"

# On Agent Pi (10.0.0.41)
ssh ntrevean@10.0.0.41 "ps aux | grep uvicorn | grep -v grep"
```

### 1.3 Common Issues & Fixes

| Issue | Symptom | Fix |
|-------|---------|-----|
| Agent eth0 no IP | "Agent disconnected" in UI | `sudo ip addr add 10.42.0.51/24 dev eth0` |
| Agent service not running | Health endpoint 404/timeout | Start uvicorn manually |
| Missing Python packages | Import errors in logs | `pip install --break-system-packages <pkg>` |
| Port already in use | "Address already in use" | `sudo lsof -i :8080` then kill process |

### 1.4 Quick Recovery Commands

```bash
# Fix Agent IP (temporary - lost on reboot)
ssh ntrevean@10.0.0.41 "sudo ip addr add 10.42.0.51/24 dev eth0"

# Start Agent service
ssh ntrevean@10.0.0.41 "cd ~/networktester/packages/agent && nohup python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8080 > /tmp/agent.log 2>&1 &"

# Start Kiosk Backend
ssh ntrevean@10.0.0.40 "cd ~/networktester/packages/kiosk-backend && nohup python3 -m uvicorn src.main:app --host 0.0.0.0 --port 3001 > /tmp/kiosk-backend.log 2>&1 &"

# Full system reboot
ssh ntrevean@10.0.0.40 "sudo reboot"
ssh ntrevean@10.0.0.41 "sudo reboot"
```

## Part 2: API Integration Tests

### Test Categories

| Category | Endpoint Base | Description |
|----------|---------------|-------------|
| Health | `/api/v1/health` | System health and connectivity |
| Devices | `/api/v1/devices` | Device detection and status |
| Load Test | `/api/v1/load-test` | Load testing functions |
| iperf3 | `/api/v1/iperf3` | iperf3 server management |
| Config | `/api/v1/config` | System configuration |

### 2.1 Health & Connectivity Tests

```bash
# Test 1: Backend Health
curl -s http://10.0.0.40:3001/api/v1/health | jq .
# Expected: status="healthy" or "degraded", agent.status="connected"

# Test 2: Agent Health (via Backend)
curl -s http://10.0.0.40:3001/api/v1/health | jq '.agent'
# Expected: status="connected", api_version="1.0.0"

# Test 3: Agent Direct Health
curl -s http://10.42.0.51:8080/api/v1/health | jq .
# Expected: status="healthy", iperf3.available_ports=[5201-5210]
```

### 2.2 Device Detection Tests

```bash
# Test 4: Scan for devices
curl -s http://10.0.0.40:3001/api/v1/devices/scan | jq .
# Expected: List of discovered devices

# Test 5: Get known devices
curl -s http://10.0.0.40:3001/api/v1/devices | jq .
# Expected: Array of device objects
```

### 2.3 iperf3 Server Tests

```bash
# Test 6: Get iperf3 status
curl -s http://10.42.0.51:8080/api/v1/iperf3/status | jq .
# Expected: servers=[], available_ports=[5201-5210]

# Test 7: Start iperf3 server
curl -s -X POST http://10.42.0.51:8080/api/v1/iperf3/start \
  -H "Content-Type: application/json" \
  -d '{"port": 5201}' | jq .
# Expected: {"port": 5201, "pid": <number>}

# Test 8: Stop iperf3 server
curl -s -X POST http://10.42.0.51:8080/api/v1/iperf3/stop \
  -H "Content-Type: application/json" \
  -d '{"port": 5201}' | jq .
# Expected: {"port": 5201, "stopped": true}

# Test 9: SOW-055 One-shot server
curl -s -X POST http://10.42.0.51:8080/api/v1/iperf3/start-oneshot \
  -H "Content-Type: application/json" \
  -d '{"port": 5202, "duration": 10}' | jq .
# Expected: {"server_id": "<uuid>", "port": 5202, "status": "listening"}
```

### 2.4 Load Test API Tests

```bash
# Test 10: Start a simple load test (bulk-tcp, 10 seconds)
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [
      {
        "time": 0,
        "name": "Start",
        "channelConfigs": [
          {"channel": "CH 1", "trafficType": "bulk-tcp"}
        ]
      }
    ]
  }' | jq .
# Expected: {"session_id": "<uuid>", "status": "started"}

# Test 11: Poll test status
curl -s "http://10.0.0.40:3001/api/v1/load-test/status/<session_id>" | jq .
# Expected: Test progress with throughput metrics

# Test 12: Stop test
curl -s -X POST "http://10.0.0.40:3001/api/v1/load-test/stop/<session_id>" | jq .
# Expected: {"status": "stopped"}
```

### 2.5 Traffic Type Tests

```bash
# Test 13: Bulk TCP test
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 5,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "TCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]
  }' | jq .

# Test 14: Bulk UDP test
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 5,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}]
  }' | jq .

# Test 15: Lidar simulation test (VLP-16)
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 5,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Lidar", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}]
  }' | jq .
```

### 2.6 Multi-Channel Tests

```bash
# Test 16: Two-channel simultaneous test
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1", "port2"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [
      {
        "time": 0,
        "name": "Dual",
        "channelConfigs": [
          {"channel": "CH 1", "trafficType": "bulk-tcp"},
          {"channel": "CH 2", "trafficType": "bulk-tcp"}
        ]
      }
    ]
  }' | jq .
```

### 2.7 SOW-055 RX Metrics Tests

```bash
# Test 17: Verify RX metrics in test results
# Run a test and check for rxMetrics in the response
curl -s -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "RX-Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]
  }'

# Then poll status and check for cooldown state and rxMetrics
# Expected: current_segment.state="cooldown" during cooldown phase
# Expected: segments[N].channels[M].rxMetrics present after cooldown
```

## Part 3: Automated Test Script

### test-api-integration.sh

```bash
#!/bin/bash
# API Integration Test Suite for NetworkTester
# Run from local machine with access to both Pis

BACKEND="http://10.0.0.40:3001"
AGENT="http://10.42.0.51:8080"
PASS=0
FAIL=0

test_endpoint() {
    local name="$1"
    local url="$2"
    local expected="$3"

    response=$(curl -s --connect-timeout 5 "$url" 2>&1)
    if echo "$response" | grep -q "$expected"; then
        echo "[PASS] $name"
        ((PASS++))
    else
        echo "[FAIL] $name"
        echo "       Expected: $expected"
        echo "       Got: $response"
        ((FAIL++))
    fi
}

echo "=== NetworkTester API Integration Tests ==="
echo ""

# Health Tests
echo "--- Health & Connectivity ---"
test_endpoint "Backend Health" "$BACKEND/api/v1/health" '"status"'
test_endpoint "Agent Health (direct)" "$AGENT/api/v1/health" '"status":"healthy"'

# iperf3 Tests
echo ""
echo "--- iperf3 Server Management ---"
test_endpoint "iperf3 Status" "$AGENT/api/v1/iperf3/status" '"available_ports"'

# Start/Stop Test
echo ""
echo "--- Load Test API ---"
SESSION=$(curl -s -X POST "$BACKEND/api/v1/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}' \
  | grep -o '"session_id":"[^"]*"' | cut -d'"' -f4)

if [ -n "$SESSION" ]; then
    echo "[PASS] Start Load Test (session: ${SESSION:0:8}...)"
    ((PASS++))

    sleep 2
    STATUS=$(curl -s "$BACKEND/api/v1/load-test/status/$SESSION")
    if echo "$STATUS" | grep -q '"state"'; then
        echo "[PASS] Poll Test Status"
        ((PASS++))
    else
        echo "[FAIL] Poll Test Status"
        ((FAIL++))
    fi

    # Wait for test to complete
    sleep 10

    FINAL=$(curl -s "$BACKEND/api/v1/load-test/status/$SESSION")
    if echo "$FINAL" | grep -q '"segments"'; then
        echo "[PASS] Test Completed with Results"
        ((PASS++))

        # Check for RX metrics (SOW-055)
        if echo "$FINAL" | grep -q '"rxMetrics"'; then
            echo "[PASS] RX Metrics Present (SOW-055)"
            ((PASS++))
        else
            echo "[WARN] RX Metrics not found (may be expected)"
        fi
    else
        echo "[FAIL] Test Results"
        ((FAIL++))
    fi
else
    echo "[FAIL] Start Load Test - no session ID"
    ((FAIL++))
fi

echo ""
echo "=== Test Summary ==="
echo "Passed: $PASS"
echo "Failed: $FAIL"
echo "Total:  $((PASS + FAIL))"

if [ $FAIL -eq 0 ]; then
    echo ""
    echo "All tests passed!"
    exit 0
else
    echo ""
    echo "Some tests failed!"
    exit 1
fi
```

## Part 4: Persistent Network Configuration

### Make Agent eth0 IP Persistent

Create `/etc/network/interfaces.d/eth0` on Agent Pi:

```bash
ssh ntrevean@10.0.0.41 "echo 'auto eth0
iface eth0 inet static
    address 10.42.0.51
    netmask 255.255.255.0' | sudo tee /etc/network/interfaces.d/eth0"
```

Or use NetworkManager:

```bash
ssh ntrevean@10.0.0.41 "sudo nmcli con add type ethernet con-name test-network ifname eth0 ip4 10.42.0.51/24"
```

## Acceptance Criteria

1. [ ] All health endpoints return successfully
2. [ ] Agent reachable on test network (10.42.0.51)
3. [ ] iperf3 servers can be started/stopped
4. [ ] Load test can be started via API
5. [ ] Test status polling returns progress
6. [ ] Test results include throughput data
7. [ ] RX metrics present after cooldown (SOW-055)
8. [ ] Multi-channel tests work
9. [ ] All traffic types (TCP, UDP, Lidar) work
10. [ ] Agent IP persists across reboots

## Files Created

| File | Purpose |
|------|---------|
| `scripts/test-api-integration.sh` | Automated API test script |
| `/etc/network/interfaces.d/eth0` | Persistent Agent IP config |

## Estimated Effort

| Task | Time |
|------|------|
| Troubleshooting docs | 30 min |
| API test script | 1 hour |
| Persistent network config | 30 min |
| Run tests & validate | 1 hour |
| **Total** | **3 hours** |
