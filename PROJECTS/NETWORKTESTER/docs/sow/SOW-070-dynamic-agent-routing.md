# SOW-070: Dynamic Agent Routing

## Overview

Implement intelligent, self-healing routing to ensure the kiosk can always reach the agent device regardless of USB interface enumeration order or network configuration issues.

## Problem Statement

### Current Situation

The kiosk (controller) communicates with the agent over a USB-ETH adapter "tether" connection:

```
Kiosk (10.42.0.40-54)                     Agent (10.42.0.51)
├── eth0 (onboard) - 10.42.0.40  ✗       ├── eth0 - 10.42.0.51
├── eth1 (USB) - 10.42.0.52              │
├── eth2 (USB) - 10.42.0.53              │   Physical tether cable
├── eth3 (USB) - 10.42.0.50  ←───────────┘
└── eth4 (USB) - 10.42.0.54
```

### The Problem

1. **Multiple interfaces on same subnet**: All interfaces are on 10.42.0.0/24
2. **Unstable interface naming**: USB devices enumerate in unpredictable order (eth1-4 shuffle between boots)
3. **Wrong default route**: Linux may route 10.42.0.51 traffic via eth0 (onboard, no cable) instead of the USB tether
4. **No automatic recovery**: If routing breaks, manual intervention is required

### Impact

- Agent shows as "disconnected" in UI despite being physically connected
- Tests fail because kiosk cannot reach agent
- Users must SSH in and manually fix routes
- System appears broken after every reboot

## Solution Design

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Route Manager                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Config     │    │  Interface   │    │    Route     │       │
│  │   Reader     │───▶│   Resolver   │───▶│   Applier    │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                   │                   │                │
│         ▼                   ▼                   ▼                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ agent_ip     │    │ MAC → iface  │    │ ip route     │       │
│  │ tether_mac   │    │ mapping      │    │ add/del      │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                                  │
│  ┌──────────────────────────────────────────────────────┐       │
│  │                  Discovery Engine                     │       │
│  │  (Fallback: ping agent from each interface)          │       │
│  └──────────────────────────────────────────────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Algorithm: Hybrid Approach

```
┌─────────────────┐
│ ensure_agent_   │
│ route()         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     Yes    ┌─────────────────┐
│ Agent reachable?│───────────▶│ Return SUCCESS  │
└────────┬────────┘            └─────────────────┘
         │ No
         ▼
┌─────────────────┐     Found  ┌─────────────────┐
│ Get tether MAC  │───────────▶│ Find interface  │
│ from config     │            │ with that MAC   │
└────────┬────────┘            └────────┬────────┘
         │ Not configured               │
         │                              ▼
         │                     ┌─────────────────┐
         │                     │ Add route via   │
         │                     │ tether interface│
         │                     └────────┬────────┘
         │                              │
         │                              ▼
         │                     ┌─────────────────┐  Yes
         │                     │ Agent reachable?│─────┐
         │                     └────────┬────────┘     │
         │                              │ No           │
         ▼                              ▼              │
┌─────────────────┐            ┌─────────────────┐    │
│ DISCOVERY MODE  │◀───────────│ Tether failed   │    │
│ Try each USB    │            └─────────────────┘    │
│ interface       │                                    │
└────────┬────────┘                                    │
         │                                             │
         ▼                                             │
┌─────────────────┐                                    │
│ For each iface: │                                    │
│ 1. Add route    │                                    │
│ 2. Ping agent   │                                    │
│ 3. If works,    │                                    │
│    save & exit  │                                    │
│ 4. Else remove  │                                    │
│    route, next  │                                    │
└────────┬────────┘                                    │
         │                                             │
         ▼                                             │
┌─────────────────┐     Yes    ┌─────────────────┐    │
│ Found working   │───────────▶│ Update config   │────┘
│ interface?      │            │ Return SUCCESS  │
└────────┬────────┘            └─────────────────┘
         │ No                          ▲
         ▼                             │
┌─────────────────┐                    │
│ Return FAILURE  │                    │
│ (agent offline  │                    │
│ or no tether)   │                    │
└─────────────────┘                    │
                                       │
         All success paths ────────────┘
```

## Requirements

### 1. Configuration Schema Update

**Current `interface_mapping.json`:**
```json
{
  "version": 1,
  "channels": {
    "CH1": {"mac": "c8:a3:62:e3:1b:31", "ip": "10.42.0.50", "label": "Tether"},
    "CH2": {"mac": "00:e0:4c:68:02:ec", "ip": "10.42.0.52", "label": ""},
    ...
  },
  "agent_ip": "10.42.0.51",
  "auto_configure_on_boot": true
}
```

**New fields:**
```json
{
  "version": 2,
  "channels": { ... },
  "agent_ip": "10.42.0.51",
  "tether_channel": "CH1",           // NEW: Which channel connects to agent
  "tether_mac": "c8:a3:62:e3:1b:31", // NEW: Cached MAC of tether (auto-discovered)
  "last_tether_iface": "eth3",       // NEW: Last known working interface
  "auto_configure_on_boot": true,
  "auto_fix_routing": true           // NEW: Enable dynamic routing fix
}
```

### 2. Route Manager Service

**File:** `src/services/route_manager.py`

```python
class RouteManager:
    """Manages network routes to ensure agent connectivity."""

    async def ensure_agent_route(self) -> RouteResult:
        """
        Ensure the agent is reachable. Tries configured tether first,
        then falls back to discovery mode.

        Returns:
            RouteResult with success status and details
        """

    async def check_agent_reachable(self, timeout: float = 2.0) -> bool:
        """Ping agent to verify connectivity."""

    async def get_tether_interface(self) -> Optional[str]:
        """
        Find current interface name for tether channel.
        Uses MAC address to handle interface renaming.
        """

    async def add_host_route(self, ip: str, interface: str) -> bool:
        """Add a host route: ip route add <ip> dev <interface>"""

    async def remove_host_route(self, ip: str) -> bool:
        """Remove existing route to IP."""

    async def discover_agent_interface(self) -> Optional[str]:
        """
        Try each USB interface to find which one reaches the agent.
        Returns interface name or None.
        """

    async def cleanup_conflicting_routes(self) -> None:
        """
        Remove routes that conflict with agent connectivity.
        E.g., remove 10.42.0.0/24 via eth0 if eth0 is down.
        """
```

**RouteResult model:**
```python
@dataclass
class RouteResult:
    success: bool
    interface: Optional[str]      # Interface used for route
    method: str                   # "config", "discovery", or "existing"
    latency_ms: Optional[float]   # Ping latency if successful
    error: Optional[str]          # Error message if failed
    attempts: List[str]           # Interfaces tried during discovery
```

### 3. Integration Points

**A. Interface Scan Endpoint**

Modify `POST /api/v1/system/interfaces/scan`:

```python
@router.post("/scan")
async def scan_interfaces():
    # ... existing interface configuration ...

    # NEW: Ensure agent routing after interfaces are configured
    route_manager = get_route_manager()
    route_result = await route_manager.ensure_agent_route()

    return {
        "success": all_configured,
        "results": results,
        "agent_routing": {                    # NEW
            "success": route_result.success,
            "interface": route_result.interface,
            "method": route_result.method,
            "latency_ms": route_result.latency_ms,
        }
    }
```

**B. Health Check**

Modify `/api/v1/health` to include routing status:

```python
{
    "status": "healthy",
    "agent": {
        "connected": true,
        "ip": "10.42.0.51",
        "route_interface": "eth3",     # NEW: Which interface routes to agent
        "route_method": "config",      # NEW: How route was established
        "latency_ms": 1.5              # NEW: Current ping latency
    }
}
```

**C. Backend Startup**

Add to lifespan startup:
```python
async def lifespan(app: FastAPI):
    # ... existing startup ...

    # Ensure agent routing on startup
    route_manager = get_route_manager()
    result = await route_manager.ensure_agent_route()
    if result.success:
        logger.info(f"Agent route established via {result.interface}")
    else:
        logger.warning(f"Could not establish agent route: {result.error}")

    yield
    # ... shutdown ...
```

**D. New Endpoint: Manual Route Fix**

```python
@router.post("/api/v1/system/fix-agent-route")
async def fix_agent_route():
    """
    Manually trigger agent route fix.
    Useful for troubleshooting or after hardware changes.
    """
    route_manager = get_route_manager()
    result = await route_manager.ensure_agent_route()

    return {
        "success": result.success,
        "interface": result.interface,
        "method": result.method,
        "latency_ms": result.latency_ms,
        "error": result.error,
        "attempts": result.attempts,
    }
```

### 4. Route Commands

**Add host route:**
```bash
sudo ip route add 10.42.0.51/32 dev eth3
```

**Remove host route:**
```bash
sudo ip route del 10.42.0.51/32
```

**Remove conflicting network route (eth0):**
```bash
sudo ip route del 10.42.0.0/24 dev eth0 2>/dev/null
```

**Check current route:**
```bash
ip route get 10.42.0.51
# Output: 10.42.0.51 dev eth3 src 10.42.0.50 uid 1000
```

### 5. Discovery Logic

```python
async def discover_agent_interface(self) -> Optional[str]:
    """Try each USB interface to find the agent."""

    agent_ip = self.config.get("agent_ip")
    usb_interfaces = await self._get_usb_eth_interfaces()

    attempts = []
    for iface in usb_interfaces:
        attempts.append(iface)

        # Add temporary route
        await self._run_cmd(f"sudo ip route add {agent_ip}/32 dev {iface}")

        # Try to ping with interface binding (-I flag ensures we use this interface)
        reachable = await self._ping(agent_ip, timeout=2.0, interface=iface)
        # Ping command: ping -c 1 -W 2 -I <iface> <agent_ip>

        if reachable:
            # Found it! Save to config for next time
            await self._update_config(tether_iface=iface, tether_mac=await self._get_mac(iface))
            logger.info(f"Discovered agent on {iface}")
            return iface

        # Remove route and try next
        await self._run_cmd(f"sudo ip route del {agent_ip}/32 dev {iface}")

    logger.warning(f"Agent not found on any interface. Tried: {attempts}")
    return None

async def _get_usb_eth_interfaces(self) -> List[str]:
    """Get list of USB ethernet interfaces (excluding onboard eth0)."""
    interfaces = []
    for iface in os.listdir('/sys/class/net'):
        if iface.startswith('eth') and iface != 'eth0':
            # Verify it's a USB device by checking sysfs path
            device_path = f'/sys/class/net/{iface}/device'
            if os.path.exists(device_path):
                real_path = os.path.realpath(device_path)
                if 'usb' in real_path:
                    interfaces.append(iface)
    return sorted(interfaces)

async def _ping(self, ip: str, timeout: float, interface: str) -> bool:
    """Ping IP address bound to specific interface."""
    try:
        result = await asyncio.create_subprocess_exec(
            'ping', '-c', '1', '-W', str(int(timeout)), '-I', interface, ip,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        await result.wait()
        return result.returncode == 0
    except Exception:
        return False
```

### 6. Permissions

Route modifications require root. Options:

**Option A: sudoers entry (recommended)**
```bash
# /etc/sudoers.d/networktester
ntrevean ALL=(ALL) NOPASSWD: /sbin/ip route *
ntrevean ALL=(ALL) NOPASSWD: /usr/bin/ping *
```

**Option B: Network capabilities**
```bash
sudo setcap cap_net_admin+ep /home/ntrevean/networktester/venv/bin/python3
```

**Option C: Run backend as root** (not recommended)

### 7. Error Handling

| Scenario | Detection | Response |
|----------|-----------|----------|
| Agent powered off | Ping fails on all interfaces | Return failure, UI shows "Agent offline" |
| Tether unplugged | Ping fails on tether interface | Fall back to discovery |
| USB hub reset | Interface disappears | Re-run discovery on next health check |
| Wrong config | Tether MAC doesn't match any interface | Fall back to discovery, update config |
| Permission denied | sudo command fails | Log error, return failure with message |
| eth0 route conflict | Route goes via wrong interface | Remove eth0 route first |

### 8. Logging

```python
# Successful route establishment
INFO: Agent route established via eth3 (method=config, latency=1.5ms)

# Discovery mode
INFO: Tether interface not found, starting discovery...
INFO: Trying eth1... not reachable
INFO: Trying eth2... not reachable
INFO: Trying eth3... SUCCESS (latency=2.1ms)
INFO: Discovered agent on eth3, updating config

# Failure
WARNING: Agent not reachable on any interface
WARNING: Tried: eth1, eth2, eth3, eth4
WARNING: Agent may be powered off or tether cable disconnected
```

### 9. UI Integration

**Settings Page - Agent Status:**
```
Agent Connection
├── Status: Connected ✓
├── IP: 10.42.0.51
├── Route: via eth3 (CH1 - Tether)
├── Latency: 1.5 ms
└── [Fix Routing] button  ← triggers /api/v1/system/fix-agent-route
```

**Boot Loader (SOW-069):**
```
Agent Connection ............. ✓ (eth3, 1.5ms)
```

### 10. Testing

**Unit Tests:**
- `test_ensure_agent_route_already_reachable`
- `test_ensure_agent_route_via_config`
- `test_ensure_agent_route_discovery_fallback`
- `test_ensure_agent_route_all_fail`
- `test_cleanup_conflicting_routes`
- `test_discovery_updates_config`

**Integration Tests:**
- Boot with agent connected → route established automatically
- Boot with agent off → graceful failure
- Unplug/replug tether → recovery within 30 seconds
- USB interface shuffle after reboot → discovery finds correct interface

## Acceptance Criteria

1. [ ] Agent reachable immediately after interface scan completes
2. [ ] Routing works regardless of USB enumeration order (eth1-4 shuffle)
3. [ ] Config-based routing tried first (fast path)
4. [ ] Discovery fallback works when config is wrong
5. [ ] Config auto-updated when discovery finds new interface
6. [ ] Conflicting routes (eth0) removed automatically
7. [ ] Backend startup includes route establishment
8. [ ] Health endpoint shows routing info
9. [ ] Manual "Fix Routing" endpoint available
10. [ ] Graceful failure when agent is truly offline
11. [ ] All operations logged for debugging
12. [ ] Works with existing sudoers permissions

## Dependencies

- SOW-069 (Boot Loading Screen) - will use routing status
- Existing interface scan endpoint
- Existing health endpoint

## Estimated Effort

- Route manager service: 4-5 hours
- Integration with scan/health: 2-3 hours
- Testing: 2-3 hours
- Documentation: 1 hour
- **Total: 9-12 hours**

## Rollout Plan

1. Add route manager service
2. Integrate with interface scan
3. Add to backend startup
4. Update health endpoint
5. Add sudoers entry for route commands
6. Test on Pi with USB shuffle simulation
7. Update SOW-069 to use routing status

## Future Enhancements

1. **Multi-agent support**: Route to multiple agent devices
2. **Failover**: If primary tether fails, try backup path
3. **Metrics**: Track route stability, reconnection frequency
4. **Alerts**: Notify if agent connection flaps
