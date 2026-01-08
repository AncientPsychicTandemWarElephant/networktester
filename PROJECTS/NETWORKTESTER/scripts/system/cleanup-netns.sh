#!/bin/bash
# Cleanup network namespaces created by setup-netns.sh
#
# Run this before removing USB-ETH adapters to ensure
# interfaces are returned to the root namespace.
#
set -e

NAMESPACES=("ns-eth1" "ns-eth2" "ns-eth3" "ns-eth4" "ns-eth5")

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log "Cleaning up network namespaces..."

for ns in "${NAMESPACES[@]}"; do
    if ip netns list | grep -q "^$ns"; then
        log "Deleting namespace $ns"
        ip netns del "$ns" 2>/dev/null || true
    fi
done

log "Namespace cleanup complete"
log "Remaining namespaces:"
ip netns list || echo "(none)"
