#!/bin/bash
# SOW-045: Lidar Traffic Simulation Validation Tests
# Usage: ./scripts/test-lidar-validation.sh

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
echo "SOW-045: Lidar Traffic Simulation Tests"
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
# Category LID: Lidar Profile Tests
# =============================================================================

echo ""
echo "--- Category LID: Lidar Profile Tests ---"
echo ""

# LID-1: VLP-16 Profile (16-beam, 6.4 Mbps)
log "LID-1: Lidar VLP-16 Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"LidarVLP16",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LID-1: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    # Check for lidarMetrics in response
    HAS_LIDAR_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics != null')
    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    PACKETS_RECV=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsReceived // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    ROTATIONS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.rotationsSent // 0')
    ACTUAL_HZ=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.actualRotationHz // 0')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    if [ "$HAS_LIDAR_METRICS" = "true" ]; then
        if (( $(echo "$PACKETS_SENT > 0" | bc -l) )); then
            log "  Packets: sent=$PACKETS_SENT, received=$PACKETS_RECV"
            log "  Loss: ${LOSS_PERCENT}%, Rotations: $ROTATIONS, Hz: $ACTUAL_HZ"
            log "  Status: $STATUS"

            # VLP-16: 10s * 20Hz * 40 packets = 8000 expected
            if (( $(echo "$PACKETS_SENT > 7000" | bc -l) )); then
                if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
                    pass "LID-1: lidar-vlp16 test completed (status=$STATUS, loss=${LOSS_PERCENT}%)"
                else
                    fail "LID-1: lidar-vlp16 test failed (status=$STATUS)"
                fi
            else
                fail "LID-1: Too few packets sent ($PACKETS_SENT, expected ~8000)"
            fi
        else
            fail "LID-1: No packets sent"
        fi
    else
        fail "LID-1: No lidarMetrics in response"
    fi
fi
sleep 15

# LID-2: VLP-32 Profile (32-beam, 12.8 Mbps)
log "LID-2: Lidar VLP-32 Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"LidarVLP32",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp32"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LID-2: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_LIDAR_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics != null')
    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # VLP-32: 10s * 20Hz * 80 packets = 16000 expected
    if [ "$HAS_LIDAR_METRICS" = "true" ] && (( $(echo "$PACKETS_SENT > 14000" | bc -l) )); then
        log "  Packets sent: $PACKETS_SENT, Loss: ${LOSS_PERCENT}%"
        if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
            pass "LID-2: lidar-vlp32 test completed (status=$STATUS)"
        else
            fail "LID-2: lidar-vlp32 test failed (status=$STATUS)"
        fi
    else
        fail "LID-2: No lidarMetrics or insufficient packets ($PACKETS_SENT)"
    fi
fi
sleep 15

# LID-3: OS1-64 Profile (64-beam, 38 Mbps)
log "LID-3: Lidar OS1-64 Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"LidarOS164",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-os1-64"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LID-3: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_LIDAR_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics != null')
    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # OS1-64: 10s * 20Hz * 200 packets = 40000 expected
    if [ "$HAS_LIDAR_METRICS" = "true" ] && (( $(echo "$PACKETS_SENT > 35000" | bc -l) )); then
        log "  Packets sent: $PACKETS_SENT, Loss: ${LOSS_PERCENT}%"
        if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
            pass "LID-3: lidar-os1-64 test completed (status=$STATUS)"
        else
            fail "LID-3: lidar-os1-64 test failed (status=$STATUS)"
        fi
    else
        fail "LID-3: No lidarMetrics or insufficient packets ($PACKETS_SENT)"
    fi
fi
sleep 15

# LID-4: Livox MID-360 Profile (solid-state, 25 Mbps)
log "LID-4: Livox MID-360 Profile (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"LidarMID360",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LID-4: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_LIDAR_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics != null')
    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # MID-360: 10s * 10Hz * 200 packets = 2000 expected
    if [ "$HAS_LIDAR_METRICS" = "true" ] && (( $(echo "$PACKETS_SENT > 1800" | bc -l) )); then
        log "  Packets sent: $PACKETS_SENT, Loss: ${LOSS_PERCENT}%"
        if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "degraded" ]; then
            pass "LID-4: lidar-mid360 test completed (status=$STATUS)"
        else
            fail "LID-4: lidar-mid360 test failed (status=$STATUS)"
        fi
    else
        fail "LID-4: No lidarMetrics or insufficient packets ($PACKETS_SENT)"
    fi
fi
sleep 15

# =============================================================================
# Category LIDM: Lidar Metrics Verification
# =============================================================================

echo ""
echo "--- Category LIDM: Lidar Metrics Verification ---"
echo ""

# LIDM-1: Verify lidarMetrics structure
log "LIDM-1: lidarMetrics Object Structure"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":8,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"MetricsTest",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LIDM-1: Failed to start test"
else
    wait_for_completion "$SESSION" 25
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")
    LIDARM=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics // {}')

    # Check required fields per SOW-045 section 6.1
    HAS_PROFILE=$(echo "$LIDARM" | jq 'has("profile")')
    HAS_SENSOR=$(echo "$LIDARM" | jq 'has("sensorName")')
    HAS_PKT_SENT=$(echo "$LIDARM" | jq 'has("packetsSent")')
    HAS_PKT_RECV=$(echo "$LIDARM" | jq 'has("packetsReceived")')
    HAS_LOSS=$(echo "$LIDARM" | jq 'has("lossPercent")')
    HAS_OOO=$(echo "$LIDARM" | jq 'has("outOfOrderCount")')
    HAS_ROT_SENT=$(echo "$LIDARM" | jq 'has("rotationsSent")')
    HAS_ROT_COMPLETE=$(echo "$LIDARM" | jq 'has("rotationsComplete")')
    HAS_SCAN_LOSS=$(echo "$LIDARM" | jq 'has("scanLossPercent")')
    HAS_GAP_EVENTS=$(echo "$LIDARM" | jq 'has("gapEvents")')
    HAS_ACTUAL_HZ=$(echo "$LIDARM" | jq 'has("actualRotationHz")')
    HAS_TARGET_HZ=$(echo "$LIDARM" | jq 'has("targetRotationHz")')

    FIELDS_OK=0
    [ "$HAS_PROFILE" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_SENSOR" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_PKT_SENT" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_PKT_RECV" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_LOSS" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_OOO" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_ROT_SENT" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_ROT_COMPLETE" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_SCAN_LOSS" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_GAP_EVENTS" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_ACTUAL_HZ" = "true" ] && ((FIELDS_OK++))
    [ "$HAS_TARGET_HZ" = "true" ] && ((FIELDS_OK++))

    if [ $FIELDS_OK -ge 10 ]; then
        pass "LIDM-1: lidarMetrics has $FIELDS_OK/12 required fields"
    else
        fail "LIDM-1: lidarMetrics missing fields ($FIELDS_OK/12)"
        log "  Response: $LIDARM"
    fi
fi
sleep 15

# LIDM-2: Rotation Timing Accuracy
log "LIDM-2: Rotation Timing Accuracy"
METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")
ACTUAL_HZ=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.actualRotationHz // 0')
TARGET_HZ=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.targetRotationHz // 20')

if (( $(echo "$ACTUAL_HZ > 0" | bc -l) )); then
    # Check if within ±10% of target (20Hz)
    LOW=$(echo "$TARGET_HZ * 0.9" | bc -l)
    HIGH=$(echo "$TARGET_HZ * 1.1" | bc -l)
    if (( $(echo "$ACTUAL_HZ >= $LOW && $ACTUAL_HZ <= $HIGH" | bc -l) )); then
        pass "LIDM-2: Rotation timing accurate (${ACTUAL_HZ}Hz vs target ${TARGET_HZ}Hz)"
    else
        fail "LIDM-2: Rotation timing outside ±10% (${ACTUAL_HZ}Hz vs ${TARGET_HZ}Hz)"
    fi
else
    fail "LIDM-2: No rotation rate data"
fi

# =============================================================================
# Category LIDA: Agent Lidar Direct Tests
# =============================================================================

echo ""
echo "--- Category LIDA: Agent Lidar Direct Tests ---"
echo ""

# LIDA-1: Start/Stop Lidar Validator
log "LIDA-1: Agent Lidar Validator Start/Stop"
VAL_RESP=$(curl -s -X POST "$AGENT_API/lidar/start-validator" \
    -H "Content-Type: application/json" \
    -d '{"port":5235,"duration":5,"profile":"lidar-vlp16"}')
VAL_ID=$(echo "$VAL_RESP" | jq -r '.validator_id // ""')
VAL_STATUS=$(echo "$VAL_RESP" | jq -r '.status // ""')

if [ -n "$VAL_ID" ] && [ "$VAL_STATUS" = "listening" ]; then
    pass "LIDA-1a: Validator started (id=$VAL_ID, status=$VAL_STATUS)"

    # Stop it
    sleep 2
    STOP_RESP=$(curl -s -X POST "$AGENT_API/lidar/$VAL_ID/stop")
    STOP_STATUS=$(echo "$STOP_RESP" | jq -r '.status // ""')

    if [ "$STOP_STATUS" = "stopped" ]; then
        pass "LIDA-1b: Validator stopped successfully"
    else
        fail "LIDA-1b: Failed to stop validator"
    fi
else
    fail "LIDA-1: Failed to start validator (response: $VAL_RESP)"
fi
sleep 5

# LIDA-2: Lidar Status Endpoint
log "LIDA-2: Lidar Status Endpoint"
STATUS_RESP=$(curl -s "$AGENT_API/lidar/status")
HAS_VALIDATORS=$(echo "$STATUS_RESP" | jq 'has("validators")')
HAS_PORTS=$(echo "$STATUS_RESP" | jq 'has("available_ports")')

if [ "$HAS_VALIDATORS" = "true" ] && [ "$HAS_PORTS" = "true" ]; then
    pass "LIDA-2: Lidar status endpoint returns expected structure"
else
    fail "LIDA-2: Lidar status response missing fields"
fi

# =============================================================================
# Category LIDS: Lidar Stress Tests
# =============================================================================

echo ""
echo "--- Category LIDS: Lidar Stress Tests ---"
echo ""

# LIDS-1: Extended Duration VLP-16 (30s)
log "LIDS-1: Extended Duration Lidar Test (30s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":30,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"LidarExtended",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LIDS-1: Failed to start test"
else
    wait_for_completion "$SESSION" 50
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    ROTATIONS=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.rotationsSent // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # VLP-16: 30s * 20Hz * 40 packets = 24000 expected
    # 30s * 20Hz = 600 rotations expected
    if (( $(echo "$PACKETS_SENT > 20000" | bc -l) )); then
        log "  Packets: $PACKETS_SENT, Rotations: $ROTATIONS, Loss: ${LOSS_PERCENT}%"
        if (( $(echo "$LOSS_PERCENT < 2" | bc -l) )); then
            pass "LIDS-1: Extended test completed (packets=$PACKETS_SENT, loss=${LOSS_PERCENT}%)"
        else
            fail "LIDS-1: High packet loss ${LOSS_PERCENT}%"
        fi
    else
        fail "LIDS-1: Too few packets sent ($PACKETS_SENT)"
    fi
fi
sleep 15

# LIDS-2: All Lidar Profiles Sequentially
log "LIDS-2: All Lidar Profiles (vlp16->vlp32->os1-64->mid360)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":32,
    "test_method":"event-chunked",
    "events":[
        {"time":0,"name":"VLP16","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]},
        {"time":8,"name":"VLP32","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp32"}]},
        {"time":16,"name":"OS164","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-os1-64"}]},
        {"time":24,"name":"MID360","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"}]}
    ]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LIDS-2: Failed to start test"
else
    wait_for_completion "$SESSION" 55
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    # Check all 4 segments have lidarMetrics
    SEG_COUNT=$(echo "$METRICS" | jq '.segments | length')
    LIDAR_COUNT=0
    for i in $(seq 0 $((SEG_COUNT-1))); do
        HAS=$(echo "$METRICS" | jq ".segments[$i].channels[0].lidarMetrics != null")
        [ "$HAS" = "true" ] && ((LIDAR_COUNT++))
    done

    if [ $LIDAR_COUNT -eq 4 ]; then
        pass "LIDS-2: All 4 Lidar profiles completed with metrics"
    else
        fail "LIDS-2: Only $LIDAR_COUNT/4 segments have lidarMetrics"
    fi
fi
sleep 15

# LIDS-3: High Throughput OS1-64 (30s at 38 Mbps)
log "LIDS-3: High Throughput OS1-64 (30s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":30,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"HighThroughput",
        "channelConfigs":[{"channel":"CH 1","trafficType":"lidar-os1-64"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "LIDS-3: Failed to start test"
else
    wait_for_completion "$SESSION" 50
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    PACKETS_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.packetsSent // 0')
    THROUGHPUT=$(echo "$METRICS" | jq '.segments[0].channels[0].throughputMbps // 0')
    LOSS_PERCENT=$(echo "$METRICS" | jq '.segments[0].channels[0].lidarMetrics.lossPercent // 100')
    STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "unknown"')

    # OS1-64: 30s * 20Hz * 200 packets = 120000 expected
    # Loss threshold of 2.5% matches max_loss_percent in profile for 38 Mbps traffic
    if (( $(echo "$PACKETS_SENT > 100000" | bc -l) )); then
        log "  Packets: $PACKETS_SENT, Throughput: ${THROUGHPUT}Mbps, Loss: ${LOSS_PERCENT}%"
        if (( $(echo "$LOSS_PERCENT < 2.5" | bc -l) )); then
            pass "LIDS-3: High throughput test completed (${THROUGHPUT}Mbps, loss=${LOSS_PERCENT}%)"
        else
            fail "LIDS-3: High packet loss ${LOSS_PERCENT}%"
        fi
    else
        fail "LIDS-3: Too few packets sent ($PACKETS_SENT)"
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
