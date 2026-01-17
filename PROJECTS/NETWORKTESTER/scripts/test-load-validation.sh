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

# Ensure no test is running before we start
wait_for_idle() {
  log "Ensuring no test is running..."
  for i in {1..10}; do
    STATUS=$(curl -s "$API_BASE/load-test/status" | jq -r '.status // "idle"')
    if [ "$STATUS" = "idle" ] || [ "$STATUS" = "null" ] || [ -z "$STATUS" ]; then
      return 0
    fi
    sleep 1
  done
}

# Start test with retry on 429
start_test() {
  local payload=$1
  local retries=5
  for i in $(seq 1 $retries); do
    RESP=$(curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/start" \
      -H "Content-Type: application/json" \
      -d "$payload")
    HTTP_CODE=$(echo "$RESP" | tail -1)
    BODY=$(echo "$RESP" | sed '$d')

    if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
      echo "$BODY" | jq -r '.session_id'
      return 0
    fi

    if [ "$HTTP_CODE" = "429" ]; then
      sleep 3
    else
      echo ""
      return 1
    fi
  done
  echo ""
  return 1
}

echo "========================================"
echo "SOW-037: Load Test Validation Suite"
echo "========================================"
echo ""

wait_for_idle
sleep 2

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
sleep 8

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
sleep 8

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
sleep 8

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
sleep 8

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
sleep 8

# G3: Traffic Type "off"
log "G3: Traffic Type 'off' (skip channel)"
SESSION=$(start_test '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"OffTest","channelConfigs":[{"channel":"CH 1","trafficType":"off"}]}]}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
  fail "G3: Failed to start test"
else
  wait_for_completion $SESSION 10
STATE=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq -r '.segments[0].state')
CHANNELS=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq '.segments[0].channels | length')
if [ "$STATE" = "populated" ] && [ "$CHANNELS" = "0" ]; then
  pass "G3: 'off' skipped channel correctly"
else
  fail "G3: state=$STATE channels=$CHANNELS"
fi
fi
sleep 8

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
sleep 3
if [ "$HTTP_CODE" = "409" ] || [ "$HTTP_CODE" = "429" ]; then
  pass "D1: Concurrent test rejected ($HTTP_CODE)"
else
  fail "D1: Expected 409/429, got $HTTP_CODE"
fi
sleep 8

# F3: Unsorted Events
log "F3: Unsorted Events (backend sorts)"
SESSION=$(start_test '{"ports":["port1"],"duration_seconds":9,"test_method":"event-chunked","events":[{"time":6,"name":"Third","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":0,"name":"First","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":3,"name":"Second","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
  fail "F3: Failed to start test"
else
  wait_for_completion $SESSION 15
  FIRST_NAME=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq -r '.segments[0].event_name')
  if [ "$FIRST_NAME" = "First" ]; then
    pass "F3: Events sorted correctly"
  else
    fail "F3: First segment is '$FIRST_NAME' (expected 'First')"
  fi
fi
sleep 8

# C1: Early Stop
log "C1: Early Stop (skipped segments)"
SESSION=$(start_test '{"ports":["port1"],"duration_seconds":30,"test_method":"event-chunked","events":[{"time":0,"name":"Phase1","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":10,"name":"Phase2","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":20,"name":"Phase3","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
  fail "C1: Failed to start test"
else
  sleep 12
  curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
  sleep 2
  # Check for skipped OR pending segments (unexecuted segments)
  METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")
  SKIPPED=$(echo "$METRICS" | jq '[.segments[] | select(.state=="skipped" or .state=="pending")] | length // 0')
  POPULATED=$(echo "$METRICS" | jq '[.segments[] | select(.state=="populated")] | length')
  if [ "$SKIPPED" -ge "1" ]; then
    pass "C1: $SKIPPED segment(s) not completed (populated=$POPULATED)"
  else
    fail "C1: All segments completed (no skipped/pending)"
  fi
fi
sleep 8

# H1: Response Field Completeness
log "H1: Response Field Completeness"
SESSION=$(start_test '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
  fail "H1: Failed to start test"
else
  wait_for_completion $SESSION 10
  FIELDS=$(curl -s "$API_BASE/load-test/$SESSION/metrics" | jq 'has("session_id") and has("status") and has("test_method") and has("elapsed_seconds") and has("total_seconds") and has("segments")')
  if [ "$FIELDS" = "true" ]; then
    pass "H1: All required fields present"
  else
    fail "H1: Missing required fields"
  fi
fi

echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
echo "========================================"

exit $FAIL
