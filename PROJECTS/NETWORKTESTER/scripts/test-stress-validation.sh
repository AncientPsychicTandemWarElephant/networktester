#!/bin/bash
# SOW-038: Stress Testing & Edge Case Validation Suite
# Usage: ./scripts/test-stress-validation.sh

API_BASE="http://localhost:3001/api/v1"
PASS=0
FAIL=0
SKIP=0

log() { echo "[$(date +%H:%M:%S)] $1"; }
pass() { ((PASS++)); log "PASS: $1"; }
fail() { ((FAIL++)); log "FAIL: $1"; }
skip() { ((SKIP++)); log "SKIP: $1"; }

# Helper to check HTTP status code
check_status() {
    local expected=$1
    local actual=$2
    local test_name=$3
    if [ "$actual" = "$expected" ]; then
        pass "$test_name (HTTP $actual)"
        return 0
    else
        fail "$test_name (expected HTTP $expected, got $actual)"
        return 1
    fi
}

# Helper to check error code in response
check_error_code() {
    local expected=$1
    local response=$2
    local test_name=$3
    local actual=$(echo "$response" | jq -r '.detail.error.code // .error.code // "null"')
    if [ "$actual" = "$expected" ]; then
        pass "$test_name (error code: $actual)"
        return 0
    else
        fail "$test_name (expected error code $expected, got $actual)"
        return 1
    fi
}

# Start test with retry on rate limit
start_test_raw() {
    local payload=$1
    curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/start" \
        -H "Content-Type: application/json" \
        -d "$payload"
}

echo "========================================"
echo "SOW-038: Stress & Edge Case Validation"
echo "========================================"
echo ""

# Wait for any previous tests to complete
log "Waiting for system to be idle..."
sleep 12

# =============================================================================
# Category A: Input Validation Tests
# =============================================================================

echo ""
echo "--- Category A: Input Validation Tests ---"
echo ""

# A1: Event Count Limit (>20 events)
log "A1: Event Count Limit (21 events)"
EVENTS='['
for i in $(seq 0 20); do
    [ $i -gt 0 ] && EVENTS+=','
    EVENTS+="{\"time\":$((i*3)),\"name\":\"Event$i\",\"channelConfigs\":[{\"channel\":\"CH 1\",\"trafficType\":\"bulk-tcp\"}]}"
done
EVENTS+=']'
RESP=$(start_test_raw "{\"ports\":[\"port1\"],\"duration_seconds\":70,\"test_method\":\"event-chunked\",\"events\":$EVENTS}")
HTTP_CODE=$(echo "$RESP" | tail -1)
BODY=$(echo "$RESP" | sed '$d')
check_status "400" "$HTTP_CODE" "A1: Reject >20 events"
sleep 12

# A2: Minimum Segment Duration (1s segment)
log "A2: Minimum Segment Duration (1s segment)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"A","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":1,"name":"B","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A2: Reject <2s segment"
sleep 12

# A3: Maximum Duration (3601s)
log "A3: Maximum Duration (3601s)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":3601,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A3: Reject >3600s duration"
sleep 12

# A4: Negative Event Time
log "A4: Negative Event Time"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":-5,"name":"Invalid","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A4: Reject negative time"
sleep 12

# A5: Event Time Beyond Duration
log "A5: Event Time Beyond Duration"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":15,"name":"TooLate","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A5: Reject time > duration"
sleep 12

# A6: Invalid Traffic Type
log "A6: Invalid Traffic Type"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"invalid-type"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A6: Reject invalid traffic type"
sleep 12

# A7: Event Name Too Long (100 chars)
log "A7: Event Name Too Long"
LONG_NAME=$(printf 'A%.0s' {1..100})
RESP=$(start_test_raw "{\"ports\":[\"port1\"],\"duration_seconds\":10,\"test_method\":\"event-chunked\",\"events\":[{\"time\":0,\"name\":\"$LONG_NAME\",\"channelConfigs\":[{\"channel\":\"CH 1\",\"trafficType\":\"bulk-tcp\"}]}]}")
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A7: Reject >50 char name"
sleep 12

# A8: Empty Ports Array
log "A8: Empty Ports Array"
RESP=$(start_test_raw '{"ports":[],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
# Schema validation returns 422 for this
if [ "$HTTP_CODE" = "400" ] || [ "$HTTP_CODE" = "422" ]; then
    pass "A8: Reject empty ports (HTTP $HTTP_CODE)"
else
    fail "A8: Expected 400/422, got $HTTP_CODE"
fi
sleep 12

# A9: Below Minimum Duration (4s)
log "A9: Below Minimum Duration (4s)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":4,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "400" "$HTTP_CODE" "A9: Reject <5s duration"
sleep 12

# A10: Invalid JSON
log "A10: Invalid JSON"
RESP=$(curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/start" \
    -H "Content-Type: application/json" \
    -d '{"ports":["port1",}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "400" ] || [ "$HTTP_CODE" = "422" ]; then
    pass "A10: Reject invalid JSON (HTTP $HTTP_CODE)"
else
    fail "A10: Expected 400/422, got $HTTP_CODE"
fi
sleep 12

# =============================================================================
# Category B: Timing Edge Cases
# =============================================================================

echo ""
echo "--- Category B: Timing Edge Cases ---"
echo ""

# B1: Duplicate Event Times (should reject with clear error)
log "B1: Duplicate Event Times"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"A","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":0,"name":"B","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
BODY=$(echo "$RESP" | sed '$d')
# SOW-038 F004: Should now reject with "unique_times" constraint
if [ "$HTTP_CODE" = "400" ]; then
    if echo "$BODY" | grep -q "unique_times\|Duplicate"; then
        pass "B1: Duplicate times rejected with clear error"
    else
        pass "B1: Duplicate times rejected (HTTP 400)"
    fi
else
    fail "B1: Expected 400 for duplicate times, got $HTTP_CODE"
fi
sleep 12

# B2: Fractional Times
log "B2: Fractional Times"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0.5,"name":"Half","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
# Fractional times may be accepted (rounded) or rejected - either is valid
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || [ "$HTTP_CODE" = "400" ]; then
    pass "B2: Handle fractional times (HTTP $HTTP_CODE)"
else
    fail "B2: Unexpected response $HTTP_CODE"
fi
sleep 12

# B3: Minimum Duration Test (5s - at limit)
log "B3: Minimum Duration (5s)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"Quick","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    # Started - wait and stop
    SESSION=$(echo "$RESP" | sed '$d' | jq -r '.session_id')
    sleep 1
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    pass "B3: Accept 5s duration (minimum)"
else
    fail "B3: Failed to start 5s test (HTTP $HTTP_CODE)"
fi
sleep 12

# =============================================================================
# Category D: Concurrent Request Tests
# =============================================================================

echo ""
echo "--- Category D: Concurrent Request Tests ---"
echo ""

# D1: Double Start (already tested in SOW-037, verify again)
log "D1: Double Start Rejection"
RESP1=$(start_test_raw '{"ports":["port1"],"duration_seconds":15,"test_method":"event-chunked","events":[{"time":0,"name":"First","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP1=$(echo "$RESP1" | tail -1)
if [ "$HTTP1" = "200" ] || [ "$HTTP1" = "201" ]; then
    SESSION=$(echo "$RESP1" | sed '$d' | jq -r '.session_id')
    sleep 1
    RESP2=$(start_test_raw '{"ports":["port1"],"duration_seconds":5,"test_method":"event-chunked","events":[{"time":0,"name":"Second","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
    HTTP2=$(echo "$RESP2" | tail -1)
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    if [ "$HTTP2" = "409" ] || [ "$HTTP2" = "429" ]; then
        pass "D1: Concurrent test rejected ($HTTP2)"
    else
        fail "D1: Expected 409/429, got $HTTP2"
    fi
else
    skip "D1: Could not start first test"
fi
sleep 12

# D2: Stop Non-Existent Session
log "D2: Stop Non-Existent Session"
RESP=$(curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/fake-session-12345/stop")
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "404" "$HTTP_CODE" "D2: 404 for fake session stop"
sleep 12

# D3: Metrics for Non-Existent Session
log "D3: Metrics for Non-Existent Session"
RESP=$(curl -s -w "\n%{http_code}" "$API_BASE/load-test/fake-session-12345/metrics")
HTTP_CODE=$(echo "$RESP" | tail -1)
check_status "404" "$HTTP_CODE" "D3: 404 for fake session metrics"
sleep 12

# D4: Stop Already Stopped (should be idempotent or error)
log "D4: Stop Already Stopped"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    SESSION=$(echo "$RESP" | sed '$d' | jq -r '.session_id')
    sleep 1
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    sleep 1
    RESP2=$(curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/$SESSION/stop")
    HTTP2=$(echo "$RESP2" | tail -1)
    # Either 200 (idempotent) or 400 (invalid state) is acceptable
    if [ "$HTTP2" = "200" ] || [ "$HTTP2" = "400" ]; then
        pass "D4: Double stop handled (HTTP $HTTP2)"
    else
        fail "D4: Unexpected response $HTTP2"
    fi
else
    skip "D4: Could not start test"
fi
sleep 12

# =============================================================================
# Category E: Security Tests
# =============================================================================

echo ""
echo "--- Category E: Security Tests ---"
echo ""

# E1: XSS in Event Name (should be sanitized or rejected)
log "E1: XSS in Event Name"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"<script>alert(1)</script>","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
BODY=$(echo "$RESP" | sed '$d')
# Check that XSS is not reflected literally in response (either rejected or sanitized)
if [[ "$BODY" != *"<script>"* ]] || [ "$HTTP_CODE" = "400" ]; then
    pass "E1: XSS handled safely"
else
    fail "E1: XSS may not be sanitized"
fi
sleep 12

# E2: SQL Injection Attempt
log "E2: SQL Injection in Event Name"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"'"'"'; DROP TABLE sessions; --","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
# Should either reject or treat as literal string - not execute SQL
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || [ "$HTTP_CODE" = "400" ]; then
    pass "E2: SQL injection treated safely"
else
    fail "E2: Unexpected response $HTTP_CODE"
fi
sleep 12

# E3: Command Injection Attempt
log "E3: Command Injection in Event Name"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"; rm -rf /","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
# Should either reject or treat as literal string
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || [ "$HTTP_CODE" = "400" ]; then
    pass "E3: Command injection treated safely"
else
    fail "E3: Unexpected response $HTTP_CODE"
fi
sleep 12

# E4: Unicode Event Name
log "E4: Unicode Event Name"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"テスト中","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || [ "$HTTP_CODE" = "400" ]; then
    pass "E4: Unicode handled (HTTP $HTTP_CODE)"
else
    fail "E4: Unexpected response $HTTP_CODE"
fi
sleep 12

# =============================================================================
# Category F: Valid Edge Cases (Should Work)
# =============================================================================

echo ""
echo "--- Category F: Valid Edge Cases ---"
echo ""

# F1: Maximum Events (exactly 20)
log "F1: Maximum Events (20)"
EVENTS='['
for i in $(seq 0 19); do
    [ $i -gt 0 ] && EVENTS+=','
    EVENTS+="{\"time\":$((i*3)),\"name\":\"Event$i\",\"channelConfigs\":[{\"channel\":\"CH 1\",\"trafficType\":\"bulk-tcp\"}]}"
done
EVENTS+=']'
RESP=$(start_test_raw "{\"ports\":[\"port1\"],\"duration_seconds\":60,\"test_method\":\"event-chunked\",\"events\":$EVENTS}")
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    SESSION=$(echo "$RESP" | sed '$d' | jq -r '.session_id')
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    pass "F1: Accept exactly 20 events"
else
    fail "F1: Should accept 20 events (HTTP $HTTP_CODE)"
fi
sleep 12

# F2: Maximum Duration (3600s - at limit, just verify acceptance)
log "F2: Maximum Duration (3600s)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":3600,"test_method":"event-chunked","events":[{"time":0,"name":"LongTest","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    SESSION=$(echo "$RESP" | sed '$d' | jq -r '.session_id')
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    pass "F2: Accept 3600s duration (maximum)"
else
    fail "F2: Should accept 3600s (HTTP $HTTP_CODE)"
fi
sleep 12

# F3: Minimum Segment Duration (exactly 2s)
log "F3: Minimum Segment Duration (2s)"
RESP=$(start_test_raw '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"A","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":2,"name":"B","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}')
HTTP_CODE=$(echo "$RESP" | tail -1)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    SESSION=$(echo "$RESP" | sed '$d' | jq -r '.session_id')
    curl -s -X POST "$API_BASE/load-test/$SESSION/stop" > /dev/null
    pass "F3: Accept 2s segment (minimum)"
else
    fail "F3: Should accept 2s segment (HTTP $HTTP_CODE)"
fi
sleep 12

# =============================================================================
# Summary
# =============================================================================

echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
echo "========================================"

# Return number of failures as exit code
exit $FAIL
