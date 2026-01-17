#!/bin/bash
# SOW-058: API Integration Test Suite for NetworkTester
# Run from local machine with access to both Pis

BACKEND="http://10.0.0.40:3001"
AGENT="http://10.42.0.51:8080"
PASS=0
FAIL=0
WARN=0

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

log_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((PASS++))
}

log_fail() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((FAIL++))
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARN++))
}

test_endpoint() {
    local name="$1"
    local url="$2"
    local expected="$3"

    response=$(curl -s --connect-timeout 5 "$url" 2>&1)
    if echo "$response" | grep -q "$expected"; then
        log_pass "$name"
        return 0
    else
        log_fail "$name"
        echo "       Expected: $expected"
        echo "       Got: ${response:0:200}"
        return 1
    fi
}

test_post() {
    local name="$1"
    local url="$2"
    local data="$3"
    local expected="$4"

    response=$(curl -s --connect-timeout 10 -X POST "$url" \
        -H "Content-Type: application/json" \
        -d "$data" 2>&1)
    if echo "$response" | grep -q "$expected"; then
        log_pass "$name"
        echo "$response"
        return 0
    else
        log_fail "$name"
        echo "       Expected: $expected"
        echo "       Got: ${response:0:200}"
        return 1
    fi
}

echo "=============================================="
echo " NetworkTester API Integration Tests"
echo " SOW-058"
echo "=============================================="
echo ""
echo "Backend: $BACKEND"
echo "Agent:   $AGENT"
echo ""

# ==============================================
# SECTION 1: Health & Connectivity
# ==============================================
echo "--- Section 1: Health & Connectivity ---"
echo ""

test_endpoint "1.1 Backend Health" "$BACKEND/api/v1/health" '"status"'
test_endpoint "1.2 Agent Health (direct)" "$AGENT/api/v1/health" '"status":"healthy"'

# Check agent connection status from backend
BACKEND_HEALTH=$(curl -s "$BACKEND/api/v1/health" 2>&1)
if echo "$BACKEND_HEALTH" | grep -q '"status":"connected"'; then
    log_pass "1.3 Agent Connected (via Backend)"
else
    log_fail "1.3 Agent Connected (via Backend)"
    echo "       Backend reports agent as disconnected"
fi

echo ""

# ==============================================
# SECTION 2: iperf3 Server Management
# ==============================================
echo "--- Section 2: iperf3 Server Management ---"
echo ""

test_endpoint "2.1 iperf3 Status" "$AGENT/api/v1/iperf3/status" '"available_ports"'

# Start a server
START_RESP=$(curl -s -X POST "$AGENT/api/v1/iperf3/start" \
    -H "Content-Type: application/json" \
    -d '{"port": 5201}' 2>&1)
if echo "$START_RESP" | grep -q '"port":5201'; then
    log_pass "2.2 Start iperf3 Server (port 5201)"
else
    log_fail "2.2 Start iperf3 Server (port 5201)"
    echo "       Response: $START_RESP"
fi

sleep 1

# Stop the server
STOP_RESP=$(curl -s -X POST "$AGENT/api/v1/iperf3/stop" \
    -H "Content-Type: application/json" \
    -d '{"port": 5201}' 2>&1)
if echo "$STOP_RESP" | grep -q '"stopped":true\|"port":5201'; then
    log_pass "2.3 Stop iperf3 Server (port 5201)"
else
    log_fail "2.3 Stop iperf3 Server (port 5201)"
    echo "       Response: $STOP_RESP"
fi

# SOW-055: One-shot server
ONESHOT_RESP=$(curl -s -X POST "$AGENT/api/v1/iperf3/start-oneshot" \
    -H "Content-Type: application/json" \
    -d '{"port": 5202, "duration": 10}' 2>&1)
if echo "$ONESHOT_RESP" | grep -q '"server_id"'; then
    log_pass "2.4 SOW-055: Start One-shot Server"
    SERVER_ID=$(echo "$ONESHOT_RESP" | grep -o '"server_id":"[^"]*"' | cut -d'"' -f4)
    echo "       Server ID: ${SERVER_ID:0:8}..."
else
    log_fail "2.4 SOW-055: Start One-shot Server"
    echo "       Response: $ONESHOT_RESP"
fi

echo ""

# ==============================================
# SECTION 3: Load Test - Basic
# ==============================================
echo "--- Section 3: Load Test - Basic (10s TCP) ---"
echo ""

SESSION=$(curl -s -X POST "$BACKEND/api/v1/load-test/start" \
    -H "Content-Type: application/json" \
    -d '{
        "ports": ["port1"],
        "duration_seconds": 10,
        "test_method": "event-chunked",
        "events": [
            {
                "time": 0,
                "name": "TCP-Test",
                "channelConfigs": [
                    {"channel": "CH 1", "trafficType": "bulk-tcp"}
                ]
            }
        ]
    }' 2>&1 | grep -o '"session_id":"[^"]*"' | cut -d'"' -f4)

if [ -n "$SESSION" ]; then
    log_pass "3.1 Start Load Test"
    echo "       Session: ${SESSION:0:8}..."

    # Poll every 2 seconds
    echo ""
    echo "    Polling test progress..."
    for i in {1..10}; do
        sleep 2
        STATUS=$(curl -s "$BACKEND/api/v1/load-test/$SESSION/metrics" 2>&1)
        STATE=$(echo "$STATUS" | grep -o '"state":"[^"]*"' | head -1 | cut -d'"' -f4)
        ELAPSED=$(echo "$STATUS" | grep -o '"elapsed":[0-9.]*' | head -1 | cut -d':' -f2)

        # Check for cooldown state (SOW-055)
        if echo "$STATUS" | grep -q '"state":"cooldown"'; then
            log_pass "3.2 SOW-055: Cooldown State Detected"
        fi

        echo "       [$i] State: $STATE, Elapsed: ${ELAPSED:-0}s"

        if [ "$STATE" = "complete" ] || [ "$STATE" = "completed" ]; then
            break
        fi
    done

    # Final status check
    FINAL=$(curl -s "$BACKEND/api/v1/load-test/$SESSION/metrics" 2>&1)

    if echo "$FINAL" | grep -q '"segments"'; then
        log_pass "3.3 Test Completed with Results"

        # Extract throughput
        THROUGHPUT=$(echo "$FINAL" | grep -o '"throughputMbps":[0-9.]*' | head -1 | cut -d':' -f2)
        if [ -n "$THROUGHPUT" ]; then
            echo "       Throughput: ${THROUGHPUT} Mbps"
        fi

        # Check for RX metrics (SOW-055)
        if echo "$FINAL" | grep -q '"rxMetrics"'; then
            log_pass "3.4 SOW-055: RX Metrics Present"
            RX_THROUGHPUT=$(echo "$FINAL" | grep -o '"rxMetrics":{[^}]*"throughputMbps":[0-9.]*' | grep -o '"throughputMbps":[0-9.]*' | head -1 | cut -d':' -f2)
            if [ -n "$RX_THROUGHPUT" ]; then
                echo "       RX Throughput: ${RX_THROUGHPUT} Mbps"
            fi
        else
            log_warn "3.4 SOW-055: RX Metrics not found (may require cooldown)"
        fi
    else
        log_fail "3.3 Test Completed with Results"
    fi
else
    log_fail "3.1 Start Load Test - no session ID returned"
fi

echo ""

# ==============================================
# SECTION 4: Traffic Types
# ==============================================
echo "--- Section 4: Traffic Type Tests (5s each) ---"
echo ""

# UDP Test
echo "Running UDP test..."
UDP_SESSION=$(curl -s -X POST "$BACKEND/api/v1/load-test/start" \
    -H "Content-Type: application/json" \
    -d '{
        "ports": ["port1"],
        "duration_seconds": 5,
        "test_method": "event-chunked",
        "events": [{"time": 0, "name": "UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}]
    }' 2>&1 | grep -o '"session_id":"[^"]*"' | cut -d'"' -f4)

if [ -n "$UDP_SESSION" ]; then
    log_pass "4.1 Start UDP Test"
    sleep 8
    UDP_FINAL=$(curl -s "$BACKEND/api/v1/load-test/$UDP_SESSION/metrics" 2>&1)
    if echo "$UDP_FINAL" | grep -q '"throughputMbps"'; then
        log_pass "4.2 UDP Test Completed"
    else
        log_fail "4.2 UDP Test Completed"
    fi
else
    log_fail "4.1 Start UDP Test"
fi

# Lidar Test (VLP-16 - low bandwidth)
echo "Running Lidar test..."
LIDAR_SESSION=$(curl -s -X POST "$BACKEND/api/v1/load-test/start" \
    -H "Content-Type: application/json" \
    -d '{
        "ports": ["port1"],
        "duration_seconds": 5,
        "test_method": "event-chunked",
        "events": [{"time": 0, "name": "Lidar", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}]
    }' 2>&1 | grep -o '"session_id":"[^"]*"' | cut -d'"' -f4)

if [ -n "$LIDAR_SESSION" ]; then
    log_pass "4.3 Start Lidar Test (VLP-16)"
    sleep 8
    LIDAR_FINAL=$(curl -s "$BACKEND/api/v1/load-test/$LIDAR_SESSION/metrics" 2>&1)
    if echo "$LIDAR_FINAL" | grep -q '"packetsReceived"\|"throughputMbps"'; then
        log_pass "4.4 Lidar Test Completed"
    else
        log_fail "4.4 Lidar Test Completed"
    fi
else
    log_fail "4.3 Start Lidar Test"
fi

echo ""

# ==============================================
# SUMMARY
# ==============================================
echo "=============================================="
echo " Test Summary"
echo "=============================================="
echo ""
echo -e "Passed:   ${GREEN}$PASS${NC}"
echo -e "Failed:   ${RED}$FAIL${NC}"
echo -e "Warnings: ${YELLOW}$WARN${NC}"
echo "Total:    $((PASS + FAIL))"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}Some tests failed!${NC}"
    exit 1
fi
