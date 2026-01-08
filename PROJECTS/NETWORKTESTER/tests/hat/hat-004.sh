#!/bin/bash
# HAT-004: iperf3 Namespace Binding Test
# Validates that iperf3 can start and bind correctly within each network namespace
#
# Exit codes:
#   0 - iperf3 successfully binds in all namespaces
#   1 - iperf3 binding failed
#   2 - Skipped (requires root privileges)

set -e

echo "=== HAT-004: iperf3 Namespace Binding ==="

# Configuration
NAMESPACES=("ns-eth1" "ns-eth2" "ns-eth3")
BASE_PORT=5201
CLEANUP_PIDS=()

# Cleanup function to kill any started iperf3 servers
cleanup() {
    for pid in "${CLEANUP_PIDS[@]}"; do
        if ps -p "$pid" &>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
    done
    rm -f /tmp/iperf3-hat-*.pid 2>/dev/null || true
}
trap cleanup EXIT

# Check if we have root privileges
if [ "$EUID" -ne 0 ]; then
    echo "[SKIP] HAT-004 requires root privileges for namespace execution"
    echo "[INFO] Run with: sudo $0"
    exit 2
fi

# Check iperf3 is installed
if ! command -v iperf3 &>/dev/null; then
    echo "[FAIL] iperf3 is not installed"
    echo "[INFO] Install with: apt-get install iperf3"
    exit 1
fi

for i in "${!NAMESPACES[@]}"; do
    ns="${NAMESPACES[$i]}"
    port=$((BASE_PORT + i))
    pidfile="/tmp/iperf3-hat-$port.pid"

    # Verify namespace exists before attempting to use it
    if ! ip netns list | grep -q "^$ns"; then
        echo "[FAIL] Namespace $ns does not exist - run HAT-003 first"
        exit 1
    fi

    # Start iperf3 server in namespace (daemon mode)
    ip netns exec "$ns" iperf3 -s -p "$port" -D --pidfile "$pidfile" 2>/dev/null

    # Wait briefly for server to start
    sleep 0.5

    # Verify server started
    if [ -f "$pidfile" ]; then
        pid=$(cat "$pidfile")
        CLEANUP_PIDS+=("$pid")

        if ps -p "$pid" &>/dev/null; then
            echo "[PASS] iperf3 server running in $ns on port $port (PID: $pid)"
        else
            echo "[FAIL] iperf3 process died immediately in $ns"
            exit 1
        fi
    else
        echo "[FAIL] iperf3 PID file not created for $ns (port $port)"
        echo "[INFO] Check if port $port is already in use"
        exit 1
    fi
done

# All servers started successfully - cleanup will stop them
echo "[PASS] HAT-004 Complete"
exit 0
