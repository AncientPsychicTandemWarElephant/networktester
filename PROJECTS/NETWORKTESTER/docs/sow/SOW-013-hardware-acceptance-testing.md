# SOW-013: Hardware Acceptance Testing

## Overview

**Purpose:** Define hardware-in-the-loop testing procedures for validating the physical test equipment (Raspberry Pis, USB-ETH adapters, network namespaces) before software deployment.

**Location:** Both Kiosk Pi (10.42.0.50) and Agent Pi (10.42.0.51)

**Trigger:** Run before first deployment and after any hardware changes

## Requirements

### Functional Requirements

1. **Pi Hardware Validation**
   - CPU temperature monitoring
   - Memory availability check
   - Storage space verification
   - USB bus enumeration
   - Network interface detection

2. **USB-ETH Adapter Testing**
   - Detect all 3 adapters by MAC address prefix
   - Verify 1Gbps capability per adapter
   - Test simultaneous traffic on all adapters
   - Identify USB bus contention issues

3. **Network Namespace Validation**
   - Verify namespace creation (ns-eth1, ns-eth2, ns-eth3)
   - Test IP assignment within namespaces
   - Verify iperf3 can bind to namespace interfaces
   - Test cross-namespace isolation

4. **Agent Communication Test**
   - Ping Agent from Kiosk
   - API health check
   - iperf3 server availability
   - Round-trip latency measurement

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Full HAT Duration | < 5 minutes | Complete hardware test suite |
| Individual Test Timeout | 30 seconds | Per-test maximum |
| CPU Temp Threshold | < 80°C | Pi safe operating range |
| Memory Available | > 512MB | Minimum free RAM |
| Storage Available | > 1GB | Minimum free disk |
| USB-ETH Speed | 1 Gbps | Link speed per adapter |

## Hardware Acceptance Test Suite

### HAT-001: Pi System Health

```bash
#!/bin/bash
# HAT-001: Pi System Health Check

echo "=== HAT-001: Pi System Health ==="

# CPU Temperature
temp=$(vcgencmd measure_temp | grep -oP '\d+\.\d+')
if (( $(echo "$temp < 80.0" | bc -l) )); then
    echo "[PASS] CPU Temperature: ${temp}°C"
else
    echo "[FAIL] CPU Temperature: ${temp}°C (threshold: 80°C)"
    exit 1
fi

# Memory
mem_free=$(free -m | awk '/^Mem:/{print $7}')
if [ "$mem_free" -gt 512 ]; then
    echo "[PASS] Available Memory: ${mem_free}MB"
else
    echo "[FAIL] Available Memory: ${mem_free}MB (threshold: 512MB)"
    exit 1
fi

# Storage
disk_free=$(df -BG / | awk 'NR==2{print $4}' | tr -d 'G')
if [ "$disk_free" -gt 1 ]; then
    echo "[PASS] Available Storage: ${disk_free}GB"
else
    echo "[FAIL] Available Storage: ${disk_free}GB (threshold: 1GB)"
    exit 1
fi

echo "[PASS] HAT-001 Complete"
```

### HAT-002: USB-ETH Adapter Detection

```bash
#!/bin/bash
# HAT-002: USB-ETH Adapter Detection

echo "=== HAT-002: USB-ETH Adapter Detection ==="

# Expected adapters (adjust MAC prefixes for your hardware)
EXPECTED_COUNT=3

# Count USB ethernet adapters
adapter_count=$(ip link | grep -E "eth[1-3]:" | wc -l)

if [ "$adapter_count" -eq "$EXPECTED_COUNT" ]; then
    echo "[PASS] Found $adapter_count USB-ETH adapters"
else
    echo "[FAIL] Found $adapter_count adapters (expected: $EXPECTED_COUNT)"
    echo "Detected interfaces:"
    ip link | grep -E "eth[0-9]:"
    exit 1
fi

# Check each adapter link speed capability
for iface in eth1 eth2 eth3; do
    if ip link show "$iface" &>/dev/null; then
        speed=$(ethtool "$iface" 2>/dev/null | grep "Speed:" | awk '{print $2}')
        if [ "$speed" == "1000Mb/s" ]; then
            echo "[PASS] $iface: $speed"
        else
            echo "[WARN] $iface: $speed (expected: 1000Mb/s)"
        fi
    else
        echo "[FAIL] $iface not found"
        exit 1
    fi
done

echo "[PASS] HAT-002 Complete"
```

### HAT-003: Network Namespace Validation

```bash
#!/bin/bash
# HAT-003: Network Namespace Validation

echo "=== HAT-003: Network Namespace Validation ==="

NAMESPACES=("ns-eth1" "ns-eth2" "ns-eth3")
INTERFACES=("eth1" "eth2" "eth3")
IPS=("10.42.1.1" "10.42.2.1" "10.42.3.1")

for i in "${!NAMESPACES[@]}"; do
    ns="${NAMESPACES[$i]}"
    iface="${INTERFACES[$i]}"
    ip="${IPS[$i]}"

    # Check namespace exists
    if ip netns list | grep -q "$ns"; then
        echo "[PASS] Namespace $ns exists"
    else
        echo "[FAIL] Namespace $ns not found"
        exit 1
    fi

    # Check interface is in namespace
    if ip netns exec "$ns" ip link show "$iface" &>/dev/null; then
        echo "[PASS] $iface is in $ns"
    else
        echo "[FAIL] $iface not in $ns"
        exit 1
    fi

    # Check IP assignment
    ns_ip=$(ip netns exec "$ns" ip addr show "$iface" | grep -oP 'inet \K[\d.]+')
    if [ "$ns_ip" == "$ip" ]; then
        echo "[PASS] $iface has IP $ip"
    else
        echo "[FAIL] $iface has IP $ns_ip (expected: $ip)"
        exit 1
    fi
done

echo "[PASS] HAT-003 Complete"
```

### HAT-004: iperf3 Namespace Binding

```bash
#!/bin/bash
# HAT-004: iperf3 Namespace Binding Test

echo "=== HAT-004: iperf3 Namespace Binding ==="

NAMESPACES=("ns-eth1" "ns-eth2" "ns-eth3")
BASE_PORT=5201

for i in "${!NAMESPACES[@]}"; do
    ns="${NAMESPACES[$i]}"
    port=$((BASE_PORT + i))

    # Start iperf3 server in namespace
    ip netns exec "$ns" iperf3 -s -p "$port" -D --pidfile "/tmp/iperf3-hat-$port.pid"
    sleep 0.5

    # Check if running
    if [ -f "/tmp/iperf3-hat-$port.pid" ]; then
        pid=$(cat "/tmp/iperf3-hat-$port.pid")
        if ps -p "$pid" &>/dev/null; then
            echo "[PASS] iperf3 server running in $ns on port $port (PID: $pid)"
            kill "$pid" 2>/dev/null
        else
            echo "[FAIL] iperf3 failed to start in $ns"
            exit 1
        fi
    else
        echo "[FAIL] iperf3 PID file not created in $ns"
        exit 1
    fi
done

echo "[PASS] HAT-004 Complete"
```

### HAT-005: Agent Communication

```bash
#!/bin/bash
# HAT-005: Agent Communication Test

echo "=== HAT-005: Agent Communication ==="

AGENT_IP="10.42.0.51"
AGENT_PORT="8080"

# Ping test
if ping -c 3 -W 2 "$AGENT_IP" &>/dev/null; then
    latency=$(ping -c 3 -W 2 "$AGENT_IP" | tail -1 | awk -F'/' '{print $5}')
    echo "[PASS] Agent ping successful (avg: ${latency}ms)"
else
    echo "[FAIL] Cannot ping Agent at $AGENT_IP"
    exit 1
fi

# API health check
health=$(curl -s -w "%{http_code}" -o /tmp/health.json "http://${AGENT_IP}:${AGENT_PORT}/api/v1/health" --connect-timeout 5)
if [ "$health" == "200" ]; then
    echo "[PASS] Agent API health check passed"
else
    echo "[FAIL] Agent API returned HTTP $health"
    exit 1
fi

# iperf3 server check (default port 5201)
if timeout 2 bash -c "echo > /dev/tcp/$AGENT_IP/5201" 2>/dev/null; then
    echo "[PASS] Agent iperf3 server accessible on port 5201"
else
    echo "[WARN] Agent iperf3 server not running on port 5201 (start manually for tests)"
fi

echo "[PASS] HAT-005 Complete"
```

### HAT-006: USB Bus Contention Test

```bash
#!/bin/bash
# HAT-006: USB Bus Contention Test

echo "=== HAT-006: USB Bus Contention Test ==="

AGENT_IP="10.42.0.51"
DURATION=5
EXPECTED_MBPS=800  # Lower threshold for simultaneous

# Start simultaneous iperf3 tests to all adapters
pids=()
for port in 5201 5202 5203; do
    iperf3 -c "$AGENT_IP" -p "$port" -t "$DURATION" -J > "/tmp/iperf3-$port.json" 2>/dev/null &
    pids+=($!)
done

# Wait for all tests
for pid in "${pids[@]}"; do
    wait "$pid"
done

# Check results
all_pass=true
for port in 5201 5202 5203; do
    if [ -f "/tmp/iperf3-$port.json" ]; then
        # Parse throughput from JSON
        mbps=$(jq '.end.sum_received.bits_per_second // 0' "/tmp/iperf3-$port.json" 2>/dev/null)
        mbps=$((mbps / 1000000))

        if [ "$mbps" -ge "$EXPECTED_MBPS" ]; then
            echo "[PASS] Port $port: ${mbps} Mbps"
        else
            echo "[WARN] Port $port: ${mbps} Mbps (below ${EXPECTED_MBPS} Mbps - USB bus contention?)"
            all_pass=false
        fi
    else
        echo "[FAIL] No results for port $port"
        all_pass=false
    fi
done

if $all_pass; then
    echo "[PASS] HAT-006 Complete - No significant USB bus contention"
else
    echo "[WARN] HAT-006 Complete - USB bus contention detected (expected for shared USB)"
fi
```

## Test Execution

### Full HAT Suite Runner

```bash
#!/bin/bash
# run-hat-suite.sh - Run all Hardware Acceptance Tests

echo "========================================"
echo "  HARDWARE ACCEPTANCE TEST SUITE"
echo "  $(date)"
echo "========================================"
echo ""

TESTS=("HAT-001" "HAT-002" "HAT-003" "HAT-004" "HAT-005" "HAT-006")
PASSED=0
FAILED=0
WARNED=0

for test in "${TESTS[@]}"; do
    script="/opt/networktester/tests/hat/${test,,}.sh"
    if [ -x "$script" ]; then
        if $script; then
            ((PASSED++))
        else
            ((FAILED++))
        fi
    else
        echo "[SKIP] $test - Script not found: $script"
    fi
    echo ""
done

echo "========================================"
echo "  SUMMARY"
echo "========================================"
echo "  Passed: $PASSED"
echo "  Failed: $FAILED"
echo ""

if [ "$FAILED" -eq 0 ]; then
    echo "  RESULT: ALL TESTS PASSED"
    exit 0
else
    echo "  RESULT: $FAILED TEST(S) FAILED"
    exit 1
fi
```

## API Endpoint (Optional)

### GET /api/v1/system/hat

Run HAT suite via API (for remote validation):

```python
@app.get("/api/v1/system/hat")
async def run_hardware_acceptance_tests():
    """Run hardware acceptance test suite."""
    results = {
        "timestamp": datetime.utcnow().isoformat(),
        "tests": [],
        "passed": 0,
        "failed": 0,
        "duration_ms": 0
    }

    start = time.time()

    for test_name, test_func in HAT_TESTS.items():
        try:
            test_result = await test_func()
            results["tests"].append({
                "name": test_name,
                "status": "pass" if test_result.passed else "fail",
                "message": test_result.message,
                "details": test_result.details
            })
            if test_result.passed:
                results["passed"] += 1
            else:
                results["failed"] += 1
        except Exception as e:
            results["tests"].append({
                "name": test_name,
                "status": "error",
                "message": str(e)
            })
            results["failed"] += 1

    results["duration_ms"] = int((time.time() - start) * 1000)
    results["overall"] = "pass" if results["failed"] == 0 else "fail"

    return results
```

## File Structure

```
/opt/networktester/
├── tests/
│   └── hat/
│       ├── run-hat-suite.sh      # Main runner
│       ├── hat-001.sh            # Pi System Health
│       ├── hat-002.sh            # USB-ETH Detection
│       ├── hat-003.sh            # Namespace Validation
│       ├── hat-004.sh            # iperf3 Binding
│       ├── hat-005.sh            # Agent Communication
│       └── hat-006.sh            # USB Bus Contention
└── logs/
    └── hat/
        └── hat-YYYYMMDD-HHMMSS.log
```

## Acceptance Criteria

### Must Have
- [ ] HAT-001: Pi health check passes
- [ ] HAT-002: All 3 USB-ETH adapters detected
- [ ] HAT-003: All network namespaces functional
- [ ] HAT-004: iperf3 binds to namespaces
- [ ] HAT-005: Agent communication verified
- [ ] Full suite runs in < 5 minutes

### Should Have
- [ ] HAT-006: USB bus contention measured
- [ ] Results logged with timestamp
- [ ] API endpoint for remote execution

### Could Have
- [ ] Continuous monitoring mode
- [ ] Historical trend tracking
- [ ] Alert thresholds

## Estimated Effort

- Script development: 3 hours
- Testing on hardware: 2 hours
- API integration: 1 hour
- Documentation: 1 hour

**Total: ~7 hours**
