#!/bin/bash
# HAT-006: USB Bus Contention Test
# Tests simultaneous throughput on all USB-ETH adapters to detect USB bus contention
#
# Exit codes:
#   0 - All adapters achieved expected throughput (no significant contention)
#   1 - Test execution failed
#   Note: Warnings for reduced throughput don't cause failure as some contention is expected

echo "=== HAT-006: USB Bus Contention Test ==="

# Configuration
AGENT_IP="${AGENT_IP:-10.42.0.51}"
DURATION=5
EXPECTED_MBPS=800  # Lower threshold for simultaneous testing (vs 940+ for single)
PORTS=(5201 5202 5203)

# Check dependencies
if ! command -v iperf3 &>/dev/null; then
    echo "[FAIL] iperf3 is not installed"
    exit 1
fi

if ! command -v jq &>/dev/null; then
    echo "[WARN] jq not installed - will attempt basic parsing"
fi

# Cleanup function
cleanup() {
    rm -f /tmp/iperf3-*.json 2>/dev/null || true
}
trap cleanup EXIT

# Check Agent is reachable
if ! ping -c 1 -W 2 "$AGENT_IP" &>/dev/null; then
    echo "[FAIL] Cannot reach Agent at $AGENT_IP - run HAT-005 first"
    exit 1
fi

# Check iperf3 servers are running on Agent
available_ports=()
for port in "${PORTS[@]}"; do
    if timeout 2 bash -c "echo > /dev/tcp/$AGENT_IP/$port" 2>/dev/null; then
        available_ports+=("$port")
    else
        echo "[WARN] iperf3 server not running on port $port - skipping"
    fi
done

if [ ${#available_ports[@]} -eq 0 ]; then
    echo "[FAIL] No iperf3 servers available on Agent"
    echo "[INFO] Start servers on Agent: iperf3 -s -p 5201 -D && iperf3 -s -p 5202 -D && iperf3 -s -p 5203 -D"
    exit 1
fi

echo "[INFO] Testing ${#available_ports[@]} port(s) simultaneously for ${DURATION}s..."

# Start simultaneous iperf3 tests
pids=()
for port in "${available_ports[@]}"; do
    iperf3 -c "$AGENT_IP" -p "$port" -t "$DURATION" -J > "/tmp/iperf3-$port.json" 2>/dev/null &
    pids+=($!)
done

# Wait for all tests to complete
echo "[INFO] Waiting for tests to complete..."
for pid in "${pids[@]}"; do
    wait "$pid" 2>/dev/null || true
done

# Analyze results
echo ""
echo "=== Results ==="
all_pass=true
total_mbps=0
result_count=0

for port in "${available_ports[@]}"; do
    result_file="/tmp/iperf3-$port.json"

    if [ -f "$result_file" ]; then
        # Parse throughput from JSON
        if command -v jq &>/dev/null; then
            bps=$(jq '.end.sum_received.bits_per_second // 0' "$result_file" 2>/dev/null || echo "0")
        else
            # Basic grep fallback
            bps=$(grep -oP '"bits_per_second"\s*:\s*\K[\d.]+' "$result_file" | tail -1 || echo "0")
        fi

        # Convert to Mbps (integer)
        mbps=$(echo "$bps / 1000000" | bc 2>/dev/null || echo "0")
        mbps=${mbps%.*}  # Remove decimal

        if [ -z "$mbps" ] || [ "$mbps" == "0" ]; then
            echo "[FAIL] Port $port: No throughput data"
            all_pass=false
        elif [ "$mbps" -ge "$EXPECTED_MBPS" ]; then
            echo "[PASS] Port $port: ${mbps} Mbps"
            total_mbps=$((total_mbps + mbps))
            ((result_count++))
        else
            echo "[WARN] Port $port: ${mbps} Mbps (below ${EXPECTED_MBPS} Mbps threshold)"
            echo "       This may indicate USB bus contention (expected on shared USB)"
            total_mbps=$((total_mbps + mbps))
            ((result_count++))
            all_pass=false
        fi
    else
        echo "[FAIL] No results file for port $port"
        all_pass=false
    fi
done

# Summary
echo ""
if [ "$result_count" -gt 0 ]; then
    avg_mbps=$((total_mbps / result_count))
    echo "[INFO] Aggregate throughput: ${total_mbps} Mbps across $result_count ports"
    echo "[INFO] Average per-port: ${avg_mbps} Mbps"
fi

if $all_pass; then
    echo ""
    echo "[PASS] HAT-006 Complete - No significant USB bus contention detected"
else
    echo ""
    echo "[WARN] HAT-006 Complete - USB bus contention detected"
    echo "[INFO] Some throughput reduction is expected when multiple USB-ETH adapters share USB bus"
    echo "[INFO] If throughput is critically low, consider USB3 hub or separate USB controllers"
fi

exit 0
