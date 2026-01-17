# SOW-003: Multi-Interface Configuration

## Overview

**Purpose:** Define how USB-ETH adapters on the Kiosk Pi map to Brix module ports and how iperf3 tests are bound to specific interfaces for testing individual ports.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** Linux network namespaces, NetworkManager, Python interface management

## Physical Setup

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              KIOSK PI (Controller)                               │
│                                                                                  │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│   │    eth0      │  │    eth1      │  │    eth2      │  │    eth3      │        │
│   │  (built-in)  │  │ (USB-ETH #1) │  │ (USB-ETH #2) │  │ (USB-ETH #3) │        │
│   │  10.42.0.50  │  │  10.42.0.54  │  │  10.42.0.52  │  │  10.42.0.53  │        │
│   │              │  │  ns-eth1     │  │  ns-eth2     │  │  ns-eth3     │        │
│   └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
│          │                 │                 │                 │                │
└──────────┼─────────────────┼─────────────────┼─────────────────┼────────────────┘
           │                 │                 │                 │
           │ Fiber           │                 │                 │
           │ Tether          │                 │                 │
           │                 │                 │                 │
           ▼                 ▼                 ▼                 ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                              BRIX MODULE (on Robot)                               │
│                                                                                   │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│   │   Uplink     │  │   Port 1     │  │   Port 2     │  │   Port 3     │  ...    │
│   │  (Tether)    │  │  (Camera 1)  │  │  (Camera 2)  │  │   (Lidar)    │         │
│   └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘         │
│                                                                                   │
│   Internal Switch: All ports on same broadcast domain (10.42.0.x)                │
│                                                                                   │
│   ┌──────────────────────────────────────────────────────────────────────────┐   │
│   │                         AGENT PI (10.42.0.51)                             │   │
│   │                    Connected to Brix for test receiving                   │   │
│   └──────────────────────────────────────────────────────────────────────────┘   │
│                                                                                   │
└───────────────────────────────────────────────────────────────────────────────────┘
```

## Requirements

### Functional Requirements

1. **Interface Discovery**
   - Enumerate all network interfaces (built-in + USB-ETH)
   - Detect USB-ETH adapters by MAC prefix or USB path
   - Report interface status (up/down, speed, IP)

2. **Network Namespace Management**
   - Create isolated namespaces for USB-ETH adapters
   - Move interfaces into namespaces
   - Configure IPs within namespaces
   - Persist configuration across reboots

3. **Port Mapping Configuration**
   - Map logical port names to physical interfaces
   - Support user-configurable mapping
   - Default mapping based on hardware detection

4. **iperf3 Interface Binding**
   - Run iperf3 client within specific namespace
   - Bind to specific source IP
   - Support concurrent tests on different interfaces

5. **Interface Health Monitoring**
   - Detect link state changes
   - Monitor interface errors
   - Report interface statistics

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Interface Detection Time | < 2 seconds | Time to enumerate all interfaces |
| Namespace Setup Time | < 5 seconds | Time to configure all namespaces |
| Link State Detection | < 1 second | Time to detect cable plug/unplug |
| Concurrent Streams | 4 | Minimum simultaneous iperf3 processes |

## Interface Configuration

### Default IP Allocation

| Interface | IP Address | Namespace | Logical Port |
|-----------|------------|-----------|--------------|
| eth0 | 10.42.0.50 | (root) | tether |
| eth1 | 10.42.0.54 | ns-eth1 | port1 |
| eth2 | 10.42.0.52 | ns-eth2 | port2 |
| eth3 | 10.42.0.53 | ns-eth3 | port3 |

### Configuration File

File: `/home/ntrevean/.networktester/interface-config.json`

```json
{
  "interfaces": {
    "eth0": {
      "type": "builtin",
      "ip": "10.42.0.50",
      "netmask": "255.255.255.0",
      "namespace": null,
      "logical_port": "tether",
      "enabled": true
    },
    "eth1": {
      "type": "usb-eth",
      "ip": "10.42.0.54",
      "netmask": "255.255.255.0",
      "namespace": "ns-eth1",
      "logical_port": "port1",
      "enabled": true,
      "usb_path": "1-1.2"
    },
    "eth2": {
      "type": "usb-eth",
      "ip": "10.42.0.52",
      "netmask": "255.255.255.0",
      "namespace": "ns-eth2",
      "logical_port": "port2",
      "enabled": true,
      "usb_path": "1-1.3"
    },
    "eth3": {
      "type": "usb-eth",
      "ip": "10.42.0.53",
      "netmask": "255.255.255.0",
      "namespace": "ns-eth3",
      "logical_port": "port3",
      "enabled": true,
      "usb_path": "1-1.4"
    }
  },
  "agent_ip": "10.42.0.51",
  "agent_port": 8080,
  "iperf3_base_port": 5201
}
```

## Network Namespace Setup

### Boot Script

File: `/usr/local/bin/setup-netns.sh`

```bash
#!/bin/bash
# Setup network namespaces for USB-ETH loopback testing
set -e

# Wait for network interfaces to be available
sleep 5

# Configuration
declare -A INTERFACES=(
    ["eth1"]="ns-eth1:10.42.0.54"
    ["eth2"]="ns-eth2:10.42.0.52"
    ["eth3"]="ns-eth3:10.42.0.53"
)

for iface in "${!INTERFACES[@]}"; do
    IFS=':' read -r ns ip <<< "${INTERFACES[$iface]}"

    # Delete existing namespace if present
    ip netns del "$ns" 2>/dev/null || true

    # Create namespace
    ip netns add "$ns"

    # Check if interface exists
    if ip link show "$iface" &>/dev/null; then
        # Move interface to namespace
        ip link set "$iface" netns "$ns"

        # Configure interface in namespace
        ip netns exec "$ns" ip addr add "$ip/24" dev "$iface"
        ip netns exec "$ns" ip link set "$iface" up
        ip netns exec "$ns" ip link set lo up

        echo "Configured $iface in $ns with IP $ip"
    else
        echo "Warning: Interface $iface not found"
    fi
done

echo "Network namespace setup complete"
```

### Systemd Service

File: `/etc/systemd/system/netns-setup.service`

```ini
[Unit]
Description=Setup network namespaces for NetworkTester
After=network.target NetworkManager.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/setup-netns.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

## iperf3 Execution Within Namespaces

### Running iperf3 in a Namespace

```python
import asyncio
import json

async def run_iperf3_in_namespace(
    namespace: str | None,
    target_ip: str,
    port: int = 5201,
    duration: int = 10,
    bind_ip: str | None = None
) -> dict:
    """Run iperf3 client in a specific network namespace."""

    # Build iperf3 command
    iperf_args = [
        "iperf3",
        "-c", target_ip,
        "-p", str(port),
        "-t", str(duration),
        "-J"  # JSON output
    ]

    if bind_ip:
        iperf_args.extend(["-B", bind_ip])

    # If namespace specified, wrap with ip netns exec
    if namespace:
        cmd = ["ip", "netns", "exec", namespace] + iperf_args
    else:
        cmd = iperf_args

    # Execute
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        raise Exception(f"iperf3 failed: {stderr.decode()}")

    return json.loads(stdout.decode())
```

### Concurrent Multi-Port Testing

```python
async def run_multi_port_test(
    ports: list[str],
    config: InterfaceConfig,
    agent_ip: str,
    duration: int = 10
) -> dict[str, dict]:
    """Run iperf3 tests on multiple ports concurrently."""

    tasks = []
    for port in ports:
        iface_config = config.get_interface_for_port(port)

        # Each port uses a different iperf3 server port on Agent
        server_port = 5201 + ports.index(port)

        task = run_iperf3_in_namespace(
            namespace=iface_config.namespace,
            target_ip=agent_ip,
            port=server_port,
            duration=duration,
            bind_ip=iface_config.ip
        )
        tasks.append((port, task))

    # Run all tests concurrently
    results = {}
    for port, task in tasks:
        try:
            results[port] = await task
        except Exception as e:
            results[port] = {"error": str(e)}

    return results
```

## Interface Manager Service

### Python Implementation

```python
import subprocess
import json
from dataclasses import dataclass
from pathlib import Path

@dataclass
class InterfaceStatus:
    name: str
    type: str
    ip: str | None
    netmask: str | None
    namespace: str | None
    logical_port: str
    link_up: bool
    speed_mbps: int | None
    mac_address: str

class InterfaceManager:
    """Manages network interfaces and namespaces for testing."""

    def __init__(self, config_path: str = "~/.networktester/interface-config.json"):
        self.config_path = Path(config_path).expanduser()
        self.config = self._load_config()

    def _load_config(self) -> dict:
        if self.config_path.exists():
            return json.loads(self.config_path.read_text())
        return self._default_config()

    def get_all_interfaces(self) -> list[InterfaceStatus]:
        """Get status of all configured interfaces."""
        interfaces = []
        for name, cfg in self.config["interfaces"].items():
            status = self._get_interface_status(name, cfg)
            interfaces.append(status)
        return interfaces

    def _get_interface_status(self, name: str, cfg: dict) -> InterfaceStatus:
        """Get current status of a single interface."""
        namespace = cfg.get("namespace")

        # Check link status
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "ip", "link", "show", name]
        else:
            cmd = ["ip", "link", "show", name]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            link_up = "UP" in result.stdout and "NO-CARRIER" not in result.stdout
        except:
            link_up = False

        # Get speed if link is up
        speed_mbps = None
        if link_up:
            try:
                if namespace:
                    cmd = ["ip", "netns", "exec", namespace, "ethtool", name]
                else:
                    cmd = ["ethtool", name]
                result = subprocess.run(cmd, capture_output=True, text=True)
                for line in result.stdout.split('\n'):
                    if 'Speed:' in line:
                        speed_str = line.split(':')[1].strip()
                        speed_mbps = int(speed_str.replace('Mb/s', ''))
            except:
                pass

        return InterfaceStatus(
            name=name,
            type=cfg.get("type", "unknown"),
            ip=cfg.get("ip"),
            netmask=cfg.get("netmask"),
            namespace=namespace,
            logical_port=cfg.get("logical_port", name),
            link_up=link_up,
            speed_mbps=speed_mbps,
            mac_address=self._get_mac(name, namespace)
        )

    def _get_mac(self, name: str, namespace: str | None) -> str:
        """Get MAC address of interface."""
        if namespace:
            cmd = ["ip", "netns", "exec", namespace, "cat", f"/sys/class/net/{name}/address"]
        else:
            cmd = ["cat", f"/sys/class/net/{name}/address"]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return result.stdout.strip()
        except:
            return "unknown"

    def get_interface_for_port(self, logical_port: str) -> InterfaceStatus | None:
        """Get interface status for a logical port name."""
        for name, cfg in self.config["interfaces"].items():
            if cfg.get("logical_port") == logical_port:
                return self._get_interface_status(name, cfg)
        return None
```

## USB-ETH Adapter Detection

### Identifying Adapters by USB Path

```python
import os
import glob

def detect_usb_eth_adapters() -> list[dict]:
    """Detect USB-ETH adapters and their USB bus paths."""
    adapters = []

    # Find all network interfaces
    for iface_path in glob.glob("/sys/class/net/*"):
        iface_name = os.path.basename(iface_path)

        # Skip non-USB interfaces
        device_path = os.path.realpath(os.path.join(iface_path, "device"))
        if "/usb" not in device_path:
            continue

        # Extract USB path (e.g., "1-1.2")
        usb_path = None
        for part in device_path.split("/"):
            if part.startswith("usb") or "-" in part:
                if "-" in part and ":" not in part:
                    usb_path = part

        # Get MAC address
        mac_path = os.path.join(iface_path, "address")
        mac = open(mac_path).read().strip() if os.path.exists(mac_path) else None

        adapters.append({
            "name": iface_name,
            "usb_path": usb_path,
            "mac": mac,
            "device_path": device_path
        })

    return adapters
```

## File Structure

```
packages/shared/
└── src/
    └── interface_management/
        ├── __init__.py
        ├── interface_manager.py    # InterfaceManager class
        ├── namespace_utils.py      # Namespace operations
        ├── usb_detection.py        # USB-ETH detection
        ├── iperf3_runner.py        # iperf3 execution
        └── config.py               # Configuration models
```

## Acceptance Criteria

### Must Have
- [ ] Enumerate all network interfaces (eth0 + USB-ETH adapters)
- [ ] Report link status and speed for each interface
- [ ] Configure network namespaces for USB-ETH adapters
- [ ] Run iperf3 client within specific namespace
- [ ] Support concurrent iperf3 tests on different interfaces
- [ ] Configuration persists across reboots

### Should Have
- [ ] Auto-detect USB-ETH adapters by USB path
- [ ] Configurable port-to-interface mapping
- [ ] Link state change notifications

### Could Have
- [ ] Hot-plug detection for USB-ETH adapters
- [ ] Interface statistics collection

## Test Plan

1. **Unit Tests**
   - Test configuration parsing
   - Test interface status parsing
   - Test namespace command generation

2. **Integration Tests**
   - Test namespace creation (requires root)
   - Test iperf3 execution in namespace
   - Test concurrent multi-port tests

3. **Hardware Tests**
   - Verify with actual USB-ETH adapters
   - Test link detection with cable plug/unplug
   - Verify throughput per interface

## Estimated Effort

- Interface manager implementation: 2 hours
- Namespace utilities: 2 hours
- USB detection: 1 hour
- iperf3 runner with namespace support: 2 hours
- Configuration management: 1 hour
- Boot script and systemd: 1 hour
- Testing: 3 hours

**Total: ~12 hours**
