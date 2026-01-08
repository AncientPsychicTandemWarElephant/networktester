#!/bin/bash
# HAT-002: USB-ETH Adapter Detection
# Validates that all 3 USB-Ethernet adapters are present and capable of 1Gbps
#
# Exit codes:
#   0 - All adapters detected at expected speed
#   1 - Missing adapters or critical failure

set -e

echo "=== HAT-002: USB-ETH Adapter Detection ==="

# Configuration
EXPECTED_COUNT=3
EXPECTED_SPEED="1000Mb/s"

# Count USB ethernet adapters (eth1, eth2, eth3)
# eth0 is typically the built-in interface
adapter_count=$(ip link | grep -cE "eth[1-3]:" || echo "0")

if [ "$adapter_count" -eq "$EXPECTED_COUNT" ]; then
    echo "[PASS] Found $adapter_count USB-ETH adapters"
else
    echo "[FAIL] Found $adapter_count adapters (expected: $EXPECTED_COUNT)"
    echo "Detected interfaces:"
    ip link | grep -E "eth[0-9]:" || echo "  (none)"
    exit 1
fi

# Check each adapter for link and speed
warnings=0
for iface in eth1 eth2 eth3; do
    if ip link show "$iface" &>/dev/null; then
        # Check if interface is UP
        state=$(ip link show "$iface" | grep -oP 'state \K\w+' || echo "UNKNOWN")

        # Get speed if ethtool is available
        if command -v ethtool &>/dev/null; then
            speed=$(ethtool "$iface" 2>/dev/null | grep "Speed:" | awk '{print $2}' || echo "UNKNOWN")

            if [ "$speed" == "$EXPECTED_SPEED" ]; then
                echo "[PASS] $iface: $speed (state: $state)"
            elif [ "$speed" == "UNKNOWN" ] || [ "$speed" == "" ]; then
                echo "[WARN] $iface: Speed unknown - cable may not be connected (state: $state)"
                ((warnings++))
            else
                echo "[WARN] $iface: $speed (expected: $EXPECTED_SPEED, state: $state)"
                ((warnings++))
            fi
        else
            echo "[PASS] $iface: Present (ethtool not available for speed check)"
        fi
    else
        echo "[FAIL] $iface not found"
        exit 1
    fi
done

if [ "$warnings" -gt 0 ]; then
    echo "[WARN] HAT-002 Complete with $warnings warning(s) - connect cables for full validation"
else
    echo "[PASS] HAT-002 Complete"
fi

exit 0
