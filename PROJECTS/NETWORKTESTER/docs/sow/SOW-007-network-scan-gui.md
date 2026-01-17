# SOW-007: Kiosk GUI - Network Scan

## Overview

**Purpose:** GUI for discovering and monitoring devices on the robotics network (10.42.0.x).

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS (in Chromium kiosk mode)

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Network Scanning**
   - Scan all known device IPs
   - Check device-specific ports
   - Detect unknown devices on subnet
   - Report ping latency

2. **Device Table**
   - Show all devices in scrollable table
   - Status indicator (online/offline/degraded/unknown)
   - IP address, name, type, ping, ports
   - Selectable rows

3. **Polling Modes**
   - Full scan (all devices, all ports)
   - Re-poll selected (single device deep scan)
   - Watch mode (continuous polling of selected device)
   - Auto-refresh in background

4. **Summary Display**
   - Count of online/offline/degraded/unknown
   - Total device count
   - Last scan timestamp

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Touch Target Size | >= 60px | All interactive elements |
| Full Scan Time | < 5 seconds | All known devices with ports |
| Watch Interval | 1.5 seconds | Between polls |
| Table Row Height | >= 60px | For easy touch selection |
| Memory Usage | < 100MB | During scan |
| Background Refresh | 10 seconds | Lightweight ping-only |

1. **Scan Speed:** Full scan < 5 seconds
2. **Watch Interval:** 1-2 seconds between polls
3. **Touch-optimized:** Large buttons (min 60px), tap to select rows

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard Navigation | Tab through rows and buttons, Enter to select |
| Focus Indicators | Visible focus ring (3px outline) on rows and controls |
| ARIA Labels | Table rows and buttons have descriptive aria-labels |
| Live Regions | Scan status and device changes announced via aria-live |
| Color Contrast | Minimum 4.5:1 ratio for status indicators and text |

## Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                           NETWORK SCAN                           Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  Scanning 10.42.0.x    ████████████████████████  18/18 devices    Last scan: 10:32:15   │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  STATUS │    IP ADDRESS   │      DEVICE NAME       │   TYPE   │  PING  │     PORTS      │ │
│   ├─────────┼─────────────────┼────────────────────────┼──────────┼────────┼────────────────┤ │
│   │    ●    │   10.42.0.1     │  Controller PC         │ control  │  1.2ms │       --       │ │
│   │    ●    │   10.42.0.10    │  Robot TCP-RS485       │ serial   │  0.8ms │  1002✓ 1003✓   │ │
│   │    ●    │   10.42.0.11    │  Front Camera          │ camera   │  1.1ms │  554✓ 8554✓    │ │
│   │ ►► ○    │   10.42.0.12    │  Payload Camera        │ camera   │   --   │       --       │ │
│   │    ●    │   10.42.0.13    │  Rear Camera           │ camera   │  1.3ms │     554✓       │ │
│   │    ●    │   10.42.0.20    │  Auxiliary TCP-Serial  │ serial   │  1.0ms │    1002✓       │ │
│   │    ●    │   10.42.0.100   │  Magneto (LattePanda)  │ compute  │  2.1ms │       --       │ │
│   │    ●    │   10.42.0.101   │  Magneto Femto         │ camera   │  1.8ms │       --       │ │
│   │    ●    │   10.42.0.111   │  Scope 4K Femto        │ camera   │  1.5ms │  1002✓ 1003✓   │ │
│   │    ●    │   10.42.0.113   │  Monic PWM PCB         │ control  │  1.2ms │    1002✓       │ │
│   │    ◐    │   10.42.0.201   │  Argus Lidar           │ lidar    │  0.9ms │  2368✓ 56300✗  │ │
│   │    ●    │   10.42.0.202   │  Argus TCP2Serial/IMU  │ serial   │  1.0ms │  1002✓ 1003✓   │ │
│   │    ○    │   10.42.0.205   │  Sonobotics UT Module  │ sensor   │   --   │       --       │ │
│   │    ●    │   10.42.0.206   │  Thornetix UT Module   │ sensor   │  1.4ms │    3134✓       │ │
│   │    ⚠    │   10.42.0.99    │  (Unknown Device)      │    ?     │  3.2ms │       --       │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌────────────────────────────────────────────────────────────────────────────────────────┐   │
│   │  ►► WATCHING: 10.42.0.12 (Payload Camera)     Polls: 14     Last: OFFLINE     1.2s ago │   │
│   └────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                                │
│   ┌────────────────────────────────────────────────────────────────────────────────────────┐   │
│   │   SUMMARY:   ● Online: 11    ◐ Degraded: 1    ○ Offline: 2    ⚠ Unknown: 1   Total: 15 │   │
│   └────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│   │                 │  │                 │  │    ▣ WATCH      │  │                 │          │
│   │    SCAN ALL     │  │    RE-POLL      │  │    SELECTED     │  │   STOP SCAN     │          │
│   │                 │  │    SELECTED     │  │      (ON)       │  │                 │          │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px | "◄ BACK" |
| Title | Center | 300px | "NETWORK SCAN" |
| Agent Status | Right | 250px | "Agent: ● STATUS" |

### Progress Bar (50px height)
- Scan progress indicator
- Device count (scanned/total)
- Last scan timestamp

### Device Table
| Column | Width | Content |
|--------|-------|---------|
| STATUS | 80px | Status icon (●○◐⚠) + selection indicator (►►) |
| IP ADDRESS | 150px | Device IP |
| DEVICE NAME | 250px | Human-readable name |
| TYPE | 100px | Device type category |
| PING | 80px | Latency in ms or "--" |
| PORTS | 200px | Port status (port✓ or port✗) |

### Status Icons
| Status | Icon | Color | Meaning |
|--------|------|-------|---------|
| Online | ● | Green (#22c55e) | Ping OK, all ports OK |
| Degraded | ◐ | Yellow (#eab308) | Ping OK, some ports failed |
| Offline | ○ | Red (#ef4444) | Ping failed |
| Unknown | ⚠ | Orange (#f97316) | Unknown device found |
| Selected | ►► | Blue (#3b82f6) | Row is selected |

### Watch Status Bar (50px height)
Visible only when watch mode is active:
- Device being watched
- Poll count
- Last result
- Time since last poll

### Summary Bar (50px height)
- Online count
- Degraded count
- Offline count
- Unknown count
- Total count

### Control Buttons
| Button | Size | Function |
|--------|------|----------|
| SCAN ALL | 180px × 70px | Full scan of all devices |
| RE-POLL SELECTED | 180px × 70px | One-shot scan of selected device |
| WATCH SELECTED | 180px × 70px | Toggle continuous polling |
| STOP SCAN | 180px × 70px | Stop any running scan/watch |

## Polling Modes

### 1. Full Scan (SCAN ALL)
```python
async def scan_all():
    """Scan all known devices + subnet discovery."""
    results = []

    # Scan known devices in parallel
    tasks = [scan_device(ip, config) for ip, config in KNOWN_DEVICES.items()]
    results = await asyncio.gather(*tasks)

    # Optional: discover unknown devices
    unknown = await discover_unknown_devices()

    return results + unknown
```

### 2. Re-poll Selected (RE-POLL SELECTED)
```python
async def repoll_device(ip: str):
    """Deep scan of single device."""
    config = KNOWN_DEVICES.get(ip, {"tests": ["ping"]})
    return await scan_device(ip, config)
```

### 3. Watch Mode (WATCH SELECTED)
```python
async def watch_device(ip: str, interval: float = 1.5):
    """Continuous polling until cancelled."""
    poll_count = 0
    while not cancelled:
        result = await scan_device(ip, KNOWN_DEVICES.get(ip))
        poll_count += 1
        yield WatchUpdate(ip, poll_count, result)
        await asyncio.sleep(interval)
```

### 4. Background Auto-refresh
```python
# Lightweight ping-only refresh every 10 seconds
async def background_refresh():
    while screen_active:
        for ip in KNOWN_DEVICES:
            ping_result = await ping(ip)
            update_table_row(ip, ping_result)
        await asyncio.sleep(10)
```

## Device Database

Uses the known device database from SOW-004:

```python
KNOWN_DEVICES = {
    "10.42.0.1": {"name": "Controller PC", "type": "controller", "tests": ["ping"]},
    "10.42.0.10": {"name": "Robot TCP-RS485", "type": "serial", "tests": ["ping", "tcp:1002", "tcp:1003"]},
    "10.42.0.11": {"name": "Front Camera", "type": "camera", "tests": ["ping", "tcp:554", "tcp:8554"]},
    # ... etc
}
```

## Row Selection

### Touch Interaction
- Tap a row to select it
- Selected row highlighted with blue background
- Selection indicator (►►) shown in status column
- Only one row can be selected at a time
- Tap selected row again to deselect

### Selection State
```python
class DeviceTable:
    selected_ip: Optional[str] = None

    def on_row_tap(self, ip: str):
        if self.selected_ip == ip:
            self.selected_ip = None  # Deselect
        else:
            self.selected_ip = ip  # Select
        self.refresh_table()
```

## Screen States

### Idle State
- Table shows last scan results
- All buttons enabled
- No watch active

### Scanning State
- Progress bar animating
- SCAN ALL disabled
- STOP SCAN enabled
- Table updates as results come in

### Watching State
- Watch status bar visible
- WATCH SELECTED shows "(ON)"
- Selected row shows ►► indicator
- STOP SCAN enabled

### No Selection State
- RE-POLL SELECTED disabled
- WATCH SELECTED disabled

## API Integration

### Via Agent API
```python
# POST /devices/scan
response = await agent.post("/devices/scan", {
    "targets": "known",  # or "all" for subnet scan
    "timeout_ms": 1000,
    "include_ports": True
})

# Response
{
    "devices": [...],
    "unknown_devices": [...],
    "duration_ms": 2500
}
```

### Direct Scan (Alternative)
If running scan from Kiosk directly (not via Agent):
```python
from shared.device_detection import scanner
results = await scanner.scan_all_devices(timeout_ms=1000)
```

## File Structure

```
packages/kiosk-ui/
└── src/
    └── pages/
        └── NetworkScan/
            └── index.tsx              # Main page
    └── components/
        └── NetworkScan/
            ├── DeviceTable.tsx        # Scrollable device table
            ├── ProgressBar.tsx        # Scan progress indicator
            ├── WatchStatus.tsx        # Watch mode status bar
            └── SummaryBar.tsx         # Device count summary
```

## Acceptance Criteria

### Must Have
- [ ] Device table with all columns
- [ ] Status icons with correct colors
- [ ] SCAN ALL triggers full network scan
- [ ] Row selection via tap
- [ ] RE-POLL SELECTED scans single device
- [ ] Summary shows correct counts
- [ ] Back button returns to main menu

### Should Have
- [ ] WATCH SELECTED for continuous polling
- [ ] Watch status bar with poll count
- [ ] Progress bar during scan
- [ ] STOP SCAN cancels operations

### Could Have
- [ ] Unknown device discovery
- [ ] Background auto-refresh
- [ ] Sort table by column
- [ ] Filter by status

## Test Plan

1. **Unit Tests**
   - Test row selection logic
   - Test status determination
   - Test polling state machine

2. **Integration Tests**
   - Mock device scan responses
   - Test watch mode start/stop
   - Test concurrent operations

3. **Manual Tests**
   - Scan real network
   - Test watch mode on offline device
   - Verify touch responsiveness

## Estimated Effort

- Screen layout: 1 hour
- Device table component: 1.5 hours
- Row selection: 30 min
- Polling modes: 2 hours
- Watch status bar: 30 min
- API integration: 1 hour
- Testing: 1.5 hours

**Total: ~8 hours**
