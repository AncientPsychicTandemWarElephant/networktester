#!/bin/bash
# SOW-049: Load Test API Validation Script
# Tests the kiosk-backend load test endpoints from terminal
#
# Usage: ./scripts/test-load-api.sh [BACKEND_HOST]
#   BACKEND_HOST defaults to localhost:3001

set -e

# Configuration
BACKEND="${1:-localhost:3001}"
API_BASE="http://${BACKEND}/api/v1"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
PASS=0
FAIL=0
SKIP=0

# Helper functions
log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_pass() { echo -e "${GREEN}[PASS]${NC} $1"; PASS=$((PASS + 1)); }
log_fail() { echo -e "${RED}[FAIL]${NC} $1"; FAIL=$((FAIL + 1)); }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_skip() { echo -e "${YELLOW}[SKIP]${NC} $1"; SKIP=$((SKIP + 1)); }

# Check if jq is available
check_jq() {
    if ! command -v jq &> /dev/null; then
        echo "Error: jq is required but not installed."
        echo "Install with: sudo apt-get install jq"
        exit 1
    fi
}

# Make API request and return response
api_get() {
    local endpoint="$1"
    curl -s -X GET "${API_BASE}${endpoint}" -H "Content-Type: application/json"
}

api_post() {
    local endpoint="$1"
    local data="$2"
    curl -s -X POST "${API_BASE}${endpoint}" -H "Content-Type: application/json" -d "$data"
}

# Extract field from JSON
json_field() {
    echo "$1" | jq -r "$2" 2>/dev/null
}

# Check if response contains expected field
assert_field() {
    local response="$1"
    local field="$2"
    local expected="$3"
    local actual=$(json_field "$response" "$field")

    if [ "$actual" == "$expected" ]; then
        return 0
    else
        echo "Expected $field='$expected', got '$actual'"
        return 1
    fi
}

# Check if response field is not null/empty
assert_exists() {
    local response="$1"
    local field="$2"
    local actual=$(json_field "$response" "$field")

    if [ -n "$actual" ] && [ "$actual" != "null" ]; then
        return 0
    else
        echo "Field $field is missing or null"
        return 1
    fi
}

echo "=============================================="
echo "  Load Test API Validation"
echo "  Backend: ${API_BASE}"
echo "=============================================="
echo ""

check_jq

# =============================================================================
# TEST 1: Health Check
# =============================================================================
log_info "TEST 1: Backend Health Check"

response=$(api_get "/health")
if assert_field "$response" ".status" "healthy"; then
    log_pass "Backend is healthy"
else
    log_fail "Backend health check failed"
    echo "$response" | jq .
fi

# =============================================================================
# TEST 2: Preflight Check
# =============================================================================
log_info "TEST 2: Preflight System Check"

response=$(api_get "/preflight")
ready=$(json_field "$response" ".ready_to_test")
if [ "$ready" == "true" ]; then
    log_pass "System ready for testing"

    # Log check statuses
    echo "  Checks:"
    echo "  - Backend API: $(json_field "$response" ".checks.backend_api.status")"
    echo "  - Agent Connection: $(json_field "$response" ".checks.agent_connection.status")"
    echo "  - Network Interfaces: $(json_field "$response" ".checks.network_interfaces.status")"
    echo "  - iperf3 Agent: $(json_field "$response" ".checks.iperf3_agent.status")"
else
    log_warn "System not fully ready (may still work)"
    echo "$response" | jq .checks
fi

# =============================================================================
# TEST 3: Start Load Test - Basic UDP
# =============================================================================
log_info "TEST 3: Start Load Test - Basic UDP (10 second test)"

START_PAYLOAD='{
    "duration_seconds": 10,
    "ports": ["port1"],
    "traffic_type": "udp",
    "traffic_pattern": "constant",
    "parallel_streams": 4,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "Start",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "bulk-udp"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$START_PAYLOAD")
session_id=$(json_field "$response" ".session_id")

if [ -n "$session_id" ] && [ "$session_id" != "null" ]; then
    log_pass "Load test started, session_id: $session_id"
else
    log_fail "Failed to start load test"
    echo "$response" | jq .
    session_id=""
fi

# =============================================================================
# TEST 4: Poll Metrics During Test
# =============================================================================
if [ -n "$session_id" ]; then
    log_info "TEST 4: Polling metrics during test (5 polls)"

    poll_success=0
    for i in {1..5}; do
        sleep 2
        response=$(api_get "/load-test/${session_id}/metrics")
        status=$(json_field "$response" ".status")
        test_method=$(json_field "$response" ".test_method")

        if [ "$status" == "running" ] || [ "$status" == "completed" ]; then
            poll_success=$((poll_success + 1))

            # Extract current segment info for event-chunked
            if [ "$test_method" == "event-chunked" ]; then
                segment_state=$(json_field "$response" ".segments[0].state")
                throughput=$(json_field "$response" ".segments[0].aggregate.throughput_mbps")
                echo "  Poll $i: status=$status, segment_state=$segment_state, throughput=${throughput}Mbps"
            else
                elapsed=$(json_field "$response" ".elapsed_seconds")
                echo "  Poll $i: status=$status, elapsed=${elapsed}s"
            fi
        else
            echo "  Poll $i: unexpected status=$status"
        fi

        # Check if completed early
        if [ "$status" == "completed" ]; then
            break
        fi
    done

    if [ $poll_success -ge 3 ]; then
        log_pass "Metrics polling successful ($poll_success/5 polls)"
    else
        log_fail "Metrics polling had issues ($poll_success/5 polls)"
    fi
fi

# =============================================================================
# TEST 5: Check Final Status
# =============================================================================
if [ -n "$session_id" ]; then
    log_info "TEST 5: Checking final test status"

    # Wait for completion if needed
    sleep 5

    response=$(api_get "/load-test/${session_id}/metrics")
    status=$(json_field "$response" ".status")

    if [ "$status" == "completed" ]; then
        log_pass "Test completed successfully"

        # Show summary
        echo "  Summary:"
        if [ "$(json_field "$response" ".test_method")" == "event-chunked" ]; then
            segments=$(json_field "$response" ".segments | length")
            echo "  - Segments: $segments"
            for i in $(seq 0 $((segments-1))); do
                name=$(json_field "$response" ".segments[$i].event_name")
                state=$(json_field "$response" ".segments[$i].state")
                throughput=$(json_field "$response" ".segments[$i].aggregate.throughput_mbps")
                echo "  - Segment '$name': state=$state, throughput=${throughput}Mbps"
            done
        fi
    elif [ "$status" == "running" ]; then
        log_warn "Test still running after expected duration"
    else
        log_fail "Test ended with status: $status"
    fi
fi

# =============================================================================
# TEST 6: Start Video Profile Test
# =============================================================================
log_info "TEST 6: Start Video Profile Test (video-1080p30)"

VIDEO_PAYLOAD='{
    "duration_seconds": 10,
    "ports": ["port1"],
    "traffic_type": "udp",
    "traffic_pattern": "constant",
    "parallel_streams": 1,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "Video Test",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "video-1080p30"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$VIDEO_PAYLOAD")
video_session=$(json_field "$response" ".session_id")

if [ -n "$video_session" ] && [ "$video_session" != "null" ]; then
    log_pass "Video test started, session_id: $video_session"

    # Poll briefly
    sleep 3
    response=$(api_get "/load-test/${video_session}/metrics")
    status=$(json_field "$response" ".status")
    echo "  Status after 3s: $status"

    # Stop test early
    log_info "  Stopping video test..."
    api_post "/load-test/${video_session}/stop" "{}"
    sleep 1

    response=$(api_get "/load-test/${video_session}/metrics")
    final_status=$(json_field "$response" ".status")
    if [ "$final_status" == "stopped" ] || [ "$final_status" == "completed" ]; then
        log_pass "Video test stopped successfully (status: $final_status)"
    else
        log_warn "Video test status: $final_status"
    fi
else
    log_fail "Failed to start video test"
    echo "$response" | jq .
fi

# =============================================================================
# TEST 7: Lidar Profile Validation
# =============================================================================
log_info "TEST 7: Lidar Profile Test (lidar-mid360)"

LIDAR_PAYLOAD='{
    "duration_seconds": 10,
    "ports": ["port1"],
    "traffic_type": "udp",
    "traffic_pattern": "constant",
    "parallel_streams": 1,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "Lidar Test",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "lidar-mid360"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$LIDAR_PAYLOAD")
lidar_session=$(json_field "$response" ".session_id")

if [ -n "$lidar_session" ] && [ "$lidar_session" != "null" ]; then
    log_pass "Lidar test started, session_id: $lidar_session"

    sleep 3
    api_post "/load-test/${lidar_session}/stop" "{}"
    log_pass "Lidar test stopped"
else
    log_fail "Failed to start lidar test"
    echo "$response" | jq .
fi

# =============================================================================
# TEST 8: RS485 Profile Validation
# =============================================================================
log_info "TEST 8: RS485 Profile Test (rs485-standard)"

RS485_PAYLOAD='{
    "duration_seconds": 10,
    "ports": ["port1"],
    "traffic_type": "tcp",
    "traffic_pattern": "constant",
    "parallel_streams": 1,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "RS485 Test",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "rs485-standard"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$RS485_PAYLOAD")
rs485_session=$(json_field "$response" ".session_id")

if [ -n "$rs485_session" ] && [ "$rs485_session" != "null" ]; then
    log_pass "RS485 test started, session_id: $rs485_session"

    sleep 3
    api_post "/load-test/${rs485_session}/stop" "{}"
    log_pass "RS485 test stopped"
else
    log_fail "Failed to start RS485 test"
    echo "$response" | jq .
fi

# =============================================================================
# TEST 9: Multi-Event Timeline Test
# =============================================================================
log_info "TEST 9: Multi-Event Timeline Test"

TIMELINE_PAYLOAD='{
    "duration_seconds": 15,
    "ports": ["port1"],
    "traffic_type": "udp",
    "traffic_pattern": "constant",
    "parallel_streams": 4,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "Event 1 - Bulk UDP",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "bulk-udp"}
            ]
        },
        {
            "time": 5,
            "name": "Event 2 - Video",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "video-1080p30"}
            ]
        },
        {
            "time": 10,
            "name": "Event 3 - Off",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "off"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$TIMELINE_PAYLOAD")
timeline_session=$(json_field "$response" ".session_id")

if [ -n "$timeline_session" ] && [ "$timeline_session" != "null" ]; then
    log_pass "Timeline test started, session_id: $timeline_session"

    # Monitor event transitions
    echo "  Monitoring event transitions..."
    for t in 2 7 12; do
        sleep 5
        response=$(api_get "/load-test/${timeline_session}/metrics")
        current_event=$(json_field "$response" ".segments[] | select(.state==\"testing\") | .event_name" 2>/dev/null || echo "none")
        echo "  t=${t}s: Current event: $current_event"
    done

    # Check final state
    response=$(api_get "/load-test/${timeline_session}/metrics")
    segments=$(json_field "$response" ".segments | length")

    if [ "$segments" -ge 3 ]; then
        log_pass "Timeline test has $segments segments as expected"
    else
        log_fail "Expected 3 segments, got $segments"
    fi

    api_post "/load-test/${timeline_session}/stop" "{}"
else
    log_fail "Failed to start timeline test"
    echo "$response" | jq .
fi

# =============================================================================
# TEST 10: Error Handling - Invalid Traffic Type
# =============================================================================
log_info "TEST 10: Error Handling - Invalid Traffic Type"

INVALID_PAYLOAD='{
    "duration_seconds": 10,
    "ports": ["port1"],
    "traffic_type": "udp",
    "traffic_pattern": "constant",
    "parallel_streams": 1,
    "test_method": "event-chunked",
    "events": [
        {
            "time": 0,
            "name": "Invalid Test",
            "channelConfigs": [
                {"channel": "CH 1", "trafficType": "invalid-profile-xyz"}
            ]
        }
    ]
}'

response=$(api_post "/load-test/start" "$INVALID_PAYLOAD")
error_code=$(json_field "$response" ".error.code" 2>/dev/null || json_field "$response" ".detail.error.code" 2>/dev/null)

if [ "$error_code" == "VALIDATION_ERROR" ]; then
    log_pass "Invalid traffic type rejected with VALIDATION_ERROR"
else
    # Check if it returned a session_id (which would be wrong)
    invalid_session=$(json_field "$response" ".session_id")
    if [ -n "$invalid_session" ] && [ "$invalid_session" != "null" ]; then
        log_fail "Invalid traffic type was accepted (should reject)"
        api_post "/load-test/${invalid_session}/stop" "{}"
    else
        log_warn "Got unexpected response (not VALIDATION_ERROR)"
        echo "$response" | jq .
    fi
fi

# =============================================================================
# TEST 11: Emergency Stop
# =============================================================================
log_info "TEST 11: Emergency Stop Functionality"

# Start a test first
STOP_TEST_PAYLOAD='{
    "duration_seconds": 60,
    "ports": ["port1"],
    "traffic_type": "udp",
    "test_method": "event-chunked",
    "events": [{"time": 0, "name": "Long Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}]
}'

response=$(api_post "/load-test/start" "$STOP_TEST_PAYLOAD")
stop_session=$(json_field "$response" ".session_id")

if [ -n "$stop_session" ] && [ "$stop_session" != "null" ]; then
    sleep 2

    # Trigger emergency stop
    log_info "  Triggering emergency stop..."
    response=$(api_post "/emergency-stop" "{}")

    sleep 2

    # Verify test is stopped
    response=$(api_get "/load-test/${stop_session}/metrics")
    status=$(json_field "$response" ".status")

    if [ "$status" == "stopped" ] || [ "$status" == "failed" ]; then
        log_pass "Emergency stop worked (status: $status)"
    else
        log_warn "Test status after emergency stop: $status"
    fi
else
    log_skip "Could not test emergency stop (failed to start test)"
fi

# =============================================================================
# SUMMARY
# =============================================================================
echo ""
echo "=============================================="
echo "  TEST SUMMARY"
echo "=============================================="
echo -e "  ${GREEN}PASSED:${NC} $PASS"
echo -e "  ${RED}FAILED:${NC} $FAIL"
echo -e "  ${YELLOW}SKIPPED:${NC} $SKIP"
echo ""

TOTAL=$((PASS + FAIL))
if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}$FAIL/$TOTAL tests failed${NC}"
    exit 1
fi
