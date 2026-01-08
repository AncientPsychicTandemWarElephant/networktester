#!/bin/bash
# HAT-005: Agent Communication Test
# Validates communication with the Agent Pi (network connectivity, API health, iperf3 server)
#
# Exit codes:
#   0 - Agent communication verified
#   1 - Agent communication failed

set -e

echo "=== HAT-005: Agent Communication ==="

# Configuration - matches SOW-OVERVIEW hardware section
AGENT_IP="${AGENT_IP:-10.42.0.51}"
AGENT_PORT="${AGENT_PORT:-8080}"
PING_COUNT=3
PING_TIMEOUT=2
CURL_TIMEOUT=5

echo "[INFO] Testing Agent at ${AGENT_IP}:${AGENT_PORT}"

# Ping test
echo "[TEST] Ping connectivity..."
if ping -c "$PING_COUNT" -W "$PING_TIMEOUT" "$AGENT_IP" &>/dev/null; then
    latency=$(ping -c "$PING_COUNT" -W "$PING_TIMEOUT" "$AGENT_IP" 2>/dev/null | tail -1 | awk -F'/' '{print $5}')
    echo "[PASS] Agent ping successful (avg latency: ${latency}ms)"
else
    echo "[FAIL] Cannot ping Agent at $AGENT_IP"
    echo "[INFO] Check network connectivity and Agent Pi power"
    exit 1
fi

# API health check
echo "[TEST] API health endpoint..."
health_response=$(curl -s -w "\n%{http_code}" -o /tmp/hat-health.json \
    "http://${AGENT_IP}:${AGENT_PORT}/api/v1/health" \
    --connect-timeout "$CURL_TIMEOUT" 2>/dev/null || echo "000")

http_code=$(echo "$health_response" | tail -1)

if [ "$http_code" == "200" ]; then
    echo "[PASS] Agent API health check passed (HTTP 200)"

    # Parse health response if jq is available
    if command -v jq &>/dev/null && [ -f /tmp/hat-health.json ]; then
        status=$(jq -r '.status // "unknown"' /tmp/hat-health.json 2>/dev/null || echo "unknown")
        echo "[INFO] Agent status: $status"
    fi
elif [ "$http_code" == "000" ]; then
    echo "[FAIL] Cannot connect to Agent API at http://${AGENT_IP}:${AGENT_PORT}"
    echo "[INFO] Verify Agent service is running: systemctl status networktester-agent"
    exit 1
else
    echo "[FAIL] Agent API returned HTTP $http_code"
    exit 1
fi

# iperf3 server check (default port 5201)
echo "[TEST] iperf3 server accessibility..."
if timeout 2 bash -c "echo > /dev/tcp/$AGENT_IP/5201" 2>/dev/null; then
    echo "[PASS] Agent iperf3 server accessible on port 5201"
else
    echo "[WARN] Agent iperf3 server not running on port 5201"
    echo "[INFO] Start manually for tests: iperf3 -s -p 5201 -D"
fi

# Check additional iperf3 ports (5202, 5203) for multi-stream testing
for port in 5202 5203; do
    if timeout 2 bash -c "echo > /dev/tcp/$AGENT_IP/$port" 2>/dev/null; then
        echo "[PASS] Agent iperf3 server accessible on port $port"
    else
        echo "[WARN] Agent iperf3 server not running on port $port"
    fi
done

# Cleanup
rm -f /tmp/hat-health.json 2>/dev/null || true

echo "[PASS] HAT-005 Complete"
exit 0
