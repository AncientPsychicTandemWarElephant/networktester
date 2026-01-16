#!/bin/bash
# SOW-103: 4-Channel Brix Comprehensive Stress Testing
# Usage: ./scripts/test-brix-stress.sh [category] [test_id]
#   Examples:
#     ./scripts/test-brix-stress.sh           # Run all tests
#     ./scripts/test-brix-stress.sh smoke     # Run smoke tests only
#     ./scripts/test-brix-stress.sh A         # Run category A only
#     ./scripts/test-brix-stress.sh A A1      # Run test A1 only

set -e

API="${API_URL:-http://localhost:3001/api/v1}"
RESULTS_DIR="docs/stress-test-results"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
REPORT_FILE="$RESULTS_DIR/brix-stress-$TIMESTAMP.json"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results tracking
declare -a TEST_RESULTS=()
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_pass() { echo -e "${GREEN}[PASS]${NC} $1"; }
log_fail() { echo -e "${RED}[FAIL]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }

# Helper function to run a load test and wait for completion
run_test() {
    local test_id=$1
    local description=$2
    local duration=$3
    local ports=$4      # JSON array: '["port1","port2"]'
    local events=$5     # JSON array of events
    local method=${6:-"event-chunked"}
    local min_throughput=${7:-0}
    local max_loss=${8:-100}

    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo ""
    log_info "=== Test $test_id: $description ==="
    log_info "Duration: ${duration}s, Method: $method"

    # Start the test
    local start_response=$(curl -s -X POST "$API/load-test/start" \
        -H "Content-Type: application/json" \
        -d "{
            \"ports\": $ports,
            \"duration_seconds\": $duration,
            \"test_method\": \"$method\",
            \"events\": $events
        }" 2>/dev/null)

    local session_id=$(echo "$start_response" | jq -r '.session_id // empty')

    if [ -z "$session_id" ]; then
        local error=$(echo "$start_response" | jq -r '.detail // .error // "Unknown error"')
        log_fail "$test_id: Could not start test - $error"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        TEST_RESULTS+=("{\"test\":\"$test_id\",\"status\":\"failed\",\"reason\":\"start_failed\"}")
        return 1
    fi

    log_info "Session started: $session_id"

    # Wait for test to complete with progress
    local elapsed=0
    local poll_interval=5
    while [ $elapsed -lt $((duration + 10)) ]; do
        sleep $poll_interval
        elapsed=$((elapsed + poll_interval))

        local status_response=$(curl -s "$API/load-test/$session_id/metrics" 2>/dev/null)
        local status=$(echo "$status_response" | jq -r '.status // "unknown"')

        if [ "$status" == "completed" ] || [ "$status" == "failed" ]; then
            break
        fi

        local current_elapsed=$(echo "$status_response" | jq -r '.elapsed // 0')
        echo -ne "\r  Progress: ${current_elapsed}s / ${duration}s    "
    done
    echo ""

    # Get final metrics
    local final_metrics=$(curl -s "$API/load-test/$session_id/metrics" 2>/dev/null)
    local final_status=$(echo "$final_metrics" | jq -r '.status // "unknown"')

    if [ "$final_status" != "completed" ]; then
        log_fail "$test_id: Test did not complete - status: $final_status"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        TEST_RESULTS+=("{\"test\":\"$test_id\",\"status\":\"failed\",\"reason\":\"incomplete\"}")
        return 1
    fi

    # Extract and display results
    echo "$final_metrics" | jq -r '
        .channel_metrics // {} | to_entries[] |
        "  \(.key): \(.value.throughput_mbps // 0 | floor) Mbps, Loss: \(.value.packet_loss_pct // 0)%"
    ' 2>/dev/null || echo "  (No channel metrics available)"

    # Basic validation - check if we got results
    local has_metrics=$(echo "$final_metrics" | jq 'has("channel_metrics")')
    if [ "$has_metrics" == "true" ]; then
        log_pass "$test_id: Completed successfully"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        TEST_RESULTS+=("{\"test\":\"$test_id\",\"status\":\"passed\",\"session_id\":\"$session_id\"}")
    else
        log_warn "$test_id: Completed but no metrics captured"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        TEST_RESULTS+=("{\"test\":\"$test_id\",\"status\":\"passed_no_metrics\",\"session_id\":\"$session_id\"}")
    fi

    return 0
}

# Smoke tests - quick validation
run_smoke_tests() {
    echo ""
    echo "=========================================="
    echo "  SMOKE TESTS - Quick Validation"
    echo "=========================================="

    # Check API health first
    log_info "Checking API health..."
    local health=$(curl -s "$API/health" 2>/dev/null)
    if [ -z "$health" ]; then
        log_fail "Backend API not responding at $API"
        exit 1
    fi
    log_pass "Backend API is healthy"

    # Check agent connection
    log_info "Checking agent connection..."
    local agent=$(curl -s "$API/agent/status" 2>/dev/null)
    local agent_status=$(echo "$agent" | jq -r '.status // "unknown"')
    if [ "$agent_status" != "connected" ]; then
        log_warn "Agent not connected (status: $agent_status)"
    else
        log_pass "Agent is connected"
    fi

    # S1: Single channel TCP - 10 seconds
    run_test "S1" "Single channel TCP (smoke)" 10 \
        '["port1"]' \
        '[{"time":0,"name":"Smoke-TCP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]'

    # S2: Single channel UDP - 10 seconds
    run_test "S2" "Single channel UDP (smoke)" 10 \
        '["port1"]' \
        '[{"time":0,"name":"Smoke-UDP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-udp"}]}]'

    # S3: Two channels TCP - 10 seconds
    run_test "S3" "Dual channel TCP (smoke)" 10 \
        '["port1","port2"]' \
        '[{"time":0,"name":"Smoke-Dual","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"}]}]'
}

# Category A: Bulk TCP Tests
run_category_A() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY A: Bulk TCP Throughput"
    echo "=========================================="

    run_test "A1" "Single channel TCP (30s)" 30 \
        '["port1"]' \
        '[{"time":0,"name":"TCP-Single","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]'

    run_test "A2" "Dual channel TCP (30s)" 30 \
        '["port1","port2"]' \
        '[{"time":0,"name":"TCP-Dual","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"}]}]'

    run_test "A3" "Triple channel TCP (30s)" 30 \
        '["port1","port2","port3"]' \
        '[{"time":0,"name":"TCP-Triple","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"}]}]'

    run_test "A4" "Quad channel TCP (60s)" 60 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"TCP-Quad","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"},{"channel":"CH 4","trafficType":"bulk-tcp"}]}]'
}

# Category B: Bulk UDP Tests
run_category_B() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY B: Bulk UDP Throughput"
    echo "=========================================="

    run_test "B1" "Single channel UDP (30s)" 30 \
        '["port1"]' \
        '[{"time":0,"name":"UDP-Single","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-udp"}]}]'

    run_test "B2" "Dual channel UDP (30s)" 30 \
        '["port1","port2"]' \
        '[{"time":0,"name":"UDP-Dual","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-udp"},{"channel":"CH 2","trafficType":"bulk-udp"}]}]'

    run_test "B3" "Quad channel UDP (60s)" 60 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"UDP-Quad","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-udp"},{"channel":"CH 2","trafficType":"bulk-udp"},{"channel":"CH 3","trafficType":"bulk-udp"},{"channel":"CH 4","trafficType":"bulk-udp"}]}]'
}

# Category C: Bidirectional Tests
run_category_C() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY C: Bidirectional Traffic"
    echo "=========================================="

    run_test "C1" "Single channel TCP bidir (30s)" 30 \
        '["port1"]' \
        '[{"time":0,"name":"BiDir-TCP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp-bidir"}]}]'

    run_test "C2" "Dual channel TCP bidir (60s)" 60 \
        '["port1","port2"]' \
        '[{"time":0,"name":"BiDir-Dual","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp-bidir"},{"channel":"CH 2","trafficType":"bulk-tcp-bidir"}]}]'

    run_test "C3" "Single channel UDP bidir (30s)" 30 \
        '["port1"]' \
        '[{"time":0,"name":"BiDir-UDP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-udp-bidir"}]}]'
}

# Category D: Video Traffic Tests
run_category_D() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY D: Video Stream Profiles"
    echo "=========================================="

    run_test "D1" "Video 720p30 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Video-720p","channelConfigs":[{"channel":"CH 1","trafficType":"video-720p30"}]}]'

    run_test "D2" "Video 1080p30 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Video-1080p30","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p30"}]}]'

    run_test "D3" "Video 1080p60 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Video-1080p60","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p60"}]}]'

    run_test "D4" "Video 4K30 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Video-4K30","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k30"}]}]'
}

# Category E: Multi-Channel Video
run_category_E() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY E: Multi-Channel Video"
    echo "=========================================="

    run_test "E1" "Dual 1080p30 (60s)" 60 \
        '["port1","port2"]' \
        '[{"time":0,"name":"Dual-1080p","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p30"},{"channel":"CH 2","trafficType":"video-1080p30"}]}]'

    run_test "E2" "Quad 1080p30 (60s)" 60 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"Quad-1080p","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p30"},{"channel":"CH 2","trafficType":"video-1080p30"},{"channel":"CH 3","trafficType":"video-1080p30"},{"channel":"CH 4","trafficType":"video-1080p30"}]}]'
}

# Category F: Lidar Tests
run_category_F() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY F: Lidar Traffic"
    echo "=========================================="

    run_test "F1" "Lidar VLP-16 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Lidar-VLP16","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-vlp16"}]}]'

    run_test "F2" "Lidar MID-360 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Lidar-MID360","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"}]}]'

    run_test "F3" "Lidar OS1-64 (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"Lidar-OS1","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-os1-64"}]}]'
}

# Category H: Mixed Traffic
run_category_H() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY H: Mixed Traffic Scenarios"
    echo "=========================================="

    run_test "H1" "Robot base config (120s)" 120 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"Robot-Base","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"},{"channel":"CH 2","trafficType":"video-1080p30"},{"channel":"CH 3","trafficType":"rs485-standard"},{"channel":"CH 4","trafficType":"bulk-tcp"}]}]'

    run_test "H2" "Multi-camera (120s)" 120 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"Multi-Cam","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k30"},{"channel":"CH 2","trafficType":"video-1080p30"},{"channel":"CH 3","trafficType":"video-1080p30"},{"channel":"CH 4","trafficType":"video-720p30"}]}]'
}

# Category I: Timeline Events
run_category_I() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY I: Timeline Event Testing"
    echo "=========================================="

    run_test "I1" "3-event profile sweep (60s)" 60 \
        '["port1"]' \
        '[{"time":0,"name":"TCP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]},{"time":20,"name":"Video","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k30"}]},{"time":40,"name":"Lidar","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"}]}]'

    run_test "I2" "5-event video sweep (100s)" 100 \
        '["port1"]' \
        '[{"time":0,"name":"720p","channelConfigs":[{"channel":"CH 1","trafficType":"video-720p30"}]},{"time":20,"name":"1080p30","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p30"}]},{"time":40,"name":"1080p60","channelConfigs":[{"channel":"CH 1","trafficType":"video-1080p60"}]},{"time":60,"name":"4K30","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k30"}]},{"time":80,"name":"4K60","channelConfigs":[{"channel":"CH 1","trafficType":"video-4k60"}]}]'
}

# Category J: Long Duration Stability
run_category_J() {
    echo ""
    echo "=========================================="
    echo "  CATEGORY J: Stability Tests"
    echo "=========================================="

    run_test "J1" "10-minute TCP stability" 600 \
        '["port1"]' \
        '[{"time":0,"name":"Stability-TCP","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]'

    run_test "J2" "10-minute quad TCP stability" 600 \
        '["port1","port2","port3","port4"]' \
        '[{"time":0,"name":"Stability-Quad","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"},{"channel":"CH 2","trafficType":"bulk-tcp"},{"channel":"CH 3","trafficType":"bulk-tcp"},{"channel":"CH 4","trafficType":"bulk-tcp"}]}]'
}

# Print summary
print_summary() {
    echo ""
    echo "=========================================="
    echo "  TEST SUMMARY"
    echo "=========================================="
    echo ""
    echo -e "Total Tests: $TOTAL_TESTS"
    echo -e "${GREEN}Passed: $PASSED_TESTS${NC}"
    echo -e "${RED}Failed: $FAILED_TESTS${NC}"
    echo ""

    if [ $FAILED_TESTS -eq 0 ]; then
        echo -e "${GREEN}ALL TESTS PASSED${NC}"
    else
        echo -e "${RED}SOME TESTS FAILED${NC}"
    fi

    # Save results to JSON
    mkdir -p "$RESULTS_DIR"
    echo "{
  \"timestamp\": \"$(date -Iseconds)\",
  \"total\": $TOTAL_TESTS,
  \"passed\": $PASSED_TESTS,
  \"failed\": $FAILED_TESTS,
  \"results\": [$(IFS=,; echo "${TEST_RESULTS[*]}")]
}" > "$REPORT_FILE"

    echo ""
    echo "Results saved to: $REPORT_FILE"
}

# Main
echo ""
echo "=========================================="
echo "  SOW-103: 4-Channel Brix Stress Testing"
echo "=========================================="
echo "Started at: $(date)"
echo "API Endpoint: $API"
echo ""

# Parse command line
CATEGORY="${1:-smoke}"
TEST_ID="${2:-}"

case "$CATEGORY" in
    smoke)
        run_smoke_tests
        ;;
    A)
        run_category_A
        ;;
    B)
        run_category_B
        ;;
    C)
        run_category_C
        ;;
    D)
        run_category_D
        ;;
    E)
        run_category_E
        ;;
    F)
        run_category_F
        ;;
    H)
        run_category_H
        ;;
    I)
        run_category_I
        ;;
    J)
        run_category_J
        ;;
    core)
        # Core validation: A, B, C, D
        run_category_A
        run_category_B
        run_category_C
        run_category_D
        ;;
    full)
        # Full test suite
        run_smoke_tests
        run_category_A
        run_category_B
        run_category_C
        run_category_D
        run_category_E
        run_category_F
        run_category_H
        run_category_I
        ;;
    *)
        echo "Usage: $0 [smoke|A|B|C|D|E|F|H|I|J|core|full]"
        echo ""
        echo "Categories:"
        echo "  smoke  - Quick validation tests (default)"
        echo "  A      - Bulk TCP throughput"
        echo "  B      - Bulk UDP throughput"
        echo "  C      - Bidirectional traffic"
        echo "  D      - Video stream profiles"
        echo "  E      - Multi-channel video"
        echo "  F      - Lidar traffic"
        echo "  H      - Mixed traffic scenarios"
        echo "  I      - Timeline event testing"
        echo "  J      - Stability/endurance tests"
        echo "  core   - Run A, B, C, D"
        echo "  full   - Run all tests"
        exit 1
        ;;
esac

print_summary

exit $FAILED_TESTS
