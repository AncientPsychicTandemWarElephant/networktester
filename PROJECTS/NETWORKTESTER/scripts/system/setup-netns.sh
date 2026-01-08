#!/bin/bash
# Setup network namespaces for USB-ETH loopback testing
#
# This script creates isolated network namespaces for USB-ETH adapters
# to enable concurrent multi-port testing on the Kiosk Pi.
#
# Install: sudo cp setup-netns.sh /usr/local/bin/
# Enable:  sudo systemctl enable netns-setup
#
set -e

# Configuration: interface -> namespace:ip
declare -A INTERFACES=(
    ["eth1"]="ns-eth1:10.42.0.54"
    ["eth2"]="ns-eth2:10.42.0.52"
    ["eth3"]="ns-eth3:10.42.0.53"
    ["eth4"]="ns-eth4:10.42.0.55"
    ["eth5"]="ns-eth5:10.42.0.56"
)

NETMASK="24"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log "Starting network namespace setup..."

# Wait for network interfaces to be available
sleep 5

for iface in "${!INTERFACES[@]}"; do
    IFS=':' read -r ns ip <<< "${INTERFACES[$iface]}"

    log "Configuring $iface -> $ns ($ip)"

    # Delete existing namespace if present
    if ip netns list | grep -q "^$ns"; then
        log "  Removing existing namespace $ns"
        ip netns del "$ns" 2>/dev/null || true
        sleep 0.5
    fi

    # Create namespace
    log "  Creating namespace $ns"
    ip netns add "$ns"

    # Check if interface exists
    if ! ip link show "$iface" &>/dev/null; then
        log "  Warning: Interface $iface not found, skipping"
        continue
    fi

    # Move interface to namespace
    log "  Moving $iface to namespace $ns"
    ip link set "$iface" netns "$ns"

    # Configure interface in namespace
    log "  Configuring IP $ip/$NETMASK on $iface"
    ip netns exec "$ns" ip addr add "$ip/$NETMASK" dev "$iface"
    ip netns exec "$ns" ip link set "$iface" up
    ip netns exec "$ns" ip link set lo up

    log "  Successfully configured $iface in $ns with IP $ip"
done

log "Network namespace setup complete"
log "Active namespaces:"
ip netns list
