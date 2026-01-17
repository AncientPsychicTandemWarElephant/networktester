# SOW-030: Network Scan Page Optimization

## Overview
Optimize the Network Scan page by simplifying the watch functionality, adding scan mode options, and enhancing the Live Ping popup with better controls for monitoring network latency.

## Current State Analysis

### Existing Features
- **DeviceTable** - Shows devices with STATUS, IP, NAME, TYPE, PING, PORTS columns
- **Watch column** - Per-row circle toggles (○/◉) to add devices to watch list
- **WatchViewPopup** - Shows ping latency plot and statistics table
- **Footer buttons** - OPEN WATCH VIEW, STOP, WATCH, RE-POLL, SCAN ALL
- **Progress bar** - Shows scan progress with last scan time
- **Online filter** - Toggle to show only online devices
- **Summary** - Online/offline/degraded counts via SummaryBar component

### Current Issues
1. Too many watch-related controls scattered across the page
2. Watch toggles in table are circles, should be checkboxes
3. "Open Watch View" button text too large
4. No scan mode option (known devices vs wide sweep)
5. Ping rate is hardcoded (1000ms in usePingWatcher)
6. No Y-axis scaling controls on latency plot
7. No X-axis window size options

---

## Section 0: Type Definitions (Prerequisite)

### 0.1 File Location
All new types added to: `packages/kiosk-ui/src/components/NetworkScan/types.ts`

### 0.2 New Types
```typescript
// Add to types.ts after existing interfaces

export type ScanMode = 'known' | 'wide';
export type PingRate = 500 | 1000 | 2000 | 5000;
export type WindowSize = 30 | 60 | 120 | 300;

export interface YAxisState {
  mode: 'auto' | 'fixed';
  fixedMax: number;  // Current fixed value in ms
}

export interface ScanModeState {
  mode: ScanMode;
  rangeStart: string;  // IPv4 format: "10.42.0.1"
  rangeEnd: string;    // IPv4 format: "10.42.0.255"
}

export const Y_SCALE_STEPS = [10, 25, 50, 100, 200, 500, 1000] as const;

export const PING_RATE_OPTIONS: { label: string; value: PingRate }[] = [
  { label: '0.5s', value: 500 },
  { label: '1s', value: 1000 },
  { label: '2s', value: 2000 },
  { label: '5s', value: 5000 },
];

export const WINDOW_SIZE_OPTIONS: { label: string; value: WindowSize }[] = [
  { label: '30s', value: 30 },
  { label: '1m', value: 60 },
  { label: '2m', value: 120 },
  { label: '5m', value: 300 },
];
```

### 0.3 Updated ScanState Type
```typescript
// In pages/NetworkScan/index.tsx
// BEFORE
type ScanState = 'idle' | 'scanning' | 'watching';

// AFTER
type ScanState = 'idle' | 'scanning';
```

---

## Specification

### 1. Network Scan Page Layout Simplification

#### 1.1 Remove Watch Column from DeviceTable

**Props Change:**
```typescript
// BEFORE (current)
export interface DeviceTableProps {
  devices: DeviceResult[];
  selectedIp: string | null;
  onSelect: (ip: string | null) => void;
  scanning?: boolean;
  watchedIds?: Set<string>;           // REMOVE
  onToggleWatch?: (device: { ip: string; name: string }) => void;  // REMOVE
}

// AFTER
export interface DeviceTableProps {
  devices: DeviceResult[];
  selectedIp: string | null;
  onSelect: (ip: string | null) => void;
  scanning?: boolean;
  summary: { online: number; offline: number };  // NEW: for footer row
}
```

#### 1.2 Updated DeviceTable Structure
```
┌────────┬───────────────┬──────────────────────┬─────────┬───────┬────────┐
│ STATUS │ IP ADDRESS    │ DEVICE NAME          │ TYPE    │ PING  │ PORTS  │
├────────┼───────────────┼──────────────────────┼─────────┼───────┼────────┤
│ ►►●    │ 10.42.0.1     │ Controller PC        │ control │ 1ms   │ --     │
│   ●    │ 10.42.0.10    │ Robot TCP-RS485      │ serial  │ 2ms   │ 1002✓  │
│   ...  │ ...           │ ...                  │ ...     │ ...   │ ...    │
├────────┴───────────────┴──────────────────────┴─────────┴───────┴────────┤
│  ● 12 Online  ○ 4 Offline                                                │
└──────────────────────────────────────────────────────────────────────────┘
```

#### 1.3 Table Footer Summary Row
- Add `<tfoot>` with summary row inside DeviceTable
- Shows: `● {online} Online  ○ {offline} Offline`
- Styling: `bg-gray-800 text-sm text-gray-400`
- Remove separate `<SummaryBar>` component usage from page

#### 1.4 Removals from NetworkScan/index.tsx
```typescript
// REMOVE these imports
import { WatchStatus } from '../../components/NetworkScan';

// REMOVE these state variables
const [watchPollCount, setWatchPollCount] = useState(0);
const [watchLastResult, setWatchLastResult] = useState<DeviceStatus | null>(null);
const [watchSecondsAgo, setWatchSecondsAgo] = useState(0);

// REMOVE startWatch function (lines 151-192)

// REMOVE WatchStatus component usage (lines 292-299)
<WatchStatus
  visible={scanState === 'watching'}
  ...
/>

// REMOVE watch count indicator (lines 303-308)
{watchCount > 0 && (
  <div className="text-sm text-gray-400">...</div>
)}

// REMOVE separate SummaryBar usage
<SummaryBar {...summary} />
```

---

### 2. Scan Mode Toggle

#### 2.1 Known vs Wide Scan
```
( KNOWN ⦿ )  ( ○ WIDE )
16 devices    10.42.0.1-255
```

| Mode | Behavior | Duration |
|------|----------|----------|
| **KNOWN** (default) | Scans only the 16 predefined devices in `KNOWN_DEVICES` array | Fast (~3-5s) |
| **WIDE** | Sweeps entire IP range (10.42.0.1-255) | Slow (~30-60s) |

#### 2.2 State Location
```typescript
// In NetworkScan/index.tsx
const [scanModeState, setScanModeState] = useState<ScanModeState>({
  mode: 'known',
  rangeStart: '10.42.0.1',
  rangeEnd: '10.42.0.255'
});
```

#### 2.3 Wide Scan Behavior
- Scans IPs sequentially from rangeStart to rangeEnd
- Updates progress bar: "Scanning 45/255"
- Adds newly discovered devices to the table dynamically
- Discovered devices that respond are added with status `online`
- Non-responding IPs are NOT added to the table (unlike KNOWN mode)

**Wide Scan Configuration:**
- Per-IP timeout: 500ms (faster than known device scan)
- Max concurrent requests: 10 (parallel scanning)
- Total scan timeout: 2 minutes
- Progress shows device count in parentheses when discovering: "45/255 (3 found)"

#### 2.4 Wide Scan Edge Cases
- **Device already in KNOWN_DEVICES**: Use existing device info (name, type, ports), update status and ping only
- **Scan interrupted**: Click SCAN ALL again during scan to cancel (button changes to "CANCEL")
- **Escape key**: Also cancels active scan

#### 2.5 UI Specification
```
Scan Mode Toggle Styling:
- Container: flex gap-2
- Each option: px-4 py-2 rounded-lg min-h-[44px]
- Selected: bg-blue-600 text-white
- Unselected: bg-gray-700 text-gray-300 hover:bg-gray-600
- Label below: text-xs text-gray-400 mt-1
- Disabled during scan: opacity-50 cursor-not-allowed
```

#### 2.6 Accessibility
```
- Container: role="radiogroup" aria-label="Scan mode"
- Each option: role="radio" aria-checked={isSelected}
- Keyboard: Tab between options, Space/Enter to select
```

---

### 3. Simplified Footer

#### 3.1 New Footer Layout
```
┌──────────────────────────────────────────────────────────────────────────────┐
│  ( KNOWN ⦿ ) ( ○ WIDE )        [ RE-POLL ]  [ LIVE PING ]  [  SCAN ALL  ]   │
│  16 devices    10.42.0.1-255                                                 │
└──────────────────────────────────────────────────────────────────────────────┘
```

During active scan:
```
┌──────────────────────────────────────────────────────────────────────────────┐
│  ( KNOWN ⦿ ) ( ○ WIDE )        [ RE-POLL ]  [ LIVE PING ]  [   CANCEL   ]   │
│  16 devices    10.42.0.1-255                    (disabled)     (red)         │
└──────────────────────────────────────────────────────────────────────────────┘
```

#### 3.2 Button Specifications

| Button | Width | Color | Enabled When | Action |
|--------|-------|-------|--------------|--------|
| RE-POLL | 140px | Blue (`bg-blue-600`) | Device selected AND idle | Re-scan selected device |
| LIVE PING | 160px | Blue (`bg-blue-600`) | Idle state | Open Live Ping popup |
| SCAN ALL | 160px | Green (`bg-green-600`) | Idle | Start scan (KNOWN or WIDE) |
| CANCEL | 160px | Red (`bg-red-600`) | Scanning | Stop active scan |

#### 3.3 Disabled Button Styling
```
- Background: bg-gray-700
- Text: text-gray-400
- Cursor: cursor-not-allowed
- Opacity: opacity-50
```

#### 3.4 Removed Elements
- **STOP button** - Replaced by CANCEL (only shows during scan)
- **WATCH button** - Functionality moved to popup
- **OPEN WATCH VIEW button** - Renamed to LIVE PING

---

### 4. Live Ping Popup (formerly WatchViewPopup)

#### 4.1 Rename
- File: `WatchViewPopup.tsx` → `LivePingPopup.tsx`
- Component: `WatchViewPopup` → `LivePingPopup`
- Title: "LIVE PING MONITOR"
- Button label: "OPEN WATCH VIEW" → "LIVE PING"

#### 4.2 Complete Props Interface
```typescript
export interface LivePingPopupProps {
  isOpen: boolean;
  availableDevices: DeviceResult[];  // All online/degraded devices from scan
  watchedDevices: WatchedDevice[];   // Currently watched with stats
  watchedIds: Set<string>;
  onToggleWatch: (device: { ip: string; name: string }) => void;
  onClearHistory: () => void;
  onClose: () => void;
  // Ping rate
  pingRate: PingRate;
  onPingRateChange: (rate: PingRate) => void;
  // Window size
  windowSize: WindowSize;
  onWindowSizeChange: (size: WindowSize) => void;
  // Y-axis
  yAxisState: YAxisState;
  onYAxisChange: (state: YAxisState) => void;
}
```

#### 4.3 New Layout Structure
```
┌──────────────────────────────────────────────────────────────────────────────┐
│  LIVE PING MONITOR                                              [  CLOSE  ] │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Ping Rate:  [ 0.5s ]  [ 1s ]  (( 2s ))  [ 5s ]         ⚠ LATENCY WARNING   │
│                                                                              │
│  Window:  [ 30s ]  (( 1m ))  [ 2m ]  [ 5m ]                                  │
│                                                                              │
│        [+]                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │ 50ms ┤                           (latency plot)                        │  │
│  │  0ms ┼─────────────────────────────────────────────────────────────────│  │
│  │      -60s                        ...                            now    │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│        [-]  [AUTO]                                                           │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │   │ DEVICE              │  CURR  │  AVG   │  MIN   │  MAX   │  LOSS    │  │
│  ├───┼─────────────────────┼────────┼────────┼────────┼────────┼──────────┤  │
│  │ ☑ │ ── Front Camera     │  3.2ms │  4.1ms │  2.1ms │ 18.3ms │   0.0%   │  │
│  │ ☑ │ ── Robot TCP-RS485  │  2.1ms │  2.8ms │  1.8ms │  5.2ms │   0.5% ⚠ │  │
│  │ ☐ │ ── Kiosk Pi         │   --   │   --   │   --   │   --   │    --    │  │
│  └───┴─────────────────────┴────────┴────────┴────────┴────────┴──────────┘  │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  [ CLEAR HISTORY ]                                                           │
└──────────────────────────────────────────────────────────────────────────────┘
```

#### 4.4 Focus Management
- On open: Focus CLOSE button in header
- Tab: Cycles through interactive elements within popup
- Escape: Close popup
- On close: Return focus to LIVE PING button

#### 4.5 Animation
- Open: Fade in backdrop (200ms), scale up content from 95% (200ms)
- Close: Reverse animation (150ms)

---

### 5. Ping Rate Control

#### 5.1 Options
| Label | Interval | Notes |
|-------|----------|-------|
| 0.5s | 500ms | High frequency, more data points |
| 1s | 1000ms | Balanced |
| 2s (default) | 2000ms | Default for SOW-030 |
| 5s | 5000ms | Low frequency, gentler on network |

#### 5.2 State Location
State lives in `usePingWatcher` hook to persist across popup close/open.

#### 5.3 Implementation Note
Changing pingRate must restart the ping interval:
```typescript
useEffect(() => {
  if (watchedIds.size === 0) return;

  // Clear existing interval
  clearInterval(intervalRef.current);

  // Start new interval with current pingRate
  intervalRef.current = setInterval(pingAllDevices, pingRate);

  return () => clearInterval(intervalRef.current);
}, [watchedIds, pingRate]);
```

#### 5.4 UI Styling
```
Ping Rate Selector:
- Layout: inline-flex gap-2 items-center
- Label: "Ping Rate:" text-gray-400 text-sm mr-2
- Each option: px-3 py-1.5 rounded-lg text-sm min-h-[36px]
- Selected: bg-blue-600 text-white
- Unselected: bg-gray-700 text-gray-300 hover:bg-gray-600
```

---

### 6. Y-Axis Scaling Controls

#### 6.1 Control Layout
```
      [+]           ← Above chart, left-aligned with Y-axis labels
┌──────────────┐
│   (chart)    │
└──────────────┘
      [-] [AUTO]    ← Below chart, left-aligned with Y-axis labels
```

#### 6.2 Scale Steps
Fixed scale options: 10ms, 25ms, 50ms, 100ms, 200ms, 500ms, 1000ms

#### 6.3 Button Behaviors

| Button | Action |
|--------|--------|
| **[+]** | Increase Y-max to next step (e.g., 50→100). Disables AUTO mode. |
| **[-]** | Decrease Y-max to previous step (e.g., 100→50). Disables AUTO mode. Min: 10ms. |
| **[AUTO]** | Enable auto-scaling. Button shows active state when enabled. |

#### 6.4 Auto-Scale Behavior (existing, preserve)
- Finds max value in visible data
- Rounds up to next "nice" number (25, 50, 100, etc.)
- Minimum Y-max is 25ms even with no data

#### 6.5 Fixed Scale Behavior
- Y-max stays at user-selected value
- Data points exceeding Y-max are clipped at top of chart
- No clip indicator needed (user can see line going to top edge)

#### 6.6 State Location
State lives in `usePingWatcher` hook to persist across popup close/open.
```typescript
const [yAxisState, setYAxisState] = useState<YAxisState>({
  mode: 'auto',
  fixedMax: 50
});
```

#### 6.7 Button Styling
```
Y-Axis Control Buttons:
- Size: w-10 h-10 (40px square), min touch target
- [+] / [-]: bg-gray-700 hover:bg-gray-600 text-lg font-bold
- [AUTO] active: bg-blue-600 text-white
- [AUTO] inactive: bg-gray-700 text-gray-300
- All: rounded-lg focus-ring
```

#### 6.8 Accessibility
```
- [+]: aria-label="Increase Y-axis maximum"
- [-]: aria-label="Decrease Y-axis maximum"
- [AUTO]: aria-label="Enable auto-scale" aria-pressed={yAxisState.mode === 'auto'}
```

---

### 7. X-Axis Window Control

#### 7.1 Options
| Label | Window Size | X-axis Labels |
|-------|-------------|---------------|
| 30s | 30 seconds | -30s ... now |
| 1m (default) | 60 seconds | -60s ... now |
| 2m | 120 seconds | -2m ... now |
| 5m | 300 seconds | -5m ... now |

#### 7.2 State Location
State lives in `usePingWatcher` hook to persist across popup close/open.

#### 7.3 History Buffer
```typescript
// In usePingWatcher.ts
// BEFORE
const HISTORY_WINDOW = 60;

// AFTER - Buffer 5 minutes to support all window sizes
const HISTORY_BUFFER = 300;  // 5 minutes in seconds
```

#### 7.4 Behavior
- Chart always shows live data (rolling)
- Changing window size immediately updates the view
- Window size only affects display, not data collection
- Data is always collected at pingRate regardless of window size

#### 7.5 UI Styling
Same styling as Ping Rate selector with label "Window:".

---

### 8. Device Selection in Popup

#### 8.1 Checkbox Column in Stats Table
- Add checkbox column as first column
- Shows ALL online/degraded devices from the main scan
- Checked = device is being pinged and shown on plot
- Unchecked = device not being pinged, shows "--" for all stats

#### 8.2 Updated PingStatsTable Props
```typescript
export interface PingStatsTableProps {
  watchedDevices: WatchedDevice[];           // Devices with stats
  availableDevices: DeviceResult[];          // All online devices
  watchedIds: Set<string>;
  onToggleWatch: (device: { ip: string; name: string }) => void;
  maxWatchedDevices?: number;                // Default: 10
}
```

#### 8.3 Data Flow
```
1. NetworkScan page owns `devices` state
2. Filter to online/degraded: devices.filter(d => d.status === 'online' || d.status === 'degraded')
3. Pass filtered list as `availableDevices` to LivePingPopup
4. usePingWatcher provides `watchedDevices` with stats
```

#### 8.4 Table Behavior
- Scrollable if many devices (max-height with overflow)
- Watched devices sorted to top
- Unwatched devices shown below with "--" stats
- Maximum watched devices: 10 (hard limit from existing code)
- When at limit: Show toast "Maximum 10 devices can be watched"

#### 8.5 Color Assignment
- Assign color when device is first added to watch list
- Store color in deviceInfo map within hook
- Color persists even after unwatching and re-watching
- Only reset on clearHistory()

#### 8.6 Checkbox Styling
```
Checkbox Column:
- Column width: w-[50px]
- Checkbox size: w-5 h-5
- Checked: bg-blue-600 with white checkmark (✓)
- Unchecked: bg-gray-700 border-2 border-gray-500
- Hover: border-gray-400
- Disabled (at max): opacity-50 cursor-not-allowed
```

#### 8.7 Checkbox Accessibility
```
- role="checkbox"
- aria-checked={isWatched}
- aria-label="Watch {device name}"
- When disabled: aria-disabled="true"
```

---

### 9. Edge Cases

#### 9.1 No Devices Online
```
When availableDevices is empty in Live Ping popup:
- Stats table shows message: "No online devices available"
- Plot shows message: "Start a network scan to discover devices"
- Checkbox column hidden (no devices to toggle)
```

#### 9.2 Device Goes Offline While Being Watched
```
When watched device becomes unreachable:
- Keep row in stats table
- Show "--" for CURR column
- Loss percentage increases
- Plot line shows gap (existing behavior)
- Checkbox remains checked
```

#### 9.3 Wide Scan Timeout
```
- Per-IP timeout: 500ms
- Total scan timeout: 2 minutes
- On timeout: Stop scan, show toast "Scan timed out after 2 minutes"
```

#### 9.4 Maximum Watched Devices
```
- Hard limit: 10 devices
- When user tries to check 11th device:
  - Checkbox does not toggle
  - Show toast: "Maximum 10 devices can be watched"
```

#### 9.5 Popup Opened with No Scan Data
```
When popup opened before any scan:
- availableDevices is empty (uses KNOWN_DEVICES with offline status)
- Show all known devices as unchecked
- Stats show "--" for all
- Message: "Run a network scan to update device status"
```

---

### 10. usePingWatcher Hook Changes

#### 10.1 Updated Return Type
```typescript
export interface UsePingWatcherReturn {
  // Existing
  watchedDevices: WatchedDevice[];
  watchedIds: Set<string>;
  isWatchViewOpen: boolean;        // Rename to isLivePingOpen
  toggleWatch: (device: DeviceInfo) => void;
  openWatchView: () => void;       // Rename to openLivePing
  closeWatchView: () => void;      // Rename to closeLivePing
  clearHistory: () => void;

  // NEW for SOW-030
  pingRate: PingRate;
  setPingRate: (rate: PingRate) => void;
  windowSize: WindowSize;
  setWindowSize: (size: WindowSize) => void;
  yAxisState: YAxisState;
  setYAxisState: (state: YAxisState) => void;
}
```

#### 10.2 State Additions
```typescript
// Add to usePingWatcher
const [pingRate, setPingRate] = useState<PingRate>(2000);
const [windowSize, setWindowSize] = useState<WindowSize>(60);
const [yAxisState, setYAxisState] = useState<YAxisState>({
  mode: 'auto',
  fixedMax: 50
});
```

#### 10.3 History Buffer Update
```typescript
// Change from
const HISTORY_WINDOW = 60;

// To
const HISTORY_BUFFER = 300;  // 5 minutes
```

#### 10.4 Interval Restart on Rate Change
The ping interval must be restarted when `pingRate` changes. Add `pingRate` to the useEffect dependency array that manages the interval.

---

### 11. Updated PingLatencyPlot Props

```typescript
export interface PingLatencyPlotProps {
  devices: WatchedDevice[];
  windowSize: WindowSize;           // Changed from windowSeconds: number
  yAxisState: YAxisState;           // NEW
  onYAxisChange: (state: YAxisState) => void;  // NEW
}
```

---

### 12. Removed Components

| Component | Action |
|-----------|--------|
| `WatchToggle.tsx` | Delete file |
| `WatchStatus.tsx` | Delete file |
| `SummaryBar.tsx` | Delete file (integrated into DeviceTable) |
| Watch column in `DeviceTable.tsx` | Remove code |
| STOP button | Remove from footer |
| WATCH button | Remove from footer |

---

### 13. Export Changes

```typescript
// In components/NetworkScan/index.ts

// REMOVE
export { WatchToggle, type WatchToggleProps } from './WatchToggle';
export { WatchStatus, type WatchStatusProps } from './WatchStatus';
export { WatchViewPopup, type WatchViewPopupProps } from './WatchViewPopup';
export { SummaryBar, type SummaryBarProps } from './SummaryBar';

// ADD
export { LivePingPopup, type LivePingPopupProps } from './LivePingPopup';

// KEEP (updated)
export { DeviceTable, type DeviceTableProps, type DeviceResult, type DeviceStatus } from './DeviceTable';
export { PingLatencyPlot, type PingLatencyPlotProps } from './PingLatencyPlot';
export { PingStatsTable, type PingStatsTableProps } from './PingStatsTable';
export { ProgressBar } from './ProgressBar';
export { WarningBanner } from './WarningBanner';
export * from './types';
```

---

### 14. File Changes Summary

| File | Change Type |
|------|-------------|
| `pages/NetworkScan/index.tsx` | Major refactor |
| `components/NetworkScan/DeviceTable.tsx` | Remove watch column, add summary footer |
| `components/NetworkScan/WatchViewPopup.tsx` | Rename to LivePingPopup.tsx, major rewrite |
| `components/NetworkScan/PingLatencyPlot.tsx` | Add Y-axis controls, update props |
| `components/NetworkScan/PingStatsTable.tsx` | Add checkbox column, update props |
| `components/NetworkScan/types.ts` | Add new types |
| `components/NetworkScan/index.ts` | Update exports |
| `components/NetworkScan/WatchToggle.tsx` | Delete |
| `components/NetworkScan/WatchStatus.tsx` | Delete |
| `components/NetworkScan/SummaryBar.tsx` | Delete |
| `hooks/usePingWatcher.ts` | Add ping rate, window size, Y-axis state |

---

### 15. Test Specifications

#### 15.1 Test IDs
```
data-testid specifications:
- scan-mode-known
- scan-mode-wide
- live-ping-button
- cancel-scan-button
- ping-rate-selector
- ping-rate-500
- ping-rate-1000
- ping-rate-2000
- ping-rate-5000
- window-size-selector
- window-size-30
- window-size-60
- window-size-120
- window-size-300
- y-axis-increase
- y-axis-decrease
- y-axis-auto
- device-checkbox-{ip}
- device-table-summary
- live-ping-popup
```

#### 15.2 Test Cases

**Scan Mode Toggle:**
- Click WIDE: Range label shows "10.42.0.1-255"
- Click KNOWN: Device count shows "16 devices"
- Toggle disabled during active scan
- Wide scan can be cancelled

**Live Ping Popup:**
- Opens when LIVE PING clicked
- Shows all online devices
- Checkbox toggles watching
- Closes on CLOSE button
- Closes on backdrop click
- Closes on Escape key
- Focus returns to LIVE PING button after close

**Ping Rate:**
- Default is 2s (2000ms)
- Changing rate restarts ping interval
- Rate persists across popup close/open

**Y-Axis Controls:**
- [+] increases scale to next step
- [-] decreases scale to previous step
- [-] disabled at minimum (10ms)
- [AUTO] enables auto-scale
- Manual +/- disables AUTO mode
- AUTO button shows active state when enabled

**Window Size:**
- Default is 1m (60s)
- Changing size updates chart immediately
- All 4 options work correctly

**Wide Scan:**
- Scans IPs in range
- Progress updates during scan
- Discovered devices appear in table
- Non-responding IPs not added
- Can be cancelled mid-scan

---

### 16. Acceptance Criteria

#### Network Scan Page
- [ ] Watch column removed from DeviceTable
- [ ] Summary row shows online/offline counts at table bottom
- [ ] Separate SummaryBar component removed
- [ ] Scan mode toggle (KNOWN/WIDE) in footer
- [ ] KNOWN shows "16 devices" label
- [ ] WIDE shows "10.42.0.1-255" label
- [ ] WIDE scan sweeps IP range and shows discovered devices
- [ ] SCAN ALL changes to CANCEL during active scan
- [ ] Escape key cancels active scan
- [ ] Footer has only: scan mode toggle, RE-POLL, LIVE PING, SCAN ALL/CANCEL
- [ ] STOP and WATCH buttons removed

#### Live Ping Popup
- [ ] Component renamed to LivePingPopup
- [ ] Title shows "LIVE PING MONITOR"
- [ ] CLOSE button in header (top right)
- [ ] Ping rate selector (0.5s, 1s, 2s, 5s) with 2s default
- [ ] Window size selector (30s, 1m, 2m, 5m) with 1m default
- [ ] Y-axis [+] button increases scale
- [ ] Y-axis [-] button decreases scale (min 10ms)
- [ ] Y-axis [AUTO] button enables auto-scaling
- [ ] AUTO button shows active state when enabled
- [ ] Stats table has checkbox column for all online devices
- [ ] Checking device starts pinging it
- [ ] Unchecking device stops pinging, shows "--" for stats
- [ ] Chart only shows lines for checked devices
- [ ] Maximum 10 devices can be watched
- [ ] CLEAR HISTORY button in footer

#### General
- [ ] All existing ping monitoring functionality preserved
- [ ] Warning banner still shows on latency spikes
- [ ] Settings persist across popup close/open
- [ ] No console errors during normal operation
- [ ] Touch-friendly button sizes (min 44px tap targets)
- [ ] Keyboard navigation works for all controls

---

### 17. Implementation Order

1. **Phase 1: Type Definitions**
   - Add new types to types.ts
   - Update ScanState type

2. **Phase 2: Page Simplification**
   - Remove watch column from DeviceTable
   - Add summary footer row to DeviceTable
   - Remove SummaryBar usage
   - Remove watch-related state and functions
   - Simplify footer buttons
   - Rename button to LIVE PING

3. **Phase 3: Scan Mode**
   - Add scan mode toggle UI
   - Implement wide scan logic
   - Add CANCEL button during scan
   - Update progress display

4. **Phase 4: Hook Updates**
   - Add pingRate, windowSize, yAxisState to usePingWatcher
   - Update history buffer to 5 minutes
   - Add interval restart logic for rate changes
   - Rename functions (openWatchView → openLivePing, etc.)

5. **Phase 5: Popup Refactor**
   - Rename WatchViewPopup to LivePingPopup
   - Move CLOSE to header
   - Add ping rate selector
   - Add window size selector
   - Update props interface

6. **Phase 6: Chart Controls**
   - Update PingLatencyPlot props
   - Add Y-axis +/- buttons
   - Add AUTO button
   - Implement fixed scale mode

7. **Phase 7: Device Management**
   - Update PingStatsTable props
   - Add checkbox column to stats table
   - Show all online devices
   - Wire up toggle functionality

8. **Phase 8: Cleanup**
   - Delete WatchToggle.tsx
   - Delete WatchStatus.tsx
   - Delete SummaryBar.tsx
   - Update exports in index.ts
   - Test all functionality
