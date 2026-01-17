#!/bin/bash
# SOW-059: HTTP Response Timing Test
# Tests that the Lidar validator API returns within 1 second

set -e

AGENT_IP="${AGENT_IP:-10.42.0.51}"
AGENT_PORT="${AGENT_PORT:-8080}"
MAX_RESPONSE_TIME="1.0"

echo "=== SOW-059 HTTP Response Timing Test ==="
echo "Testing: http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/start-validator"
echo ""

# Test with 10-second duration validator
echo "Starting validator with 10-second duration..."
RESPONSE=$(curl -s -X POST "http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/start-validator" \
  -H 'Content-Type: application/json' \
  -d '{"port": 5235, "duration": 10, "profile": "lidar-vlp16"}' \
  -w '\n{"response_time": %{time_total}}' \
  --max-time 30)

# Extract response time (last line is the timing JSON)
RESPONSE_TIME=$(echo "$RESPONSE" | tail -1 | jq -r '.response_time')
VALIDATOR_ID=$(echo "$RESPONSE" | head -1 | jq -r '.validator_id')
STATUS=$(echo "$RESPONSE" | head -1 | jq -r '.status')

echo "Response time: ${RESPONSE_TIME}s"
echo "Validator ID: ${VALIDATOR_ID}"
echo "Status: ${STATUS}"
echo ""

# Cleanup validator
if [ -n "$VALIDATOR_ID" ] && [ "$VALIDATOR_ID" != "null" ]; then
  echo "Cleaning up validator..."
  curl -s -X POST "http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/${VALIDATOR_ID}/stop" > /dev/null
fi

# Check results
PASS=true

# Check response time
if (( $(echo "$RESPONSE_TIME < $MAX_RESPONSE_TIME" | bc -l) )); then
  echo "✅ Response time: ${RESPONSE_TIME}s < ${MAX_RESPONSE_TIME}s"
else
  echo "❌ Response time: ${RESPONSE_TIME}s >= ${MAX_RESPONSE_TIME}s (FAIL)"
  PASS=false
fi

# Check status is "listening"
if [ "$STATUS" = "listening" ]; then
  echo "✅ Status is 'listening'"
else
  echo "❌ Status is '${STATUS}' (expected 'listening')"
  PASS=false
fi

echo ""
if [ "$PASS" = true ]; then
  echo "=== SOW-059 TIMING TEST: PASS ==="
  exit 0
else
  echo "=== SOW-059 TIMING TEST: FAIL ==="
  exit 1
fi
