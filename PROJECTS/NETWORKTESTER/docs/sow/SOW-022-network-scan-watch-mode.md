# SOW-022: Network Scan Watch Mode - Live Ping Latency Plot

## Overview

**Purpose:** Add watch mode to Network Scan page with a popup showing live ping latency plot for multiple watched devices over time.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Extends:** Current Network Scan page (SOW-007)

## Requirements

### Functional Requirements

1. **Watch Toggle on Device Table**
   - New WATCH column with toggle button per device
   - Toggle states: ◉ (watching) / ○ (not watching)
   - Tapping toggles watch state
   - Can watch multiple devices simultaneously

2. **OPEN WATCH VIEW Button**
   - Shown in footer when at least 1 device is watched
   - Shows count of watched devices: "OPEN WATCH VIEW (2)"
   - Disabled/hidden when 0 devices watched
   - Opens Watch View popup

3. **Watch View Popup**
   - Full-width popup with live ping latency plot
   - Time-based X-axis (last 60 seconds)
   - Latency Y-axis in milliseconds (auto-scaling)
   - One line per watched device (color-coded)
   - Legend showing device names with line colors

4. **Statistics Table**
   - Shows stats for each watched device
   - Columns: DEVICE, CURR, AVG, MIN, MAX, LOSS
   - Updates in real-time
   - Warning indicator for high loss or latency

5. **Spike Detection**
   - Warning banner when latency exceeds threshold (default: 50ms)
   - Warning icon next to device with issues
   - Visual highlight on the plot at spike points

6. **Background Watching**
   - Pinging continues when popup is closed
   - Data history preserved (last 60 seconds)
   - Can reopen popup to see accumulated data

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Ping Interval | 1 second | Per device |
| Plot History | 60 seconds | Data retention |
| Plot Update | 1000ms | Refresh rate |
| Max Watched | 10 devices | Simultaneous |
| Touch Target | >= 60px | Watch toggles |

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Touch Targets | Minimum 60px for watch toggles |
| ARIA Labels | All interactive elements labeled |
| Live Region | `aria-live="polite"` on statistics |
| Color Coding | Line colors + device names in legend |

## Screen Layout

### Main Page (Updated)
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                    NETWORK SCAN                  Agent: ● CONNECTED │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ DEVICES                                               [ SCAN AGAIN ] │  │
│  │ ┌────────────────┬───────────┬──────────┬────────────┬─────────────┐ │  │
│  │ │ DEVICE         │ IP        │ STATUS   │ PING       │ WATCH       │ │  │
│  │ ├────────────────┼───────────┼──────────┼────────────┼─────────────┤ │  │
│  │ │ Controller PC  │ 10.42.0.1 │ ● ONLINE │ 2ms        │ [ ◉ ]       │ │  │
│  │ │ Front Camera   │ 10.42.0.11│ ● ONLINE │ 5ms        │ [ ◉ ]       │ │  │
│  │ │ Robot Serial   │ 10.42.0.10│ ● ONLINE │ 3ms        │ [ ○ ]       │ │  │
│  │ │ Rear Camera    │ 10.42.0.13│ ● ONLINE │ 4ms        │ [ ○ ]       │ │  │
│  │ │ Magneto        │ 10.42.0.100│○ OFFLINE│ -          │ [ ○ ]       │ │  │
│  │ └────────────────┴───────────┴──────────┴────────────┴─────────────┘ │  │
│  │                                                                      │  │
│  │ 5 devices found  •  4 online  •  2 watching                          │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                                    [ OPEN WATCH VIEW (2) ] │
└────────────────────────────────────────────────────────────────────────────┘
```

### Watch View Popup
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                           LIVE PING MONITOR                                  │
│                                                    Watching: 2 devices       │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ms   ━━━ Controller PC    ━━━ Front Camera                                  │
│  25 ┤                                                                        │
│     │                                    ╭─╮                                 │
│  20 ┤                              ╭────╯  ╰─╮                               │
│     │                              │          ╰╮                             │
│  15 ┤                             ╭╯           ╰───╮                         │
│     │                            ╭╯                ╰─╮                       │
│  10 ┤                      ╭────╯                    ╰──╮                    │
│     │               ╭─────╯                             ╰───                 │
│   5 ┤    ──────────╯                                                         │
│     │ ───────────────────────────────────────────────────────────────────    │
│   2 ┤────────────────────────────────────────────────────────────────────    │
│     │                                                                        │
│   0 ┼────────┬────────┬────────┬────────┬────────┬────────┬────────┬─────   │
│     -60s    -50s     -40s     -30s     -20s     -10s      0s      now       │
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │ STATISTICS                                                            │   │
│  │ ┌─────────────────┬────────┬────────┬────────┬────────┬────────────┐  │   │
│  │ │ DEVICE          │ CURR   │ AVG    │ MIN    │ MAX    │ LOSS       │  │   │
│  │ ├─────────────────┼────────┼────────┼────────┼────────┼────────────┤  │   │
│  │ │ ━ Controller PC │ 2ms    │ 2.1ms  │ 1ms    │ 4ms    │ 0%         │  │   │
│  │ │ ━ Front Camera  │ 18ms   │ 8.2ms  │ 4ms    │ 22ms   │ 0%         │  │   │
│  │ └─────────────────┴────────┴────────┴────────┴────────┴────────────┘  │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│                                            [ CLEAR HISTORY ]    [ CLOSE ]    │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Watch View with Spike Alert
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                           LIVE PING MONITOR                                  │
│  ⚠ LATENCY SPIKE DETECTED                              Watching: 2 devices  │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ms   ━━━ Controller PC    ━━━ Front Camera                                  │
│ 100 ┤                                              ╭╮                        │
│     │                                              ││                        │
│  80 ┤                                              ││                        │
│     │                                              ││                        │
│  60 ┤                                              ││                        │
│     │                                              │╰╮                       │
│  40 ┤                                             ╭╯ ╰╮                      │
│     │                                            ╭╯   ╰─╮                    │
│  20 ┤                                      ╭────╯       ╰───                 │
│     │               ╭─────────────────────╯                                  │
│   5 ┤    ──────────╯                                                         │
│     │ ───────────────────────────────────────────────────────────────────    │
│   0 ┼────────┬────────┬────────┬────────┬────────┬────────┬────────┬─────   │
│     -60s    -50s     -40s     -30s     -20s     -10s      0s      now       │
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │ STATISTICS                                                            │   │
│  │ ┌─────────────────┬────────┬────────┬────────┬────────┬────────────┐  │   │
│  │ │ DEVICE          │ CURR   │ AVG    │ MIN    │ MAX    │ LOSS       │  │   │
│  │ ├─────────────────┼────────┼────────┼────────┼────────┼────────────┤  │   │
│  │ │ ━ Controller PC │ 2ms    │ 2.3ms  │ 1ms    │ 5ms    │ 0%         │  │   │
│  │ │ ━ Front Camera  │ 12ms   │ 15.4ms │ 4ms    │ 98ms   │ 2%     ⚠   │  │   │
│  │ └─────────────────┴────────┴────────┴────────┴────────┴────────────┘  │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│                                            [ CLEAR HISTORY ]    [ CLOSE ]    │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Watch Toggle Button
| Property | Value |
|----------|-------|
| Size | 60px × 60px |
| Watching icon | ◉ (filled circle) |
| Not watching icon | ○ (empty circle) |
| Watching color | text-green-500 |
| Not watching color | text-gray-500 |

### OPEN WATCH VIEW Button
| Property | Value |
|----------|-------|
| Size | 220px × 56px |
| Background (enabled) | bg-blue-600 |
| Background (disabled) | bg-gray-700, opacity-50 |
| Shows count | "(N)" suffix when N > 0 |

### Watch View Popup
| Property | Value |
|----------|-------|
| Width | 90% of screen (max 1600px) |
| Height | 85% of screen |
| Background | bg-card with border |
| Border radius | 16px |
| Backdrop | Black 70% opacity |

### Ping Latency Plot
| Property | Value |
|----------|-------|
| Height | 350px |
| X-axis | Time: -60s to now |
| Y-axis | Latency: 0 to auto-max (min 25ms) |
| Grid lines | Horizontal at intervals |
| Line width | 2px |
| Data points | Circle markers at each ping |

### Line Colors (up to 10 devices)
| Index | Color | Tailwind |
|-------|-------|----------|
| 1 | Blue | #3B82F6 (blue-500) |
| 2 | Green | #22C55E (green-500) |
| 3 | Yellow | #EAB308 (yellow-500) |
| 4 | Purple | #A855F7 (purple-500) |
| 5 | Cyan | #06B6D4 (cyan-500) |
| 6 | Orange | #F97316 (orange-500) |
| 7 | Pink | #EC4899 (pink-500) |
| 8 | Lime | #84CC16 (lime-500) |
| 9 | Indigo | #6366F1 (indigo-500) |
| 10 | Red | #EF4444 (red-500) |

### Statistics Table
| Column | Width | Content |
|--------|-------|---------|
| DEVICE | 200px | Color line + name |
| CURR | 80px | Current ping (ms) |
| AVG | 80px | Average over window |
| MIN | 80px | Minimum seen |
| MAX | 80px | Maximum seen |
| LOSS | 100px | Packet loss % + warning |

### Warning Thresholds
| Metric | Warning Level |
|--------|---------------|
| Latency | > 50ms |
| Packet Loss | > 5% |
| Spike | > 3x average |

## Component Structure

### Props Interfaces

```typescript
// WatchToggle.tsx
interface WatchToggleProps {
  isWatching: boolean;
  onToggle: () => void;
  disabled?: boolean;
}

// WatchViewPopup.tsx
interface WatchViewPopupProps {
  isOpen: boolean;
  watchedDevices: WatchedDevice[];
  onClearHistory: () => void;
  onClose: () => void;
}

interface WatchedDevice {
  id: string;
  name: string;
  ip: string;
  color: string;
  pingHistory: PingDataPoint[];
  stats: PingStats;
}

interface PingDataPoint {
  timestamp: number;              // Unix ms
  latencyMs: number | null;       // null = packet lost
}

interface PingStats {
  current: number | null;
  average: number;
  min: number;
  max: number;
  lossPercent: number;
  hasWarning: boolean;
}

// PingLatencyPlot.tsx
interface PingLatencyPlotProps {
  devices: WatchedDevice[];
  windowSeconds: number;          // Default 60
}

// PingStatsTable.tsx
interface PingStatsTableProps {
  devices: WatchedDevice[];
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Watch toggle (per device) | `watch-toggle-{ip}` |
| Open watch view button | `open-watch-view-button` |
| Watch count badge | `watch-count` |
| Watch view popup | `watch-view-popup` |
| Ping latency plot | `ping-latency-plot` |
| Plot legend | `plot-legend` |
| Stats table | `ping-stats-table` |
| Stats row (per device) | `stats-row-{ip}` |
| Warning banner | `warning-banner` |
| Clear history button | `clear-history-button` |
| Close button | `close-watch-view-button` |

## State Management

### Watch State
```typescript
interface NetworkScanWatchState {
  watchedDeviceIds: string[];           // IPs being watched
  pingHistory: Map<string, PingDataPoint[]>;  // IP -> history
  isWatchViewOpen: boolean;
  spikeDetected: boolean;
}
```

### Ping Collection
```typescript
// Runs in background when any device is watched
const PING_INTERVAL = 1000;  // 1 second
const HISTORY_WINDOW = 60;   // 60 seconds of data

useEffect(() => {
  if (watchedDeviceIds.length === 0) return;

  const interval = setInterval(async () => {
    for (const ip of watchedDeviceIds) {
      const result = await pingDevice(ip);
      addPingDataPoint(ip, {
        timestamp: Date.now(),
        latencyMs: result.success ? result.latencyMs : null,
      });
    }

    // Trim old data
    trimHistoryToWindow(HISTORY_WINDOW);

    // Check for spikes
    checkForSpikes();
  }, PING_INTERVAL);

  return () => clearInterval(interval);
}, [watchedDeviceIds]);
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── NetworkScan/
│       └── index.tsx                   # Main page (update)
├── components/
│   └── NetworkScan/
│       ├── index.ts                    # Exports
│       ├── DeviceTable.tsx             # Device list (update - add WATCH column)
│       ├── WatchToggle.tsx             # Watch toggle button (new)
│       ├── WatchViewPopup.tsx          # Watch popup container (new)
│       ├── PingLatencyPlot.tsx         # Time-series chart (new)
│       ├── PingStatsTable.tsx          # Statistics table (new)
│       └── WarningBanner.tsx           # Spike alert (new)
├── hooks/
│   └── usePingWatcher.ts               # Ping collection hook (new)
```

## Plot Implementation Notes

### Charting Library
Use one of:
- **Recharts** (already in project) - simple line chart
- **Chart.js** - good real-time support
- **Canvas API** - custom drawing for performance

### Real-Time Updates
```typescript
// Smooth scrolling effect for time axis
const plotData = useMemo(() => {
  const now = Date.now();
  const windowStart = now - (windowSeconds * 1000);

  return devices.map(device => ({
    ...device,
    plotPoints: device.pingHistory
      .filter(p => p.timestamp >= windowStart)
      .map(p => ({
        x: (p.timestamp - windowStart) / 1000,  // seconds from window start
        y: p.latencyMs,
      })),
  }));
}, [devices, windowSeconds]);
```

### Y-Axis Auto-Scaling
```typescript
const yMax = useMemo(() => {
  const allValues = devices
    .flatMap(d => d.pingHistory)
    .map(p => p.latencyMs)
    .filter(v => v !== null);

  const maxValue = Math.max(...allValues, 25);  // minimum 25ms

  // Round up to nice number
  if (maxValue <= 25) return 25;
  if (maxValue <= 50) return 50;
  if (maxValue <= 100) return 100;
  return Math.ceil(maxValue / 50) * 50;
}, [devices]);
```

## Footer Button States

### Main Page
| Condition | Button State |
|-----------|--------------|
| 0 devices watched | Button hidden or disabled |
| 1+ devices watched | "OPEN WATCH VIEW (N)" enabled |

### Watch View Popup
| Button | Action |
|--------|--------|
| CLEAR HISTORY | Clears all ping history, restarts collection |
| CLOSE | Closes popup (watching continues in background) |

## Acceptance Criteria

### Must Have
- [ ] WATCH column added to device table
- [ ] Watch toggle buttons (◉/○) work correctly
- [ ] OPEN WATCH VIEW button shows count
- [ ] Button disabled when 0 devices watched
- [ ] Popup shows live ping latency plot
- [ ] X-axis shows time (-60s to now)
- [ ] Y-axis shows latency in ms (auto-scaling)
- [ ] Multiple device lines with different colors
- [ ] Legend shows device name + color
- [ ] Statistics table shows CURR/AVG/MIN/MAX/LOSS
- [ ] CLOSE button closes popup
- [ ] Pinging continues in background when popup closed

### Should Have
- [ ] Spike detection with warning banner
- [ ] Warning icon on devices with high latency/loss
- [ ] CLEAR HISTORY button resets data
- [ ] Smooth plot animation as data scrolls
- [ ] Null points (packet loss) shown as gaps in line

### Could Have
- [ ] Configurable time window (30s, 60s, 5min)
- [ ] Export ping history to CSV
- [ ] Audio alert on spike detection
- [ ] Zoom/pan on plot

## Test Plan

1. **Unit Tests**
   - Watch toggle state management
   - Ping stats calculations (avg, min, max, loss)
   - Spike detection logic
   - History window trimming

2. **Integration Tests**
   - Full watch flow (toggle → open → view → close)
   - Multiple devices watching simultaneously
   - Background ping collection

3. **Manual Tests**
   - Visual accuracy of plot
   - Touch responsiveness on Pi
   - Plot performance with 10 devices
   - Real network latency visualization
