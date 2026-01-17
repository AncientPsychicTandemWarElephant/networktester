#!/bin/bash
# SOW-044: RS485 Serial Traffic Validation Tests
# Usage: ./scripts/test-rs485-validation.sh

API_BASE="http://localhost:3001/api/v1"
AGENT_API="http://10.42.0.51:8080/api/v1"
PASS=0
FAIL=0
SKIP=0

log() { echo "[$(date +%H:%M:%S)] $1"; }
pass() { ((PASS++)); log "PASS: $1"; }
fail() { ((FAIL++)); log "FAIL: $1"; }
skip() { ((SKIP++)); log "SKIP: $1"; }

# Wait for test completion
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

# Start test with retry on rate limit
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
            sleep 5
        else
            echo ""
            return 1
        fi
    done
    echo ""
    return 1
}

echo "========================================"
echo "SOW-044: RS485 Serial Traffic Validation"
echo "========================================"
echo ""

# Check Agent availability
log "Checking Agent availability..."
AGENT_HEALTH=$(curl -s "$AGENT_API/../health" 2>/dev/null | jq -r '.status // "unavailable"')
if [ "$AGENT_HEALTH" != "ok" ]; then
    log "WARNING: Agent may not be available (status: $AGENT_HEALTH)"
fi

sleep 2

# =============================================================================
# Category RS: RS485 Profile Tests
# =============================================================================

echo ""
echo "--- Category RS: RS485 Profile Tests ---"
echo ""

# RS-1: RS485 Slow Profile (9600 baud)
log "RS-1: RS485 Slow Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"RS485Slow",
        "channelConfigs":[{"channel":"CH 1","trafficType":"rs485-slow"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RS-1: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    # Check for rs485Metrics in response
    HAS_RS485_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics != null')
    COMMANDS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.commandsSent // 0')
    COMMANDS_RECV=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.commandsReceived // 0')
    SUCCESS_RATE=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.successRatePercent // 0')
    RTT_P95=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.rttP95Ms // 999')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    if [ "$HAS_RS485_METRICS" = "true" ]; then
        if (( $(echo "$COMMANDS_SENT > 0" | bc -l) )); then
            log "  Commands: sent=$COMMANDS_SENT, received=$COMMANDS_RECV"
            log "  Success rate: ${SUCCESS_RATE}%, RTT P95: ${RTT_P95}ms"
            log "  Status: $STATUS"
            if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
                pass "RS-1: rs485-slow test completed (status=$STATUS)"
            else
                fail "RS-1: rs485-slow test failed (status=$STATUS)"
            fi
        else
            fail "RS-1: No commands sent"
        fi
    else
        fail "RS-1: No rs485Metrics in response"
    fi
fi
sleep 15

# RS-2: RS485 Standard Profile (115200 baud)
log "RS-2: RS485 Standard Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"RS485Std",
        "channelConfigs":[{"channel":"CH 1","trafficType":"rs485-standard"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RS-2: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_RS485_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics != null')
    COMMANDS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.commandsSent // 0')
    SUCCESS_RATE=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.successRatePercent // 0')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    if [ "$HAS_RS485_METRICS" = "true" ] && (( $(echo "$COMMANDS_SENT > 0" | bc -l) )); then
        log "  Commands sent: $COMMANDS_SENT, Success: ${SUCCESS_RATE}%"
        if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
            pass "RS-2: rs485-standard test completed (status=$STATUS)"
        else
            fail "RS-2: rs485-standard test failed (status=$STATUS)"
        fi
    else
        fail "RS-2: No rs485Metrics or no commands sent"
    fi
fi
sleep 15

# RS-3: RS485 Fast Profile (921600 baud)
log "RS-3: RS485 Fast Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"RS485Fast",
        "channelConfigs":[{"channel":"CH 1","trafficType":"rs485-fast"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RS-3: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_RS485_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics != null')
    COMMANDS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.commandsSent // 0')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    if [ "$HAS_RS485_METRICS" = "true" ] && (( $(echo "$COMMANDS_SENT > 0" | bc -l) )); then
        if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
            pass "RS-3: rs485-fast test completed (status=$STATUS)"
        else
            fail "RS-3: rs485-fast test failed (status=$STATUS)"
        fi
    else
        fail "RS-3: No rs485Metrics or no commands sent"
    fi
fi
sleep 15

# =============================================================================
# Category RSM: RS485 Metrics Verification
# =============================================================================

echo ""
echo "--- Category RSM: RS485 Metrics Verification ---"
echo ""

# RSM-1: Verify rs485Metrics structure
log "RSM-1: rs485Metrics Object Structure"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":8,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"MetricsTest",
        "channelConfigs":[{"channel":"CH 1","trafficType":"rs485-standard"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RSM-1: Failed to start test"
else
    wait_for_completion "$SESSION" 25
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")
    RS485M=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics // {}')

    # Check required fields per SOW-044 section 6.1
    HAS_PROFILE=$(echo "$RS485M" | jq 'has("profile")')
    HAS_BAUD=$(echo "$RS485M" | jq 'has("baudRate")')
    HAS_CMD_SENT=$(echo "$RS485M" | jq 'has("commandsSent")')
    HAS_CMD_RECV=$(echo "$RS485M" | jq 'has("commandsReceived")')
    HAS_SUCCESS=$(echo "$RS485M" | jq 'has("successRatePercent")')
    HAS_RTT_AVG=$(echo "$RS485M" | jq 'has("rttAvgMs")')
    HAS_RTT_P95=$(echo "$RS485M" | jq 'has("rttP95Ms")')
    HAS_JITTER=$(echo "$RS485M" | jq 'has("jitterPercent")')

    FIELDS_OK=0
    [ "$HAS_PROFILE" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_BAUD" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_CMD_SENT" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_CMD_RECV" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_SUCCESS" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_RTT_AVG" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_RTT_P95" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_JITTER" = "true" ] && ((FIELDS_OK++))

    if [ $FIELDS_OK -ge 6 ]; then
        pass "RSM-1: rs485Metrics has $FIELDS_OK/8 required fields"
    else
        fail "RSM-1: rs485Metrics missing fields ($FIELDS_OK/8)"
        log "  Response: $RS485M"
    fi
fi
sleep 15

# =============================================================================
# Category RSA: Agent RS485 Direct Tests
# =============================================================================

echo ""
echo "--- Category RSA: Agent RS485 Direct Tests ---"
echo ""

# RSA-1: Start/Stop RS485 Responder
log "RSA-1: Agent RS485 Responder Start/Stop"
RESP_RESP=$(curl -s -X POST "$AGENT_API/rs485/start-responder" \
    -H "Content-Type: application/json" \
    -d '{"port":5225,"duration":5,"profile":"rs485-standard"}')
RESP_ID=$(echo "$RESP_RESP" | jq -r '.responder_id // ""')
RESP_STATUS=$(echo "$RESP_RESP" | jq -r '.status // ""')

if [ -n "$RESP_ID" ] && [ "$RESP_STATUS" = "listening" ]; then
    pass "RSA-1a: Responder started (id=$RESP_ID, status=$RESP_STATUS)"

    # Stop it
    sleep 2
    STOP_RESP=$(curl -s -X POST "$AGENT_API/rs485/$RESP_ID/stop")
    STOP_STATUS=$(echo "$STOP_RESP" | jq -r '.status // ""')

    if [ "$STOP_STATUS" = "stopped" ]; then
        pass "RSA-1b: Responder stopped successfully"
    else
        fail "RSA-1b: Failed to stop responder"
    fi
else
    fail "RSA-1: Failed to start responder (response: $RESP_RESP)"
fi
sleep 5

# RSA-2: RS485 Status Endpoint
log "RSA-2: RS485 Status Endpoint"
STATUS_RESP=$(curl -s "$AGENT_API/rs485/status")
HAS_RESPONDERS=$(echo "$STATUS_RESP" | jq 'has("responders")')
HAS_PORTS=$(echo "$STATUS_RESP" | jq 'has("available_ports")')

if [ "$HAS_RESPONDERS" = "true" ] && [ "$HAS_PORTS" = "true" ]; then
    pass "RSA-2: RS485 status endpoint returns expected structure"
else
    fail "RSA-2: RS485 status response missing fields"
fi

# =============================================================================
# Category RSS: RS485 Stress Tests
# =============================================================================

echo ""
echo "--- Category RSS: RS485 Stress Tests ---"
echo ""

# RSS-1: Extended Duration (30s)
log "RSS-1: Extended Duration RS485 Test (30s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":30,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"RS485Extended",
        "channelConfigs":[{"channel":"CH 1","trafficType":"rs485-standard"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RSS-1: Failed to start test"
else
    wait_for_completion "$SESSION" 50
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    COMMANDS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.commandsSent // 0')
    SUCCESS_RATE=$(echo "$METRICS" | jq '.segments[0].channels[0].rs485Metrics.successRatePercent // 0')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # At 50 commands/sec for 30s, expect ~1500 commands
    if (( $(echo "$COMMANDS_SENT > 1000" | bc -l) )); then
        log "  Commands sent: $COMMANDS_SENT, Success: ${SUCCESS_RATE}%"
        if (( $(echo "$SUCCESS_RATE > 95" | bc -l) )); then
            pass "RSS-1: Extended test completed (cmds=$COMMANDS_SENT, success=${SUCCESS_RATE}%)"
        else
            fail "RSS-1: Low success rate ${SUCCESS_RATE}%"
        fi
    else
        fail "RSS-1: Too few commands sent ($COMMANDS_SENT)"
    fi
fi
sleep 15

# RSS-2: All RS485 Profiles Sequentially
log "RSS-2: All RS485 Profiles (slow->standard->fast)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":24,
    "test_method":"event-chunked",
    "events":[
        {"time":0,"name":"Slow","channelConfigs":[{"channel":"CH 1","trafficType":"rs485-slow"}]},
        {"time":8,"name":"Standard","channelConfigs":[{"channel":"CH 1","trafficType":"rs485-standard"}]},
        {"time":16,"name":"Fast","channelConfigs":[{"channel":"CH 1","trafficType":"rs485-fast"}]}
    ]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "RSS-2: Failed to start test"
else
    wait_for_completion "$SESSION" 45
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    # Check all 3 segments have rs485Metrics
    SEG_COUNT=$(echo "$METRICS" | jq '.segments | length')
    RS485_COUNT=0
    for i in $(seq 0 $((SEG_COUNT-1))); do
        HAS=$(echo "$METRICS" | jq ".segments[$i].channels[0].rs485Metrics != null")
        [ "$HAS" = "true" ] && ((RS485_COUNT++))
    done

    if [ $RS485_COUNT -eq 3 ]; then
        pass "RSS-2: All 3 RS485 profiles completed with metrics"
    else
        fail "RSS-2: Only $RS485_COUNT/3 segments have rs485Metrics"
    fi
fi
sleep 15

# =============================================================================
# Summary
# =============================================================================

echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
echo "========================================"

# Return number of failures as exit code
exit $FAIL
