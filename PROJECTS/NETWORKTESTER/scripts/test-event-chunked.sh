#!/bin/bash
# Event-Chunked Test Method Validation Script
# Usage: ./scripts/test-event-chunked.sh

set -e

API_BASE="http://localhost:3001/api/v1"
PASS=0
FAIL=0

log() { echo "[$(date +%H:%M:%S)] $1"; }
pass() { ((PASS++)); log "PASS: $1"; }
fail() { ((FAIL++)); log "FAIL: $1"; }

# TC-1: Basic Event-Chunked
log "TC-1: Basic Event-Chunked Execution"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 15,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 5, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "Seg3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
if [ -z "$SESSION_ID" ]; then
  fail "TC-1: Failed to start test"
else
  log "Started session: $SESSION_ID"
  sleep 20

  METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
  STATUS=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))")
  METHOD=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('test_method',''))")
  SEGMENTS=$(echo $METRICS | python3 -c "import sys,json; print(len(json.load(sys.stdin).get('segments',[])))")
  POPULATED=$(echo $METRICS | python3 -c "import sys,json; print(sum(1 for s in json.load(sys.stdin).get('segments',[]) if s.get('state')=='populated'))")

  if [ "$STATUS" = "completed" ] && [ "$METHOD" = "event-chunked" ] && [ "$SEGMENTS" = "3" ] && [ "$POPULATED" = "3" ]; then
    pass "TC-1: 3 segments completed"
  else
    fail "TC-1: status=$STATUS method=$METHOD segments=$SEGMENTS populated=$POPULATED"
  fi
fi

# TC-2: Traffic Type Switching
log "TC-2: Traffic Type Switching"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 12,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "TCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 6, "name": "UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}
    ]
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
sleep 15

METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
SEG0_TYPE=$(echo $METRICS | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('segments',[])[0].get('channels',[])[0].get('trafficType',''))")
SEG1_TYPE=$(echo $METRICS | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('segments',[])[1].get('channels',[])[0].get('trafficType',''))")

if [ "$SEG0_TYPE" = "bulk-tcp" ] && [ "$SEG1_TYPE" = "bulk-udp" ]; then
  pass "TC-2: Traffic types switched correctly"
else
  fail "TC-2: seg0=$SEG0_TYPE seg1=$SEG1_TYPE"
fi

# TC-6: Continuous Method Unchanged
log "TC-6: Continuous Method Unchanged"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "continuous"
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
sleep 12

METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
METHOD=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('test_method',''))")
HAS_CHANNELS=$(echo $METRICS | python3 -c "import sys,json; print('channels' in json.load(sys.stdin))")
HAS_SEGMENTS=$(echo $METRICS | python3 -c "import sys,json; print('segments' in json.load(sys.stdin))")

if [ "$METHOD" = "continuous" ] && [ "$HAS_CHANNELS" = "True" ]; then
  pass "TC-6: Continuous method works"
else
  fail "TC-6: method=$METHOD has_channels=$HAS_CHANNELS"
fi

# Summary
echo ""
echo "========================================"
echo "Test Results: $PASS passed, $FAIL failed"
echo "========================================"

exit $FAIL
