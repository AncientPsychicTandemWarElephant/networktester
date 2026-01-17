#!/bin/bash
# SOW-068: Comprehensive 8-Hour System Validation Runner
# This script runs the automated portions of the validation session

BACKEND_URL="http://10.0.0.40:3001"
AGENT_URL="http://10.42.0.51:8080"
LOG_DIR="/tmp/sow068-validation"
mkdir -p "$LOG_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log() {
    echo -e "[$(date '+%H:%M:%S')] $1" | tee -a "$LOG_DIR/validation.log"
}

run_test() {
    local test_id="$1"
    local test_name="$2"
    local ports="$3"
    local duration="$4"
    local events="$5"
    local pass_criteria="$6"

    log "${YELLOW}=== $test_id: $test_name ===${NC}"
    log "Duration: ${duration}s, Ports: $ports"

    # Start test
    response=$(curl -s -X POST "$BACKEND_URL/api/v1/load-test/start" \
        -H 'Content-Type: application/json' \
        -d "{
            \"ports\": $ports,
            \"duration_seconds\": $duration,
            \"test_method\": \"event-chunked\",
            \"events\": $events
        }")

    if [[ "$response" == *"error"* ]]; then
        log "${RED}FAIL: Test start failed - $response${NC}"
        echo "$test_id,FAIL,Start failed,$response" >> "$LOG_DIR/results.csv"
        return 1
    fi

    log "Test started, waiting ${duration}s..."

    # Wait for test completion (with buffer)
    sleep $((duration + 5))

    # Get final status
    status=$(curl -s "$BACKEND_URL/api/v1/load-test/status")

    log "Test complete. Status: $status"
    echo "$test_id,$test_name,COMPLETE" >> "$LOG_DIR/results.csv"

    # Brief pause between tests
    sleep 2
}

# Initialize results
echo "test_id,test_name,result,details" > "$LOG_DIR/results.csv"

log "${GREEN}=== SOW-068 Validation Session Started ===${NC}"
log "Backend: $BACKEND_URL"
log "Agent: $AGENT_URL"
log "Log directory: $LOG_DIR"

# Phase 0: Environment Check
log "${GREEN}=== PHASE 0: Environment Check ===${NC}"

# Check backend
backend_status=$(curl -s "$BACKEND_URL/" 2>&1)
log "Backend status: $backend_status"

# Check agent
agent_status=$(curl -s "$AGENT_URL/api/v1/health" 2>&1)
log "Agent status: $agent_status"

# Check interfaces
interfaces=$(curl -s "$BACKEND_URL/api/v1/system/interfaces" 2>&1)
log "Interfaces: $interfaces"

# Phase 1: Single-Channel Validation
log "${GREEN}=== PHASE 1: Single-Channel Validation ===${NC}"

run_test "1.1" "CH1 bulk-tcp" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 bulk-tcp", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}]' \
    ">90 Mbps"

run_test "1.2" "CH2 bulk-tcp" \
    '["port2"]' 60 \
    '[{"time": 0, "name": "CH2 bulk-tcp", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}]}]' \
    ">90 Mbps"

run_test "1.3" "CH3 bulk-tcp" \
    '["port3"]' 60 \
    '[{"time": 0, "name": "CH3 bulk-tcp", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp"}]}]' \
    ">90 Mbps"

run_test "1.4" "CH4 bulk-tcp" \
    '["port4"]' 60 \
    '[{"time": 0, "name": "CH4 bulk-tcp", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp"}]}]' \
    ">90 Mbps"

run_test "1.5" "CH1 bulk-udp" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 bulk-udp", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 100}]}]' \
    ">90 Mbps, <1% loss"

run_test "1.6" "CH1 bulk-tcp-bidir" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 bidir", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp-bidir"}]}]' \
    "~45 Mbps each dir"

run_test "1.7" "CH1 video-4k30" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 video-4k30", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]}]' \
    "25 Mbps +/-5%"

run_test "1.8" "CH1 video-1080p30" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 video-1080p30", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p30"}]}]' \
    "8 Mbps +/-10%"

run_test "1.9" "CH1 lidar-mid360" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 lidar-mid360", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-mid360"}]}]' \
    "25 Mbps, <0.5% loss"

run_test "1.10" "CH1 lidar-vlp16" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "CH1 lidar-vlp16", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}]' \
    "6.4 Mbps, <0.5% loss"

run_test "1.11" "CH1 rs485-standard" \
    '["port1"]' 30 \
    '[{"time": 0, "name": "CH1 rs485-standard", "channelConfigs": [{"channel": "CH 1", "trafficType": "rs485-standard"}]}]' \
    "Response validation"

run_test "1.12" "CH1 rs485-fast" \
    '["port1"]' 30 \
    '[{"time": 0, "name": "CH1 rs485-fast", "channelConfigs": [{"channel": "CH 1", "trafficType": "rs485-fast"}]}]' \
    "Response validation"

log "${GREEN}=== PHASE 1 COMPLETE ===${NC}"

# Phase 2: Multi-Channel Combinations
log "${GREEN}=== PHASE 2: Multi-Channel Combinations ===${NC}"

run_test "2.1" "CH1+CH2 bulk-tcp" \
    '["port1", "port2"]' 120 \
    '[{"time": 0, "name": "CH1+CH2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 2", "trafficType": "bulk-tcp"}]}]' \
    "Each >85 Mbps"

run_test "2.2" "CH1+CH3 bulk-tcp" \
    '["port1", "port3"]' 120 \
    '[{"time": 0, "name": "CH1+CH3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}]}]' \
    "Each >85 Mbps"

run_test "2.3" "CH1+CH4 bulk-tcp" \
    '["port1", "port4"]' 120 \
    '[{"time": 0, "name": "CH1+CH4", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]}]' \
    "Each >85 Mbps"

run_test "2.4" "CH2+CH4 bulk-tcp" \
    '["port2", "port4"]' 120 \
    '[{"time": 0, "name": "CH2+CH4", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]}]' \
    "Each >85 Mbps"

run_test "2.5" "CH1+CH2 bulk-udp" \
    '["port1", "port2"]' 120 \
    '[{"time": 0, "name": "CH1+CH2 UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 50}, {"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 50}]}]' \
    "Each >85 Mbps, <1% loss"

run_test "2.6" "Video+TCP mix" \
    '["port1", "port2"]' 120 \
    '[{"time": 0, "name": "Video+TCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]}]' \
    "Video 25+/-2, TCP >70 Mbps"

run_test "2.7" "Triple CH bulk-tcp" \
    '["port1", "port2", "port3"]' 120 \
    '[{"time": 0, "name": "3CH", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}]}]' \
    "Aggregate >100 Mbps"

run_test "2.10" "All 4 CH bulk-tcp" \
    '["port1", "port2", "port3", "port4"]' 180 \
    '[{"time": 0, "name": "All 4", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}, {"channel": "CH 2", "trafficType": "bulk-tcp"}, {"channel": "CH 3", "trafficType": "bulk-tcp"}, {"channel": "CH 4", "trafficType": "bulk-tcp"}]}]' \
    "Aggregate ~100 Mbps"

run_test "2.11" "All 4 @ 25 Mbps" \
    '["port1", "port2", "port3", "port4"]' 180 \
    '[{"time": 0, "name": "All 25Mbps", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]}]' \
    "Each 25+/-2 Mbps"

run_test "2.12" "Mixed traffic types" \
    '["port1", "port2", "port3", "port4"]' 180 \
    '[{"time": 0, "name": "Mixed", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "lidar-mid360"}, {"channel": "CH 3", "trafficType": "rs485-standard"}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]}]' \
    "Each at expected rate"

log "${GREEN}=== PHASE 2 COMPLETE ===${NC}"

# Phase 3: Traffic Type Deep Dive
log "${GREEN}=== PHASE 3: Traffic Type Deep Dive ===${NC}"

# Video tests
run_test "3.1.1" "video-1080p30 x1" \
    '["port1"]' 300 \
    '[{"time": 0, "name": "1080p30", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p30"}]}]' \
    "Stable 8 Mbps +/-10%"

run_test "3.1.2" "video-1080p30 x4" \
    '["port1", "port2", "port3", "port4"]' 300 \
    '[{"time": 0, "name": "1080p30 x4", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-1080p30"}, {"channel": "CH 2", "trafficType": "video-1080p30"}, {"channel": "CH 3", "trafficType": "video-1080p30"}, {"channel": "CH 4", "trafficType": "video-1080p30"}]}]' \
    "32 Mbps aggregate"

run_test "3.1.3" "video-4k30 x1" \
    '["port1"]' 300 \
    '[{"time": 0, "name": "4k30", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]}]' \
    "Stable 25 Mbps +/-5%"

run_test "3.1.4" "video-4k30 x2" \
    '["port1", "port2"]' 300 \
    '[{"time": 0, "name": "4k30 x2", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}, {"channel": "CH 2", "trafficType": "video-4k30"}]}]' \
    "50 Mbps aggregate"

# Lidar tests
run_test "3.2.1" "lidar-vlp16 x1" \
    '["port1"]' 300 \
    '[{"time": 0, "name": "VLP16", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]}]' \
    "7 Mbps, <0.5% loss"

run_test "3.2.3" "lidar-mid360 x1" \
    '["port1"]' 300 \
    '[{"time": 0, "name": "MID360", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-mid360"}]}]' \
    "25 Mbps, <1% loss"

run_test "3.2.4" "lidar-mid360 x2" \
    '["port1", "port2"]' 300 \
    '[{"time": 0, "name": "MID360 x2", "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-mid360"}, {"channel": "CH 2", "trafficType": "lidar-mid360"}]}]' \
    "50 Mbps aggregate"

# RS485 tests
run_test "3.3.1" "rs485-standard x1" \
    '["port1"]' 180 \
    '[{"time": 0, "name": "RS485 std", "channelConfigs": [{"channel": "CH 1", "trafficType": "rs485-standard"}]}]' \
    "100% response rate"

run_test "3.3.4" "rs485-fast x4" \
    '["port1", "port2", "port3", "port4"]' 180 \
    '[{"time": 0, "name": "RS485 fast x4", "channelConfigs": [{"channel": "CH 1", "trafficType": "rs485-fast"}, {"channel": "CH 2", "trafficType": "rs485-fast"}, {"channel": "CH 3", "trafficType": "rs485-fast"}, {"channel": "CH 4", "trafficType": "rs485-fast"}]}]' \
    ">99% response rate"

# Bandwidth override tests (SOW-067)
run_test "3.4.1" "25 Mbps override" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "25Mbps", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]}]' \
    "25 Mbps +/-5%"

run_test "3.4.2" "50 Mbps override" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "50Mbps", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]}]' \
    "50 Mbps +/-5%"

run_test "3.4.3" "75 Mbps override" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "75Mbps", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]}]' \
    "75 Mbps +/-5%"

run_test "3.4.4" "100 Mbps override" \
    '["port1"]' 60 \
    '[{"time": 0, "name": "100Mbps", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100}]}]' \
    "94-95 Mbps (link limit)"

run_test "3.4.5" "50 Mbps x2" \
    '["port1", "port2"]' 60 \
    '[{"time": 0, "name": "50x2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]}]' \
    "100 Mbps aggregate"

run_test "3.4.6" "25 Mbps x4" \
    '["port1", "port2", "port3", "port4"]' 60 \
    '[{"time": 0, "name": "25x4", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}, {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]}]' \
    "100 Mbps aggregate, fair distribution"

log "${GREEN}=== PHASE 3 COMPLETE ===${NC}"

log "${GREEN}=== VALIDATION SESSION PHASE 1-3 COMPLETE ===${NC}"
log "Results saved to: $LOG_DIR/results.csv"
log "Full log: $LOG_DIR/validation.log"

# Summary
echo ""
echo "=== PHASE 1-3 SUMMARY ==="
echo "Total tests in CSV:"
wc -l < "$LOG_DIR/results.csv"
echo ""
echo "Results file: $LOG_DIR/results.csv"
cat "$LOG_DIR/results.csv"
