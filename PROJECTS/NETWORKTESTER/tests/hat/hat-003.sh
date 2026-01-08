#!/bin/bash
# HAT-003: Network Namespace Validation
# Validates that network namespaces are created and interfaces are properly assigned
#
# Exit codes:
#   0 - All namespaces and interfaces configured correctly
#   1 - Namespace or interface configuration failed
#   2 - Skipped (requires root privileges)

set -e

echo "=== HAT-003: Network Namespace Validation ==="

# Configuration - must match SOW-003 Multi-Interface Configuration
NAMESPACES=("ns-eth1" "ns-eth2" "ns-eth3")
INTERFACES=("eth1" "eth2" "eth3")
IPS=("10.42.1.1" "10.42.2.1" "10.42.3.1")

# Check if we have root privileges (needed for namespace operations)
if [ "$EUID" -ne 0 ]; then
    echo "[SKIP] HAT-003 requires root privileges for namespace validation"
    echo "[INFO] Run with: sudo $0"
    exit 2
fi

for i in "${!NAMESPACES[@]}"; do
    ns="${NAMESPACES[$i]}"
    iface="${INTERFACES[$i]}"
    expected_ip="${IPS[$i]}"

    # Check namespace exists
    if ip netns list | grep -q "^$ns"; then
        echo "[PASS] Namespace $ns exists"
    else
        echo "[FAIL] Namespace $ns not found"
        echo "[INFO] Create with: ip netns add $ns"
        exit 1
    fi

    # Check interface is in namespace
    if ip netns exec "$ns" ip link show "$iface" &>/dev/null; then
        echo "[PASS] $iface is in namespace $ns"
    else
        echo "[FAIL] $iface not found in namespace $ns"
        echo "[INFO] Move interface with: ip link set $iface netns $ns"
        exit 1
    fi

    # Check IP assignment
    ns_ip=$(ip netns exec "$ns" ip addr show "$iface" 2>/dev/null | grep -oP 'inet \K[\d.]+' || echo "")
    if [ "$ns_ip" == "$expected_ip" ]; then
        echo "[PASS] $iface has IP $expected_ip in $ns"
    elif [ -z "$ns_ip" ]; then
        echo "[FAIL] $iface has no IP assigned in $ns (expected: $expected_ip)"
        echo "[INFO] Assign IP with: ip netns exec $ns ip addr add $expected_ip/24 dev $iface"
        exit 1
    else
        echo "[FAIL] $iface has IP $ns_ip (expected: $expected_ip)"
        exit 1
    fi

    # Check interface is UP
    if ip netns exec "$ns" ip link show "$iface" | grep -q "state UP"; then
        echo "[PASS] $iface is UP in $ns"
    else
        echo "[WARN] $iface is not UP in $ns - may need 'ip link set $iface up'"
    fi
done

echo "[PASS] HAT-003 Complete"
exit 0
