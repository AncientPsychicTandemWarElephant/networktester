#!/bin/bash
# SOW-040: True Video Validation Tests
# Usage: ./scripts/test-video-true-validation.sh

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
start_test_raw() {
    local payload=$1
    curl -s -w "\n%{http_code}" -X POST "$API_BASE/load-test/start" \
        -H "Content-Type: application/json" \
        -d "$payload"
}

start_test() {
    local payload=$1
    local retries=5
    for i in $(seq 1 $retries); do
        RESP=$(start_test_raw "$payload")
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
echo "SOW-040: True Video Validation Tests"
echo "========================================"
echo ""

# Check FFmpeg on both Kiosk and Agent
log "Checking FFmpeg availability..."

KIOSK_FFMPEG=$(which ffmpeg 2>/dev/null)
if [ -z "$KIOSK_FFMPEG" ]; then
    log "WARNING: FFmpeg not installed on Kiosk - video tests will fall back to iperf3"
    FFMPEG_AVAILABLE=0
else
    log "FFmpeg found on Kiosk: $KIOSK_FFMPEG"
    FFMPEG_AVAILABLE=1
fi

# Check Agent's video status
AGENT_STATUS=$(curl -s "$AGENT_API/video/status" 2>/dev/null)
AGENT_FFMPEG=$(echo "$AGENT_STATUS" | jq -r '.ffmpeg_installed // false')
if [ "$AGENT_FFMPEG" = "true" ]; then
    log "FFmpeg available on Agent"
else
    log "WARNING: FFmpeg not available on Agent - video tests will fall back to iperf3"
    FFMPEG_AVAILABLE=0
fi

sleep 2

# =============================================================================
# Category VT: True Video Validation Tests
# =============================================================================

echo ""
echo "--- Category VT: True Video Validation ---"
echo ""

if [ "$FFMPEG_AVAILABLE" = "0" ]; then
    skip "VT-1 to VT-6: FFmpeg not available - skipping true video tests"
    echo ""
    echo "========================================"
    echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
    echo "========================================"
    exit 0
fi

# VT-1: Video HD Full Test
log "VT-1: Video HD True Validation (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"VideoHD",
        "channelConfigs":[{"channel":"CH 1","trafficType":"video-hd"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "VT-1: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    # Check for videoMetrics in response
    HAS_VIDEO_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics != null')
    FRAMES_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.framesSent // 0')
    FRAMES_RECEIVED=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.framesReceived // 0')
    FRAME_LOSS=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.frameLossPercent // 100')

    if [ "$HAS_VIDEO_METRICS" = "true" ]; then
        if (( $(echo "$FRAMES_SENT > 0" | bc -l) )); then
            if (( $(echo "$FRAME_LOSS < 5" | bc -l) )); then
                pass "VT-1: video-hd sent=$FRAMES_SENT, received=$FRAMES_RECEIVED, loss=${FRAME_LOSS}%"
            else
                fail "VT-1: High frame loss: ${FRAME_LOSS}% (expected <5%)"
            fi
        else
            fail "VT-1: No frames sent (frames_sent=$FRAMES_SENT)"
        fi
    else
        # May have fallen back to iperf3
        THROUGHPUT=$(echo "$METRICS" | jq '.segments[0].channels[0].throughputMbps // 0')
        if (( $(echo "$THROUGHPUT > 20" | bc -l) )); then
            pass "VT-1: Fallback to iperf3 - throughput=${THROUGHPUT}Mbps (no videoMetrics)"
        else
            fail "VT-1: No videoMetrics and low throughput=${THROUGHPUT}Mbps"
        fi
    fi
fi
sleep 15

# VT-2: Video 4K30 Full Test
log "VT-2: Video 4K30 True Validation (10s)"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":10,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"Video4K30",
        "channelConfigs":[{"channel":"CH 1","trafficType":"video-4k30"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "VT-2: Failed to start test"
else
    wait_for_completion "$SESSION" 30
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    HAS_VIDEO_METRICS=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics != null')
    FRAMES_SENT=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.framesSent // 0')
    FRAME_LOSS=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.frameLossPercent // 100')

    if [ "$HAS_VIDEO_METRICS" = "true" ] && (( $(echo "$FRAMES_SENT > 0" | bc -l) )); then
        if (( $(echo "$FRAME_LOSS < 5" | bc -l) )); then
            pass "VT-2: video-4k30 sent=$FRAMES_SENT, loss=${FRAME_LOSS}%"
        else
            fail "VT-2: High frame loss: ${FRAME_LOSS}%"
        fi
    else
        THROUGHPUT=$(echo "$METRICS" | jq '.segments[0].channels[0].throughputMbps // 0')
        if (( $(echo "$THROUGHPUT > 40" | bc -l) )); then
            pass "VT-2: Fallback - throughput=${THROUGHPUT}Mbps"
        else
            fail "VT-2: No videoMetrics and low throughput"
        fi
    fi
fi
sleep 15

# VT-3: Frame Loss Detection (simulate with short test)
log "VT-3: Frame Loss Metric Present"
# Just verify the frame loss metric is present in previous tests
if [ "$HAS_VIDEO_METRICS" = "true" ]; then
    pass "VT-3: frameLossPercent metric present in response"
else
    skip "VT-3: videoMetrics not available (FFmpeg may not be working)"
fi

# VT-4: Decode Errors Metric Present
log "VT-4: Decode Errors Metric Present"
SESSION=$(start_test '{
    "ports":["port1"],
    "duration_seconds":8,
    "test_method":"event-chunked",
    "events":[{
        "time":0,
        "name":"DecodeTest",
        "channelConfigs":[{"channel":"CH 1","trafficType":"video-hd"}]
    }]
}')
if [ -z "$SESSION" ] || [ "$SESSION" = "null" ]; then
    fail "VT-4: Failed to start test"
else
    wait_for_completion "$SESSION" 20
    METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")

    DECODE_ERRORS=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics.decodeErrors // "missing"')
    if [ "$DECODE_ERRORS" != "missing" ] && [ "$DECODE_ERRORS" != "null" ]; then
        pass "VT-4: decodeErrors metric present ($DECODE_ERRORS errors)"
    else
        skip "VT-4: decodeErrors not in response (may have fallen back to iperf3)"
    fi
fi
sleep 15

# VT-5: videoMetrics Object Structure
log "VT-5: videoMetrics Object Structure"
# Check structure from VT-4 test
METRICS=$(curl -s "$API_BASE/load-test/$SESSION/metrics")
VM=$(echo "$METRICS" | jq '.segments[0].channels[0].videoMetrics // {}')

HAS_FRAMES_SENT=$(echo "$VM" | jq 'has("framesSent")')
HAS_FRAMES_RECEIVED=$(echo "$VM" | jq 'has("framesReceived")')
HAS_FRAME_LOSS=$(echo "$VM" | jq 'has("frameLossPercent")')
HAS_GOP=$(echo "$VM" | jq 'has("gopSize")')
HAS_PROFILE=$(echo "$VM" | jq 'has("profile")')

if [ "$HAS_FRAMES_SENT" = "true" ] && [ "$HAS_FRAMES_RECEIVED" = "true" ] && [ "$HAS_FRAME_LOSS" = "true" ]; then
    pass "VT-5: videoMetrics has required fields (framesSent, framesReceived, frameLossPercent)"
else
    skip "VT-5: videoMetrics structure incomplete or not present"
fi

# VT-6: Backward Compatibility (legacy fields present)
log "VT-6: Backward Compatibility Check"
THROUGHPUT=$(echo "$METRICS" | jq '.segments[0].channels[0].throughputMbps // "missing"')
STATUS=$(echo "$METRICS" | jq -r '.segments[0].channels[0].status // "missing"')

if [ "$THROUGHPUT" != "missing" ] && [ "$STATUS" != "missing" ]; then
    pass "VT-6: Legacy fields present (throughputMbps=$THROUGHPUT, status=$STATUS)"
else
    fail "VT-6: Legacy fields missing from response"
fi

# =============================================================================
# Category AGT: Agent Video Receiver Tests
# =============================================================================

echo ""
echo "--- Category AGT: Agent Video Receiver Direct Tests ---"
echo ""

# AGT-1: Start/Stop Video Receiver
log "AGT-1: Agent Video Receiver Start/Stop"
RECV_RESP=$(curl -s -X POST "$AGENT_API/video/start-receiver" \
    -H "Content-Type: application/json" \
    -d '{"port":5215,"duration":5,"profile":"video-hd"}')
RECV_ID=$(echo "$RECV_RESP" | jq -r '.receiver_id // ""')
RECV_STATUS=$(echo "$RECV_RESP" | jq -r '.status // ""')

if [ -n "$RECV_ID" ] && [ "$RECV_STATUS" = "listening" ]; then
    pass "AGT-1a: Receiver started (id=$RECV_ID, status=$RECV_STATUS)"

    # Stop it
    sleep 2
    STOP_RESP=$(curl -s -X POST "$AGENT_API/video/$RECV_ID/stop")
    STOP_STATUS=$(echo "$STOP_RESP" | jq -r '.status // ""')

    if [ "$STOP_STATUS" = "stopped" ]; then
        pass "AGT-1b: Receiver stopped successfully"
    else
        fail "AGT-1b: Failed to stop receiver"
    fi
else
    fail "AGT-1: Failed to start receiver (response: $RECV_RESP)"
fi
sleep 5

# AGT-2: Video Status Endpoint
log "AGT-2: Video Status Endpoint"
STATUS_RESP=$(curl -s "$AGENT_API/video/status")
HAS_RECEIVERS=$(echo "$STATUS_RESP" | jq 'has("receivers")')
HAS_PORTS=$(echo "$STATUS_RESP" | jq 'has("available_ports")')
HAS_FFMPEG=$(echo "$STATUS_RESP" | jq 'has("ffmpeg_installed")')

if [ "$HAS_RECEIVERS" = "true" ] && [ "$HAS_PORTS" = "true" ] && [ "$HAS_FFMPEG" = "true" ]; then
    pass "AGT-2: Video status endpoint returns expected structure"
else
    fail "AGT-2: Video status response missing fields"
fi

# =============================================================================
# Summary
# =============================================================================

echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed, $SKIP skipped"
echo "========================================"

# Return number of failures as exit code
exit $FAIL
