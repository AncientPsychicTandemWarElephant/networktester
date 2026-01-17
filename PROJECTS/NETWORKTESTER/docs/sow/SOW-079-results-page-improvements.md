# SOW-079: Results Page Improvements

## Overview

Improve the Test Results page with two major enhancements:
1. **On-screen keyboard** for text input on touchscreen kiosk
2. **Metrics fixes** to show accurate, meaningful data

## Problem Statement

### Text Input Issues
The Test Results page has editable text fields for:
- Asset ID (e.g., "ROBOT-001")
- Device Type (e.g., "Argus Gen3")
- Notes (free-form text)

On the touchscreen kiosk, tapping these fields focuses them but provides no way to enter text. Users need an on-screen keyboard to input data.

### Metrics Issues
The current metrics cards show incorrect or misleading data:

| Metric | Problem |
|--------|---------|
| **Aggregate** | Sums ALL segment×channel entries (e.g., 28 segments × 4 channels × 100 Mbps = 11,200 Mbps - nonsense) |
| **Duration** | Shows "10s" for hour-long tests - **NOT** the planned duration but a hardcoded fallback (see root cause below) |
| **Packet Loss** | Hardcoded to `0` in backend - not real data |
| **Peak** | Works correctly |

### Duration Bug - Root Cause Analysis

The "10s" duration is **NOT** the planned test duration. It's a hardcoded fallback caused by a field name mismatch:

**Where Load Test Saves Config** (`load_test.py:1811-1823`):
```python
config={
    "traffic_type": body.traffic_type,
    "duration_seconds": body.duration_seconds,  # <-- Uses "duration_seconds"
    ...
}
```

**Where Results Are Loaded** (`results_storage.py:543-544`):
```python
config = TestConfig(
    test_duration_seconds=config_dict.get("test_duration_seconds", 10),  # <-- Looks for "test_duration_seconds", defaults to 10
    ...
)
```

**Result:** Load test config has `duration_seconds`, but the loader looks for `test_duration_seconds` (not found), so it falls back to the hardcoded default of `10`.

**Why the user saw a 1+ hour test with 10s duration:**
- The test actually ran for over an hour (calculated from `started_at` → `completed_at`)
- The "Duration" metric showed `10s` because of the hardcoded fallback
- The planned duration (from timeline events) was never stored in a field the loader understands

## Solution

### Part A: On-Screen Keyboard
Implement a touch-friendly on-screen keyboard component that:
1. Appears when a text input is focused
2. Supports alphanumeric input, common symbols, and backspace
3. Has large touch targets suitable for finger input
4. Can be dismissed by tapping outside or pressing a done button

### Part B: Metrics Cleanup
Fix the metrics cards to show accurate, useful data:
1. Remove "Aggregate" metric (broken calculation)
2. Remove "Packet Loss" metric (fake data)
3. Fix Duration to show BOTH planned AND actual duration
4. Add Min/Max/Avg Throughput metrics

### Part C: Planned vs Actual Duration
Show both durations to help users understand:
- **Planned Duration**: What the test was configured to run for (useful for understanding if test was ended early)
- **Actual Duration**: How long the test actually ran (calculated from timestamps)

---

# PART A: ON-SCREEN KEYBOARD

## Design Specification

### Keyboard Layout

**Standard Layout (QWERTY):**
```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │  Currently editing: Asset ID                                            ✕   │   │
│  │  ┌─────────────────────────────────────────────────────────────────────┐    │   │
│  │  │ ROBOT-001█                                                          │    │   │
│  │  └─────────────────────────────────────────────────────────────────────┘    │   │
│  ├─────────────────────────────────────────────────────────────────────────────┤   │
│  │                                                                             │   │
│  │   [ 1 ][ 2 ][ 3 ][ 4 ][ 5 ][ 6 ][ 7 ][ 8 ][ 9 ][ 0 ][ - ][ ⌫ Backspace ]   │   │
│  │                                                                             │   │
│  │   [ Q ][ W ][ E ][ R ][ T ][ Y ][ U ][ I ][ O ][ P ][  Clear  ]            │   │
│  │                                                                             │   │
│  │    [ A ][ S ][ D ][ F ][ G ][ H ][ J ][ K ][ L ][ . ][ @ ]                 │   │
│  │                                                                             │   │
│  │   [ ⇧ ][ Z ][ X ][ C ][ V ][ B ][ N ][ M ][ _ ][ / ][   Done   ]          │   │
│  │                                                                             │   │
│  │                    [         Space Bar          ]                           │   │
│  │                                                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Key Sizes

| Key Type | Width | Height |
|----------|-------|--------|
| Letter/Number | 50px | 50px |
| Backspace | 100px | 50px |
| Space | 200px | 50px |
| Shift | 70px | 50px |
| Done | 90px | 50px |
| Clear | 70px | 50px |

### Colors

| Element | Color |
|---------|-------|
| Key background | `bg-gray-700` |
| Key hover | `bg-gray-600` |
| Key active/press | `bg-gray-500` |
| Special key (Shift, Done) | `bg-blue-600` |
| Backspace | `bg-red-600/50` |
| Clear | `bg-yellow-600/50` |
| Keyboard background | `bg-gray-900` |
| Border | `border-gray-600` |

## Keyboard Requirements (Part A)

### REQ-A1: OnScreenKeyboard Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/common/OnScreenKeyboard.tsx`

```typescript
export interface OnScreenKeyboardProps {
  initialValue?: string;           // Starting value for the input
  onDone: (value: string) => void; // Called when user taps "Done" - returns final value
  onCancel: () => void;            // Called when user taps backdrop or "Cancel"
  label?: string;                  // "Asset ID", "Device Type", etc.
  placeholder?: string;
  maxLength?: number;
  variant?: 'full' | 'compact';    // Full QWERTY or compact grid
}

export function OnScreenKeyboard({
  initialValue = '',
  onDone,
  onCancel,
  label,
  placeholder,
  maxLength = 100,
  variant = 'full',
}: OnScreenKeyboardProps) {
  // Internal state manages the current value during typing
  const [currentValue, setCurrentValue] = useState(initialValue);
  // ...
}
```

### REQ-A2: Keyboard State Management

```typescript
const [isShift, setIsShift] = useState(false);
// currentValue is initialized from initialValue in the component signature

// Key press handler
const handleKeyPress = (key: string) => {
  if (key === 'BACKSPACE') {
    setCurrentValue(prev => prev.slice(0, -1));
  } else if (key === 'SPACE') {
    setCurrentValue(prev => prev + ' ');
  } else if (key === 'SHIFT') {
    setIsShift(prev => !prev);
  } else if (key === 'CLEAR') {
    setCurrentValue('');
  } else if (key === 'DONE') {
    onDone(currentValue);  // Return final value to parent
  } else {
    const char = isShift ? key.toUpperCase() : key.toLowerCase();
    if (currentValue.length < maxLength) {
      setCurrentValue(prev => prev + char);
    }
    // Auto-disable shift after one character (like mobile keyboards)
    if (isShift) setIsShift(false);
  }
};
```

### REQ-A3: Keyboard Layout Definition

```typescript
const KEYBOARD_ROWS = [
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', 'BACKSPACE'],
  ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'CLEAR'],
  ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', '.', '@'],
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '_', '/', 'DONE'],
  ['SPACE'],
];

const KEY_WIDTHS: Record<string, string> = {
  'BACKSPACE': 'w-[100px]',
  'SPACE': 'w-[200px]',
  'SHIFT': 'w-[70px]',
  'DONE': 'w-[90px]',
  'CLEAR': 'w-[70px]',
  'DEFAULT': 'w-[50px]',
};
```

### REQ-A4: Modal Overlay

The keyboard appears as a modal overlay:
- Dark semi-transparent backdrop (`bg-black/70`)
- Keyboard centered or bottom-anchored
- Click outside (on backdrop) dismisses keyboard
- ESC key dismisses keyboard (for development/testing)

```typescript
return (
  <div
    className="fixed inset-0 z-50 flex items-end justify-center bg-black/70"
    onClick={onCancel}  // Cancel on backdrop click (discards changes)
  >
    <div
      className="bg-gray-900 border-t border-gray-600 p-4 w-full max-w-3xl"
      onClick={e => e.stopPropagation()}  // Prevent close when clicking keyboard
    >
      {/* Keyboard content */}
    </div>
  </div>
);
```

### REQ-A5: Input Preview

Show the current input value at the top of the keyboard:

```typescript
<div className="mb-4">
  <label className="text-sm text-gray-400 mb-1 block">
    {label || 'Enter text'}
  </label>
  <div className="bg-gray-800 border border-gray-600 rounded-lg px-4 py-3 text-lg font-mono">
    {currentValue || <span className="text-gray-500">{placeholder}</span>}
    <span className="animate-pulse">█</span>  {/* Cursor */}
  </div>
</div>
```

### REQ-A6: Integration with HeaderInfo Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx`

Add keyboard trigger to editable fields:

```typescript
const [keyboardField, setKeyboardField] = useState<'asset_id' | 'device_type' | 'notes' | null>(null);

// For each editable field, open keyboard on focus
<input
  type="text"
  value={assetId || ''}
  onFocus={() => setKeyboardField('asset_id')}
  readOnly  // Prevent native keyboard on mobile
  placeholder="Tap to enter..."
  className="..."
/>

{/* Render keyboard when field is active */}
{keyboardField === 'asset_id' && (
  <OnScreenKeyboard
    initialValue={assetId || ''}
    onDone={(val) => {
      onAssetUpdate?.('asset_id', val);
      setKeyboardField(null);
    }}
    onCancel={() => setKeyboardField(null)}
    label="Asset ID"
    placeholder="e.g., ROBOT-001"
    maxLength={50}
  />
)}
```

### REQ-A7: Touch Feedback

Keys should provide immediate visual feedback:

```typescript
const [pressedKey, setPressedKey] = useState<string | null>(null);

<button
  onTouchStart={() => setPressedKey(key)}
  onTouchEnd={() => setPressedKey(null)}
  onMouseDown={() => setPressedKey(key)}
  onMouseUp={() => setPressedKey(null)}
  className={`
    ${KEY_WIDTHS[key] || KEY_WIDTHS.DEFAULT}
    h-[50px] rounded-lg font-bold transition-all
    ${pressedKey === key ? 'scale-95 brightness-75' : ''}
    ${getKeyColor(key)}
  `}
>
  {getKeyLabel(key)}
</button>
```

### REQ-A8: Special Key Styling

```typescript
const getKeyColor = (key: string): string => {
  switch (key) {
    case 'DONE':
      return 'bg-blue-600 hover:bg-blue-500 text-white';
    case 'BACKSPACE':
      return 'bg-red-600/50 hover:bg-red-600 text-white';
    case 'CLEAR':
      return 'bg-yellow-600/50 hover:bg-yellow-600 text-white';
    case 'SHIFT':
      return isShift
        ? 'bg-blue-500 text-white'  // Active state
        : 'bg-gray-600 hover:bg-gray-500 text-white';
    case 'SPACE':
      return 'bg-gray-700 hover:bg-gray-600 text-gray-400';
    default:
      return 'bg-gray-700 hover:bg-gray-600 text-white';
  }
};

const getKeyLabel = (key: string): string => {
  switch (key) {
    case 'BACKSPACE': return '⌫';
    case 'SPACE': return 'Space';
    case 'SHIFT': return '⇧';
    case 'DONE': return 'Done';
    case 'CLEAR': return 'Clear';
    default: return isShift ? key.toUpperCase() : key.toLowerCase();
  }
};
```

### REQ-A9: Notes Field - Multiline Support

For the Notes field, support multiline input:
- Add ENTER key to keyboard layout
- Display textarea instead of single-line input in preview
- Allow scrolling in preview area

```typescript
// Additional key for notes keyboard
const NOTES_KEYBOARD_ROWS = [
  ...KEYBOARD_ROWS.slice(0, -1),
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'ENTER', 'DONE'],
  ['SPACE'],
];
```

### REQ-A10: Test IDs (Keyboard)

| Element | Test ID |
|---------|---------|
| Keyboard overlay | `onscreen-keyboard` |
| Input preview | `keyboard-input-preview` |
| Done button | `keyboard-done-btn` |
| Clear button | `keyboard-clear-btn` |
| Backspace button | `keyboard-backspace-btn` |
| Shift button | `keyboard-shift-btn` |
| Individual keys | `keyboard-key-{key}` |

### REQ-A11: Export OnScreenKeyboard

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/common/index.ts`

Export the OnScreenKeyboard component for use in other components:

```typescript
export { OnScreenKeyboard } from './OnScreenKeyboard';
export type { OnScreenKeyboardProps } from './OnScreenKeyboard';
```

This enables importing with:
```typescript
import { OnScreenKeyboard } from '../common';
```

---

# PART B: METRICS FIXES

## Current State Analysis

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

### Broken Metrics

```typescript
// Line 259 - BROKEN: Sums ALL segment×channel entries
const aggregateMbps = portResults.reduce((sum, p) => sum + (p.throughput_mbps || 0), 0);

// Line 177 - BROKEN: Uses config duration, not actual
const duration = testData?.config?.test_duration_seconds || legacyState?.duration || 0;

// Line 261-263 - FAKE: Backend hardcodes packet_loss to 0
const avgPacketLoss = portResults.length > 0
  ? portResults.reduce((sum, p) => sum + (p.packet_loss_percent || 0), 0) / portResults.length
  : 0;
```

### Backend Evidence

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/load_test.py`

```python
# Line 513 - Hardcoded to 0
"packet_loss_percent": 0,
```

## Metrics Requirements

### REQ-M1: Remove Aggregate Metric

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/MetricsCards.tsx`

Remove the "Aggregate" card entirely. It shows a nonsensical sum of all throughput values across all segments and channels.

**Before:**
```typescript
{
  label: 'Aggregate',
  value: aggregateMbps.toFixed(1),
  unit: 'Mbps',
},
```

**After:** Delete this card.

### REQ-M2: Remove Packet Loss Metric

Remove the "Packet Loss" card. The data is hardcoded to 0 in the backend and not actually measured.

**Before:**
```typescript
{
  label: 'Packet Loss',
  value: packetLossPercent.toFixed(3),
  unit: '%',
},
```

**After:** Delete this card.

### REQ-M3: Fix Duration - Show Both Planned and Actual

#### Backend Fix: Store Planned Duration Correctly

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/services/results_storage.py`

Fix `_row_to_test_result` to check both field names:

```python
# Line 544 - Check both field names for planned duration
planned_duration = (
    config_dict.get("test_duration_seconds") or  # Production test format
    config_dict.get("duration_seconds") or        # Load test format
    None                                           # Unknown/not set
)
```

Also calculate total planned duration from timeline events if available:

```python
# For event-chunked tests, sum segment durations from events
events = config_dict.get("events", [])
if events:
    # Calculate from timeline: last event end time
    max_time = max(
        (e.get("time", 0) + e.get("duration", 0) for e in events),
        default=0
    )
    if max_time > 0:
        planned_duration = max_time
```

#### Backend Fix: Return Raw Config JSON

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/services/results_storage.py`

Update `TestResult.to_dict()` to also return the raw config:

```python
def to_dict(self) -> dict[str, Any]:
    result = {
        ...
        "config": self.config.to_dict(),
        "config_raw": self._raw_config,  # NEW: Include raw config for frontend flexibility
        ...
    }
```

#### Frontend: Calculate and Display Both Durations

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
// Calculate ACTUAL duration from timestamps
const actualDuration = (() => {
  if (testData?.started_at && testData?.completed_at) {
    const start = new Date(testData.started_at).getTime();
    const end = new Date(testData.completed_at).getTime();
    return Math.round((end - start) / 1000);
  }
  return legacyState?.duration || 0;
})();

// Get PLANNED duration from config (check both field names)
const plannedDuration = (() => {
  const raw = testData?.config_raw || testData?.config;
  if (!raw) return null;

  // For load tests with events, calculate from timeline
  if (raw.events?.length > 0) {
    return Math.max(
      ...raw.events.map((e: any) => (e.time || 0) + (e.duration || 0))
    );
  }

  // Otherwise use duration field
  return raw.duration_seconds || raw.test_duration_seconds || null;
})();
```

### REQ-M4: Add Min/Max/Avg Throughput Metrics

Replace removed metrics with meaningful throughput statistics:

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
// Calculate throughput statistics from port_results
const throughputValues = portResults
  .map(p => p.throughput_mbps || 0)
  .filter(v => v > 0);  // Exclude zeros

const minThroughput = throughputValues.length > 0
  ? Math.min(...throughputValues)
  : 0;

const maxThroughput = throughputValues.length > 0
  ? Math.max(...throughputValues)
  : 0;

const avgThroughput = throughputValues.length > 0
  ? throughputValues.reduce((a, b) => a + b, 0) / throughputValues.length
  : 0;
```

### REQ-M5: Update MetricsCards Props

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/MetricsCards.tsx`

```typescript
interface MetricsCardsProps {
  testType: 'load' | 'interference';
  // REMOVED: aggregateMbps
  // REMOVED: packetLossPercent
  minMbps?: number;      // NEW
  maxMbps?: number;      // NEW (was peakMbps)
  avgMbps?: number;      // NEW
  duration?: number;
  // Interference test metrics
  headroomPercent?: number;
  breakingPoint?: number;
  feedbackCount?: number;
}
```

### REQ-M6: New Metrics Card Layout

**Load Test Metrics:**
```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────────┐  │
│  │     MIN      │  │     AVG      │  │     MAX      │  │         DURATION           │  │
│  │   125.3      │  │   342.7      │  │   512.4      │  │  Planned: 2h 00m           │  │
│  │    Mbps      │  │    Mbps      │  │    Mbps      │  │  Actual:  1h 23m           │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └────────────────────────────┘  │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

When test ended early (user stopped or test completed before planned):
- Shows both Planned and Actual on separate lines
- Planned shows in gray-400, Actual shows in white (primary)
- If Actual < Planned, consider showing indicator (e.g., "Ended early")

When test ran to completion (Actual ≥ Planned):
- Can show just Actual duration
- Or show both with "Complete" indicator

**Interference Test Metrics:**
```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────────┐  │
│  │   HEADROOM   │  │   BREAKING   │  │   FEEDBACK   │  │         DURATION           │  │
│  │     65%      │  │     75%      │  │      12      │  │  Planned: 1h 00m           │  │
│  │              │  │    point     │  │    events    │  │  Actual:  0h 30m           │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └────────────────────────────┘  │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### REQ-M7: Duration Format for Long Tests

Update duration formatting to handle hours:

```typescript
const formatDuration = (seconds: number): string => {
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hours > 0) {
    return `${hours}h ${mins}m`;
  } else if (mins > 0) {
    return `${mins}m ${secs}s`;
  } else {
    return `${secs}s`;
  }
};
```

---

# PART D: CHANNEL ACTIVITY CHART FIX

## Problem

The Channel Activity Chart on the Results page shows **empty** when viewing saved results from the database. The chart works during live tests (legacy mode) but not when viewing historical results.

### Root Cause

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

At line 287:
```typescript
// BUG: channelActivity is ALWAYS empty for database-loaded results
const channelActivity = isLegacyMode && legacyState ? legacyState.channelActivity : [];
```

The `metrics_history` data exists but is **not converted** to the format the chart expects.

### Data Format Mismatch

**Stored format** (`metrics_history` / segments array):
```typescript
// Segments with channels inside
[
  {
    index: 0,
    event_name: "Event 1",
    start_time: 0,
    end_time: 30,
    state: "populated",
    channels: [
      { port: "port1", throughputMbps: 450, status: "healthy" },
      { port: "port2", throughputMbps: 380, status: "healthy" },
    ],
  },
  {
    index: 1,
    event_name: "Event 2",
    start_time: 30,
    end_time: 60,
    channels: [
      { port: "port1", throughputMbps: 520, status: "healthy" },
      { port: "port2", throughputMbps: 410, status: "healthy" },
    ],
  },
]
```

**Expected format** (`ChannelActivityData[]`):
```typescript
// Channels with segments inside
[
  {
    channel: "CH 1",
    segments: [
      { startTime: 0, endTime: 30, level: 450 },
      { startTime: 30, endTime: 60, level: 520 },
    ],
    summaryValue: "Max: 520 Mbps",
  },
  {
    channel: "CH 2",
    segments: [
      { startTime: 0, endTime: 30, level: 380 },
      { startTime: 30, endTime: 60, level: 410 },
    ],
    summaryValue: "Max: 410 Mbps",
  },
]
```

## Solution

### REQ-D1: Convert metrics_history to ChannelActivityData

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

Add conversion function:

```typescript
// Convert port name to channel: "port1" -> "CH 1", "port2" -> "CH 2", etc.
const portToChannel = (port: string): string => {
  const match = port.match(/port(\d+)/);
  if (match) {
    return `CH ${match[1]}`;
  }
  // Handle "tether" -> "TETHER" or similar
  return port.toUpperCase();
};

// Convert metrics_history (segments array) to ChannelActivityData[]
const convertMetricsHistoryToChannelActivity = (
  metricsHistory: TestResultData['metrics_history']
): ChannelActivityData[] => {
  if (!metricsHistory || metricsHistory.length === 0) return [];

  // Group by channel
  const channelMap = new Map<string, ActivitySegment[]>();

  for (const segment of metricsHistory) {
    // Handle both "channels" (old format) and direct channel data
    const channels = (segment as any).channels || [];

    for (const ch of channels) {
      const channelName = portToChannel(ch.port || ch.channel || 'unknown');

      if (!channelMap.has(channelName)) {
        channelMap.set(channelName, []);
      }

      channelMap.get(channelName)!.push({
        startTime: (segment as any).start_time || 0,
        endTime: (segment as any).end_time || 0,
        level: ch.throughputMbps || ch.level || 0,
      });
    }
  }

  // Convert to ChannelActivityData[]
  const result: ChannelActivityData[] = [];

  // Sort channel names naturally: CH 1, CH 2, ... CH 10
  const sortedChannels = Array.from(channelMap.keys()).sort((a, b) => {
    const numA = parseInt(a.replace(/\D/g, '')) || 0;
    const numB = parseInt(b.replace(/\D/g, '')) || 0;
    return numA - numB;
  });

  for (const channel of sortedChannels) {
    const segments = channelMap.get(channel)!;
    const maxThroughput = Math.max(...segments.map((s) => s.level), 0);

    result.push({
      channel,
      segments,
      summaryValue: maxThroughput > 0 ? `Max: ${maxThroughput.toFixed(0)} Mbps` : 'Inactive',
    });
  }

  return result;
};
```

### REQ-D2: Use Conversion for Database Results

Replace line 287:

**Before:**
```typescript
const channelActivity = isLegacyMode && legacyState ? legacyState.channelActivity : [];
```

**After:**
```typescript
const channelActivity = isLegacyMode && legacyState
  ? legacyState.channelActivity
  : convertMetricsHistoryToChannelActivity(testData?.metrics_history);
```

### REQ-D3: Handle Edge Cases

The conversion should handle:

| Scenario | Handling |
|----------|----------|
| Empty metrics_history | Return `[]` |
| Segment with no channels | Skip segment |
| Channel with 0 throughput | Include with level=0 |
| Missing start_time/end_time | Default to 0 |
| Unknown port format | Use raw port name as channel |

---

# PART E: THROUGHPUT PLOT X-AXIS FIX

## Problem

The Throughput Over Time plot shows "0:00" on the x-axis for all data points when viewing saved results. The time axis is not populated correctly.

### Root Cause

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/ThroughputPlot.tsx`

At line 59:
```typescript
time: sample.timestamp_ms / 1000, // Convert to seconds
```

But `timestamp_ms` doesn't exist in stored data - it uses `start_time` and `end_time` instead.

### Data Format Mismatch

**ThroughputPlot expects** (`MetricsSample`):
```typescript
{
  timestamp_ms: number,              // Milliseconds - DOESN'T EXIST!
  channels: Record<string, {         // Object keyed by channel name
    throughput_mbps: number,         // snake_case
  }>,
  aggregate: {
    throughput_mbps: number,
  },
}
```

**Stored format** (segments array):
```typescript
{
  start_time: 0,                     // Seconds, not milliseconds
  end_time: 30,                      // Seconds
  channels: [                        // ARRAY, not Record!
    { port: "port1", throughputMbps: 450 },  // camelCase, "port" not channel name
  ],
  aggregate: {
    throughput_mbps: 450,            // This one matches
  },
}
```

## Solution

### REQ-E1: Convert Segments to MetricsSample Format

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

Add conversion function:

```typescript
// Convert stored segments to ThroughputPlot's MetricsSample format
const convertSegmentsToMetricsSamples = (
  segments: TestResultData['metrics_history']
): MetricsSample[] => {
  if (!segments || segments.length === 0) return [];

  const samples: MetricsSample[] = [];

  for (const segment of segments) {
    const seg = segment as any;

    // Skip non-populated segments
    if (seg.state !== 'populated') continue;

    // Convert array of channels to Record<string, {...}>
    const channelsRecord: Record<string, { throughput_mbps: number }> = {};

    const channelsArray = seg.channels || [];
    for (const ch of channelsArray) {
      const channelName = portToChannel(ch.port || ch.channel || 'unknown');
      channelsRecord[channelName] = {
        throughput_mbps: ch.throughputMbps || ch.throughput_mbps || 0,
      };
    }

    // Create sample at segment midpoint (or start_time for simpler display)
    samples.push({
      timestamp_ms: (seg.start_time || 0) * 1000,  // Convert seconds to ms
      channels: channelsRecord,
      aggregate: seg.aggregate || { throughput_mbps: 0 },
    });

    // Optionally add end point for step-like visualization
    samples.push({
      timestamp_ms: (seg.end_time || 0) * 1000,
      channels: channelsRecord,
      aggregate: seg.aggregate || { throughput_mbps: 0 },
    });
  }

  // Sort by timestamp
  return samples.sort((a, b) => a.timestamp_ms - b.timestamp_ms);
};
```

### REQ-E2: Use Converted Data for ThroughputPlot

Replace line 379:

**Before:**
```typescript
<ThroughputPlot data={testData.metrics_history} channels={channels} />
```

**After:**
```typescript
<ThroughputPlot
  data={convertSegmentsToMetricsSamples(testData.metrics_history)}
  channels={channels}
/>
```

### REQ-E3: X-Axis Time Display

The x-axis should show correct time labels:
- For short tests (<2 min): Show `M:SS` format (0:30, 1:00, 1:30)
- For medium tests (2-10 min): Show `M:SS` with minute intervals
- For long tests (>10 min): Show `H:MM` format

This is already handled by the `tickFormatter` in ThroughputPlot.tsx:83, but needs the correct `time` values to work.

### REQ-E4: Handle Segment Gaps

If there are gaps between segments (e.g., segment 1 ends at 30s, segment 2 starts at 60s), the plot should:
- Show the gap visually (line drops to 0 or discontinuity)
- Or interpolate gracefully

---

# PART F: REPLACE PORT DETAILS TABLE WITH SEGMENT RESULTS

## Problem

The current Port Details Table shows **one row per segment×channel combination**. A test with 28 segments and 4 channels produces **112 rows** - too long and not useful. Users can't see which events had issues or understand the test flow.

## Solution

Replace the flat Port Details Table with a **nested Segment Results view** that groups channels under their parent event/segment.

### Design Mockup

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ SEGMENT RESULTS                                                                         │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│ 1. Baseline                                    0:00 → 0:30         ✓ PASS  (4/4)       │
│    ├─ CH 1  Bulk TCP       485.2 Mbps   ✓                                              │
│    ├─ CH 2  Bulk TCP       478.5 Mbps   ✓                                              │
│    ├─ CH 3  Bulk TCP       456.1 Mbps   ✓                                              │
│    └─ CH 4  Bulk TCP       420.8 Mbps   ✓                                              │
│                                         ─────────────                                   │
│                                         1,840.6 Mbps                                    │
│                                                                                         │
│ 2. Video + Lidar                               0:30 → 1:30         ✓ PASS  (4/4)       │
│    ├─ CH 1  Bulk TCP       445.0 Mbps   ✓                                              │
│    ├─ CH 2  Video 4K       118.5 Mbps   ✓                                              │
│    ├─ CH 3  Lidar MID360    24.8 Mbps   ✓                                              │
│    └─ CH 4  Bulk TCP       398.2 Mbps   ✓                                              │
│                                         ─────────────                                   │
│                                           986.5 Mbps                                    │
│                                                                                         │
│ 3. Stress Test                                 1:30 → 2:30         ⚠ PARTIAL (3/4)     │
│    ├─ CH 1  Bulk TCP       512.4 Mbps   ✓                                              │
│    ├─ CH 2  Video 4K       115.2 Mbps   ✓                                              │
│    ├─ CH 3  Lidar MID360    23.1 Mbps   ✓                                              │
│    └─ CH 4  Bulk TCP        85.0 Mbps   ✗  Below threshold (expected ≥400)             │
│                                         ─────────────                                   │
│                                           735.7 Mbps                                    │
│                                                                                         │
│ 4. Recovery                                    2:30 → 3:00         ✗ FAIL  (1/4)       │
│    ├─ CH 1  Bulk TCP       490.1 Mbps   ✓                                              │
│    ├─ CH 2  Video 4K         0.0 Mbps   ✗  Connection timeout                          │
│    ├─ CH 3  Lidar MID360     0.0 Mbps   ✗  Connection timeout                          │
│    └─ CH 4  Bulk TCP         0.0 Mbps   ✗  Connection timeout                          │
│                                         ─────────────                                   │
│                                           490.1 Mbps                                    │
│                                                                                         │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ SUMMARY                                                                                 │
│ 4 segments  •  3:00 total  •  11/16 channels passed (69%)  •  Avg: 1,013 Mbps          │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### REQ-F1: SegmentResultsPanel Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx`

```typescript
interface ChannelResult {
  channel: string;           // "CH 1", "CH 2", etc.
  trafficType: string;       // "Bulk TCP", "Video 4K", "Lidar MID360"
  throughputMbps: number;
  status: 'pass' | 'fail';
  failureReason?: string;    // "Connection timeout", "Below threshold", etc.
}

interface SegmentResult {
  index: number;
  eventName: string;
  startTime: number;         // seconds
  endTime: number;           // seconds
  channels: ChannelResult[];
  aggregateMbps: number;
  passCount: number;
  failCount: number;
}

interface SegmentResultsPanelProps {
  segments: SegmentResult[];
  totalDuration: number;
}
```

### REQ-F2: Segment Header Row

Each segment displays:
- **Index**: 1, 2, 3, ...
- **Event name**: From timeline config
- **Time range**: `0:00 → 0:30` format
- **Status badge**:
  - `✓ PASS (4/4)` - green, all channels passed
  - `⚠ PARTIAL (3/4)` - yellow, some channels failed
  - `✗ FAIL (1/4)` - red, majority failed or all failed

```typescript
const getSegmentStatus = (passCount: number, failCount: number) => {
  const total = passCount + failCount;
  if (failCount === 0) return { label: 'PASS', color: 'green', icon: '✓' };
  if (passCount === 0) return { label: 'FAIL', color: 'red', icon: '✗' };
  return { label: 'PARTIAL', color: 'yellow', icon: '⚠' };
};
```

### REQ-F3: Nested Channel Rows

Channels displayed with tree connectors:
- `├─` for all but last channel
- `└─` for last channel

Each channel row shows:
- Channel name (CH 1, CH 2, etc.)
- Traffic type
- Throughput (right-aligned, monospace)
- Status icon (✓ or ✗)
- Failure reason (if failed, in red/muted text)

```typescript
const TreeConnector = ({ isLast }: { isLast: boolean }) => (
  <span className="text-gray-600 font-mono mr-2">
    {isLast ? '└─' : '├─'}
  </span>
);
```

### REQ-F4: Segment Subtotal

After channel rows, show segment aggregate:
```
                                      ─────────────
                                      1,840.6 Mbps
```

### REQ-F5: Summary Footer

Bottom of panel shows:
- Total segment count
- Total duration
- Overall pass rate: `11/16 channels passed (69%)`
- Average throughput across all segments

### REQ-F6: Convert metrics_history to SegmentResult[]

```typescript
const convertToSegmentResults = (
  metricsHistory: TestResultData['metrics_history']
): SegmentResult[] => {
  if (!metricsHistory) return [];

  return metricsHistory
    .filter((seg: any) => seg.state === 'populated' || seg.state === 'failed')
    .map((seg: any, idx: number) => {
      const channels = (seg.channels || []).map((ch: any) => ({
        channel: portToChannel(ch.port || 'unknown'),
        trafficType: ch.trafficType || ch.traffic_type || 'Bulk TCP',
        throughputMbps: ch.throughputMbps || ch.throughput_mbps || 0,
        status: ch.status === 'healthy' || ch.status === 'pass' ? 'pass' : 'fail',
        failureReason: ch.error || ch.failureReason || undefined,
      }));

      const passCount = channels.filter((c: any) => c.status === 'pass').length;
      const failCount = channels.filter((c: any) => c.status === 'fail').length;
      const aggregateMbps = channels.reduce((sum: number, c: any) => sum + c.throughputMbps, 0);

      return {
        index: idx + 1,
        eventName: seg.event_name || `Segment ${idx + 1}`,
        startTime: seg.start_time || 0,
        endTime: seg.end_time || 0,
        channels,
        aggregateMbps,
        passCount,
        failCount,
      };
    });
};
```

### REQ-F7: Replace PortDetailsTable Usage

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**Before:**
```typescript
{portResults.length > 0 && <PortDetailsTable ports={portResults} />}
```

**After:**
```typescript
{testData?.metrics_history && (
  <SegmentResultsPanel
    segments={convertToSegmentResults(testData.metrics_history)}
    totalDuration={actualDuration}
  />
)}
```

### REQ-F8: Styling

| Element | Style |
|---------|-------|
| Segment header | `text-lg font-semibold` |
| Time range | `text-gray-400 font-mono` |
| Pass badge | `bg-green-500/20 text-green-400` |
| Partial badge | `bg-yellow-500/20 text-yellow-400` |
| Fail badge | `bg-red-500/20 text-red-400` |
| Tree connector | `text-gray-600 font-mono` |
| Channel name | `font-medium w-16` |
| Traffic type | `text-gray-400 w-32` |
| Throughput | `font-mono text-right w-28` |
| Failure reason | `text-red-400 text-sm italic` |
| Subtotal line | `border-t border-gray-700` |
| Summary footer | `bg-gray-800/50 text-sm` |

### REQ-F9: Print-Friendly

The component should be print-friendly:
- No interactive elements (always expanded)
- Good contrast for black & white printing
- Reasonable page breaks between segments

### REQ-F10: Test IDs

| Element | Test ID |
|---------|---------|
| Panel container | `segment-results-panel` |
| Segment row | `segment-{index}` |
| Channel row | `segment-{index}-channel-{channel}` |
| Summary footer | `segment-results-summary` |

---

# PART G: PACKET LOSS PLOT FIX

## Problem

The Packet Loss Over Time plot shows incorrect data (all zeros) or errors when viewing saved results from the database.

### Root Cause

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/PacketLossPlot.tsx`

Same issues as ThroughputPlot:

1. **timestamp_ms doesn't exist** (Line 26):
   ```typescript
   time: sample.timestamp_ms / 1000,  // <-- timestamp_ms doesn't exist in stored data
   ```

2. **channels is array, not Record** (Line 31):
   ```typescript
   point[ch] = sample.channels?.[ch]?.loss_percent || 0;  // <-- expects Record, but stored as array
   ```

3. **loss_percent may not exist** for bulk TCP/UDP traffic types

### Data Availability by Traffic Type

| Traffic Type | Has `lossPercent`? | Notes |
|--------------|-------------------|-------|
| Bulk TCP | ❌ No | TCP is reliable, no loss measurement |
| Bulk UDP | ❌ No | Currently not measured (could be added) |
| RS485 | ✅ Yes | `lossPercent` tracked |
| Lidar | ✅ Yes | `lossPercent` tracked |
| Video 4K | ⚠️ Null | Field exists but typically `null` |

## Solution

### REQ-G1: Convert Segments to PacketLossPlot Format

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
// Convert stored segments to PacketLossPlot's expected format
const convertSegmentsToPacketLossSamples = (
  segments: TestResultData['metrics_history']
): PacketLossSample[] => {
  if (!segments || segments.length === 0) return [];

  const samples: PacketLossSample[] = [];

  for (const segment of segments) {
    const seg = segment as any;

    // Skip non-populated segments
    if (seg.state !== 'populated') continue;

    // Convert array of channels to Record<string, {...}>
    const channelsRecord: Record<string, { loss_percent: number }> = {};

    const channelsArray = seg.channels || [];
    let hasLossData = false;

    for (const ch of channelsArray) {
      const channelName = portToChannel(ch.port || ch.channel || 'unknown');
      const lossPercent = ch.lossPercent ?? ch.loss_percent ?? null;

      if (lossPercent !== null) {
        hasLossData = true;
        channelsRecord[channelName] = { loss_percent: lossPercent };
      } else {
        // No loss data for this channel (e.g., Bulk TCP)
        channelsRecord[channelName] = { loss_percent: 0 };
      }
    }

    // Only add sample if at least one channel has real loss data
    if (hasLossData) {
      samples.push({
        timestamp_ms: (seg.start_time || 0) * 1000,
        channels: channelsRecord,
      });

      // Add end point for step-like visualization
      samples.push({
        timestamp_ms: (seg.end_time || 0) * 1000,
        channels: channelsRecord,
      });
    }
  }

  return samples.sort((a, b) => a.timestamp_ms - b.timestamp_ms);
};
```

### REQ-G2: Check if Packet Loss Data Exists

Add helper function to determine if packet loss data is available:

```typescript
// Check if any segment has real packet loss data
const hasPacketLossData = (segments: TestResultData['metrics_history']): boolean => {
  if (!segments || segments.length === 0) return false;

  for (const segment of segments) {
    const seg = segment as any;
    const channelsArray = seg.channels || [];

    for (const ch of channelsArray) {
      const lossPercent = ch.lossPercent ?? ch.loss_percent ?? null;
      if (lossPercent !== null && lossPercent !== undefined) {
        return true;
      }
    }
  }

  return false;
};
```

### REQ-G3: Conditional Plot Rendering

Only show the Packet Loss plot if there's actual loss data:

**Before:**
```typescript
<PacketLossPlot data={testData.metrics_history} channels={channels} />
```

**After:**
```typescript
{hasPacketLossData(testData.metrics_history) && (
  <PacketLossPlot
    data={convertSegmentsToPacketLossSamples(testData.metrics_history)}
    channels={channels}
  />
)}
```

### REQ-G4: "No Data" State

If packet loss plot is hidden, show a placeholder message in that section:

```typescript
{!hasPacketLossData(testData.metrics_history) && (
  <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400">
    <p>Packet loss data not available for this test.</p>
    <p className="text-sm mt-2">
      Packet loss is only measured for RS485 and Lidar traffic types.
    </p>
  </div>
)}
```

---

# PART H: LATENCY PLOT FIX

## Problem

The Latency Over Time plot shows incorrect data (all zeros) or errors when viewing saved results from the database.

### Root Cause

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LatencyPlot.tsx`

Same issues as other plots:

1. **timestamp_ms doesn't exist** (Line 26):
   ```typescript
   time: sample.timestamp_ms / 1000,  // <-- timestamp_ms doesn't exist in stored data
   ```

2. **channels is array, not Record** (Line 31):
   ```typescript
   point[ch] = sample.channels?.[ch]?.latency_ms || 0;  // <-- expects Record, but stored as array
   ```

3. **latency_ms may not exist** - stored as `jitterMs` in some traffic types

### Data Availability by Traffic Type

| Traffic Type | Has Latency/Jitter? | Field Name |
|--------------|---------------------|------------|
| Bulk TCP | ❌ No | N/A |
| Bulk UDP | ❌ No | N/A |
| RS485 | ✅ Yes | `jitterMs` |
| Lidar | ❌ No | N/A |
| Video 4K | ⚠️ Null | `jitterMs: null` |

## Solution

### REQ-H1: Convert Segments to LatencyPlot Format

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
// Convert stored segments to LatencyPlot's expected format
const convertSegmentsToLatencySamples = (
  segments: TestResultData['metrics_history']
): LatencySample[] => {
  if (!segments || segments.length === 0) return [];

  const samples: LatencySample[] = [];

  for (const segment of segments) {
    const seg = segment as any;

    // Skip non-populated segments
    if (seg.state !== 'populated') continue;

    // Convert array of channels to Record<string, {...}>
    const channelsRecord: Record<string, { latency_ms: number }> = {};

    const channelsArray = seg.channels || [];
    let hasLatencyData = false;

    for (const ch of channelsArray) {
      const channelName = portToChannel(ch.port || ch.channel || 'unknown');
      // Check both latency_ms and jitterMs (backend stores as jitterMs)
      const latencyMs = ch.latency_ms ?? ch.jitterMs ?? ch.latencyMs ?? null;

      if (latencyMs !== null) {
        hasLatencyData = true;
        channelsRecord[channelName] = { latency_ms: latencyMs };
      } else {
        channelsRecord[channelName] = { latency_ms: 0 };
      }
    }

    // Only add sample if at least one channel has real latency data
    if (hasLatencyData) {
      samples.push({
        timestamp_ms: (seg.start_time || 0) * 1000,
        channels: channelsRecord,
      });

      // Add end point for step-like visualization
      samples.push({
        timestamp_ms: (seg.end_time || 0) * 1000,
        channels: channelsRecord,
      });
    }
  }

  return samples.sort((a, b) => a.timestamp_ms - b.timestamp_ms);
};
```

### REQ-H2: Check if Latency Data Exists

```typescript
// Check if any segment has real latency/jitter data
const hasLatencyData = (segments: TestResultData['metrics_history']): boolean => {
  if (!segments || segments.length === 0) return false;

  for (const segment of segments) {
    const seg = segment as any;
    const channelsArray = seg.channels || [];

    for (const ch of channelsArray) {
      const latencyMs = ch.latency_ms ?? ch.jitterMs ?? ch.latencyMs ?? null;
      if (latencyMs !== null && latencyMs !== undefined) {
        return true;
      }
    }
  }

  return false;
};
```

### REQ-H3: Conditional Plot Rendering

Only show the Latency plot if there's actual latency data:

**Before:**
```typescript
<LatencyPlot data={testData.metrics_history} channels={channels} />
```

**After:**
```typescript
{hasLatencyData(testData.metrics_history) && (
  <LatencyPlot
    data={convertSegmentsToLatencySamples(testData.metrics_history)}
    channels={channels}
  />
)}
```

### REQ-H4: "No Data" State

If latency plot is hidden, show a placeholder message:

```typescript
{!hasLatencyData(testData.metrics_history) && (
  <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400">
    <p>Latency data not available for this test.</p>
    <p className="text-sm mt-2">
      Latency/jitter is only measured for RS485 traffic types.
    </p>
  </div>
)}
```

### REQ-H5: Label Clarification

Consider renaming the plot title based on what data is actually shown:
- If showing `jitterMs` data: "Jitter Over Time"
- If showing `latency_ms` data: "Latency Over Time"

Or combine: "Latency/Jitter Over Time"

---

# PART I: FAILURE ANALYSIS REDESIGN

## Problem

The current Failure Analysis panel shows a **flat list of every failed channel** across all segments. A test with 28 segments × 4 channels can produce up to 112 rows - a long, useless table that:
- Lacks event context (which event did the failure occur in?)
- Doesn't group related failures
- Provides no quick overview of where problems occurred
- Makes it hard to identify patterns

## Solution

Redesign the Failure Analysis panel with:
1. **Event Grid** - Quick visual matrix showing pass/fail per channel per event
2. **Failure Details** - Only expand details for events that had failures
3. **Summary stats** - Total failures, first failure time, affected channels

### Design Mockup

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ ✗ FAILURE ANALYSIS                                      6 failures in 2 of 4 events    │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  EVENT OVERVIEW                                                                         │
│  ─────────────────────────────────────────────────────────────────────────────────────  │
│  Event                    Time          CH 1    CH 2    CH 3    CH 4                   │
│  1. Baseline              0:00→0:30      ✓       ✓       ✓       ✓                     │
│  2. Video+Lidar           0:30→1:30      ✓       ✓       ✓       ✓                     │
│  3. Stress Test           1:30→2:30      ✓       ✗       ✗       ✗    ← 3 failures    │
│  4. Recovery              2:30→3:00      ✓       ✗       ✗       ✗    ← 3 failures    │
│                                                                                         │
│  FAILURE DETAILS                                                                        │
│  ─────────────────────────────────────────────────────────────────────────────────────  │
│  3. Stress Test (1:30 → 2:30):                                                         │
│     CH 2 (Video 4K):     45.2 Mbps    expected ≥100 Mbps    LOW THROUGHPUT             │
│     CH 3 (Lidar MID360): 3.5% loss    expected ≤1%          HIGH PACKET LOSS           │
│     CH 4 (Bulk TCP):     85.0 Mbps    expected ≥400 Mbps    LOW THROUGHPUT             │
│                                                                                         │
│  4. Recovery (2:30 → 3:00):                                                            │
│     CH 2-4: Connection timeout - no traffic received                                   │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

## Requirements

### REQ-I1: EventFailureGrid Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/EventFailureGrid.tsx`

```typescript
interface ChannelStatus {
  channel: string;          // "CH 1", "CH 2", etc.
  status: 'pass' | 'fail';
  trafficType?: string;     // "Bulk TCP", "Video 4K", etc.
  throughputMbps?: number;
  expectedMbps?: number;
  lossPercent?: number;
  expectedLossPercent?: number;
  failureReason?: string;   // "LOW THROUGHPUT", "HIGH PACKET LOSS", "TIMEOUT"
}

interface EventSummary {
  index: number;
  eventName: string;
  startTime: number;        // seconds
  endTime: number;          // seconds
  channels: ChannelStatus[];
  passCount: number;
  failCount: number;
}

interface EventFailureGridProps {
  events: EventSummary[];
  channelNames: string[];   // ["CH 1", "CH 2", "CH 3", "CH 4"]
}
```

### REQ-I2: Grid Header Row

Display channel names as column headers:

```typescript
<div className="grid grid-cols-[200px_100px_repeat(4,60px)_auto] gap-2 text-sm">
  <div className="font-bold text-gray-400">Event</div>
  <div className="font-bold text-gray-400">Time</div>
  {channelNames.map(ch => (
    <div key={ch} className="font-bold text-gray-400 text-center">{ch}</div>
  ))}
  <div className="font-bold text-gray-400 text-right">Issues</div>
</div>
```

### REQ-I3: Event Rows with Status Icons

Each event row shows:
- Event index and name
- Time range
- Pass/fail icon per channel
- Failure count (if any)

```typescript
const StatusIcon = ({ status }: { status: 'pass' | 'fail' }) => (
  <span className={`text-lg ${status === 'pass' ? 'text-green-500' : 'text-red-500'}`}>
    {status === 'pass' ? '✓' : '✗'}
  </span>
);

// Event row
<div className={`grid grid-cols-[200px_100px_repeat(4,60px)_auto] gap-2 py-1 ${
  event.failCount > 0 ? 'bg-red-900/10' : ''
}`}>
  <div className="truncate">{event.index}. {event.eventName}</div>
  <div className="text-gray-400 font-mono">{formatTime(event.startTime)}→{formatTime(event.endTime)}</div>
  {event.channels.map(ch => (
    <div key={ch.channel} className="text-center">
      <StatusIcon status={ch.status} />
    </div>
  ))}
  <div className="text-right text-gray-400">
    {event.failCount > 0 && (
      <span className="text-red-400">← {event.failCount} failure{event.failCount > 1 ? 's' : ''}</span>
    )}
  </div>
</div>
```

### REQ-I4: Failure Details Section

Only show details for events that have failures:

```typescript
const failedEvents = events.filter(e => e.failCount > 0);

{failedEvents.length > 0 && (
  <div className="mt-4">
    <h4 className="text-sm font-bold text-gray-400 mb-3">FAILURE DETAILS</h4>
    <div className="space-y-4">
      {failedEvents.map(event => (
        <div key={event.index} className="bg-gray-800/50 rounded-lg p-3">
          <div className="font-bold text-red-400 mb-2">
            {event.index}. {event.eventName} ({formatTime(event.startTime)} → {formatTime(event.endTime)}):
          </div>
          <div className="space-y-1 ml-4">
            {event.channels
              .filter(ch => ch.status === 'fail')
              .map(ch => (
                <FailureDetailRow key={ch.channel} channel={ch} />
              ))
            }
          </div>
        </div>
      ))}
    </div>
  </div>
)}
```

### REQ-I5: FailureDetailRow Component

Display individual channel failure details:

```typescript
const FailureDetailRow = ({ channel }: { channel: ChannelStatus }) => {
  // Determine failure type and format message
  const getFailureInfo = () => {
    if (channel.failureReason === 'TIMEOUT') {
      return { actual: 'timeout', expected: '—', label: 'CONNECTION TIMEOUT' };
    }
    if (channel.lossPercent !== undefined && channel.lossPercent > (channel.expectedLossPercent || 0.1)) {
      return {
        actual: `${channel.lossPercent.toFixed(1)}% loss`,
        expected: `≤${channel.expectedLossPercent || 0.1}%`,
        label: 'HIGH PACKET LOSS',
      };
    }
    return {
      actual: `${(channel.throughputMbps || 0).toFixed(1)} Mbps`,
      expected: `≥${channel.expectedMbps || 100} Mbps`,
      label: 'LOW THROUGHPUT',
    };
  };

  const info = getFailureInfo();

  return (
    <div className="flex items-baseline gap-4 text-sm">
      <span className="font-medium text-white w-20">{channel.channel}</span>
      <span className="text-gray-400 w-24">({channel.trafficType})</span>
      <span className="text-red-400 w-24">{info.actual}</span>
      <span className="text-gray-500">expected {info.expected}</span>
      <span className="text-red-400 font-bold uppercase text-xs">{info.label}</span>
    </div>
  );
};
```

### REQ-I6: Summary Header

Show summary stats in panel header:

```typescript
const totalFailures = events.reduce((sum, e) => sum + e.failCount, 0);
const failedEventCount = events.filter(e => e.failCount > 0).length;
const totalEvents = events.length;

<div className="flex justify-between items-center mb-4">
  <h3 className="font-bold text-lg text-red-400 flex items-center gap-2">
    <span className="text-xl">✗</span>
    FAILURE ANALYSIS
  </h3>
  <span className="text-sm text-gray-400">
    {totalFailures} failure{totalFailures !== 1 ? 's' : ''} in {failedEventCount} of {totalEvents} events
  </span>
</div>
```

### REQ-I7: Convert metrics_history to EventSummary[]

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
const convertToEventSummaries = (
  metricsHistory: TestResultData['metrics_history'],
  thresholdMbps: number = 100
): EventSummary[] => {
  if (!metricsHistory) return [];

  return metricsHistory
    .filter((seg: any) => seg.state === 'populated' || seg.state === 'failed')
    .map((seg: any, idx: number) => {
      const channels: ChannelStatus[] = (seg.channels || []).map((ch: any) => {
        const channel = portToChannel(ch.port || 'unknown');
        const throughputMbps = ch.throughputMbps || ch.throughput_mbps || 0;
        const lossPercent = ch.lossPercent ?? ch.loss_percent ?? null;
        const trafficType = ch.trafficType || ch.traffic_type || 'Bulk TCP';

        // Determine expected threshold based on traffic type
        const expectedMbps = getExpectedThroughput(trafficType, thresholdMbps);
        const expectedLossPercent = getExpectedLoss(trafficType);

        // Determine status
        let status: 'pass' | 'fail' = 'pass';
        let failureReason: string | undefined;

        if (ch.status === 'failed' || ch.status === 'fail') {
          status = 'fail';
          failureReason = ch.error || 'UNKNOWN';
        } else if (throughputMbps === 0 && ch.status !== 'healthy') {
          status = 'fail';
          failureReason = 'TIMEOUT';
        } else if (throughputMbps < expectedMbps) {
          status = 'fail';
          failureReason = 'LOW THROUGHPUT';
        } else if (lossPercent !== null && lossPercent > expectedLossPercent) {
          status = 'fail';
          failureReason = 'HIGH PACKET LOSS';
        }

        return {
          channel,
          status,
          trafficType,
          throughputMbps,
          expectedMbps,
          lossPercent: lossPercent ?? undefined,
          expectedLossPercent,
          failureReason,
        };
      });

      const passCount = channels.filter(c => c.status === 'pass').length;
      const failCount = channels.filter(c => c.status === 'fail').length;

      return {
        index: idx + 1,
        eventName: seg.event_name || `Segment ${idx + 1}`,
        startTime: seg.start_time || 0,
        endTime: seg.end_time || 0,
        channels,
        passCount,
        failCount,
      };
    });
};

// Helper: Get expected throughput based on traffic type
const getExpectedThroughput = (trafficType: string, defaultMbps: number): number => {
  const lower = trafficType.toLowerCase();
  if (lower.includes('video') || lower.includes('4k')) return 100;
  if (lower.includes('lidar')) return 20;
  if (lower.includes('rs485')) return 1;
  return defaultMbps;
};

// Helper: Get expected packet loss based on traffic type
const getExpectedLoss = (trafficType: string): number => {
  const lower = trafficType.toLowerCase();
  if (lower.includes('lidar')) return 1.5;  // Lidar tolerates slightly more
  if (lower.includes('rs485')) return 0.5;
  return 0.1;  // Default strict threshold
};
```

### REQ-I8: Replace FailureAnalysisPanel Usage

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**Before:**
```typescript
{overallResult === 'fail' && failures.length > 0 && (
  <FailureAnalysisPanel
    failures={failures}
    possibleCauses={[...]}
  />
)}
```

**After:**
```typescript
{overallResult === 'fail' && testData?.metrics_history && (
  <EventFailureGrid
    events={convertToEventSummaries(testData.metrics_history, testData.config?.throughput_threshold_mbps)}
    channelNames={channels}
  />
)}
```

### REQ-I9: Collapse Similar Timeouts

If multiple channels have the same failure (e.g., all timeout), collapse them:

```typescript
// Group consecutive channels with same failure
const groupedFailures = groupConsecutiveFailures(
  event.channels.filter(ch => ch.status === 'fail')
);

// Display as "CH 2-4: Connection timeout" instead of 3 separate rows
{groupedFailures.map(group => (
  group.channels.length > 1 && group.sameReason ? (
    <div className="text-sm">
      <span className="text-white">{group.channels[0].channel}-{group.channels[group.channels.length-1].channel}:</span>
      <span className="text-red-400 ml-2">{group.reason}</span>
    </div>
  ) : (
    group.channels.map(ch => <FailureDetailRow key={ch.channel} channel={ch} />)
  )
))}
```

### REQ-I10: Responsive Grid

For narrow screens (< 600px), stack the grid vertically:

```typescript
// Desktop: grid layout
<div className="hidden md:grid grid-cols-[200px_100px_repeat(4,60px)_auto] gap-2">
  {/* Grid content */}
</div>

// Mobile: stacked cards
<div className="md:hidden space-y-2">
  {events.map(event => (
    <div className="bg-gray-800/50 rounded p-3">
      <div className="font-medium">{event.index}. {event.eventName}</div>
      <div className="text-sm text-gray-400">{formatTime(event.startTime)} → {formatTime(event.endTime)}</div>
      <div className="flex gap-2 mt-2">
        {event.channels.map(ch => (
          <StatusIcon key={ch.channel} status={ch.status} />
        ))}
      </div>
      {event.failCount > 0 && (
        <div className="text-sm text-red-400 mt-1">{event.failCount} failure(s)</div>
      )}
    </div>
  ))}
</div>
```

### REQ-I11: Test IDs

| Element | Test ID |
|---------|---------|
| Panel container | `event-failure-grid` |
| Event row | `event-row-{index}` |
| Channel status | `event-{index}-channel-{channel}` |
| Failure details section | `failure-details` |
| Failure detail row | `failure-{index}-{channel}` |

### REQ-I12: Styling

| Element | Style |
|---------|-------|
| Panel background | `bg-red-900/20 border border-red-500/50` |
| Header | `text-lg font-bold text-red-400` |
| Grid header row | `text-sm font-bold text-gray-400` |
| Pass icon | `text-green-500` (✓) |
| Fail icon | `text-red-500` (✗) |
| Failed event row | `bg-red-900/10` |
| Failure count | `text-red-400 text-sm` |
| Detail section | `bg-gray-800/50 rounded-lg p-3` |
| Failure reason label | `text-red-400 font-bold uppercase text-xs` |

---

# PART J: REMOVE EVENT LOG PANEL

## Problem

The Event Log panel shows a raw chronological list of "Event X started", "Event X ended" messages. This information is:
- **Redundant** - now covered by SegmentResultsPanel and EventFailureGrid
- **Broken** - `testData.events` is not stored/populated for database-loaded results
- **Low value** - just start/end timestamps, no actionable information

## Solution

Remove the EventLogPanel from the Test Results page for saved results.

### REQ-J1: Remove EventLogPanel Usage

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**Delete this block (around line 466-468):**
```typescript
{/* SOW-062 REQ-8: Event Log */}
{events.length > 0 && (
  <EventLogPanel events={events as Parameters<typeof EventLogPanel>[0]['events']} />
)}
```

### REQ-J2: Remove Events Conversion Code

**Delete this block (around line 275-284):**
```typescript
// Convert events to ResultEvent format for EventLogPanel
const events = testData?.events?.map((e) => ({
  time: typeof e.timestamp_ms === 'number' ? e.timestamp_ms / 1000 : 0,
  type: e.type === 'start' || e.type === 'end' ? 'plan_event' : 'config_change',
  icon: e.type === 'start' ? '●' : e.type === 'end' ? '○' : e.type === 'warning' ? '⚠' : e.type === 'error' ? '✗' : '●',
  label: e.message,
  severity: e.type === 'error' ? 'critical' : e.type === 'warning' ? 'warning' : 'info',
  context: e.channel,
})) || legacyState?.events || [];
```

### REQ-J3: Keep Component File

Keep `EventLogPanel.tsx` in the codebase - it may be useful for:
- Live test monitoring (future feature)
- Debug mode
- Other pages

Just remove its usage from the saved results view.

---

# PART K: PER-SEGMENT INLINE PLOTS

## Overview

Add inline mini-plots below each segment in the SegmentResultsPanel. These plots show detailed timing/quality data that couldn't be visualized during live testing but is valuable for post-test analysis.

## Design Mockup

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ 2. Video + Lidar + RS485                       0:30 → 1:30         ✓ PASS  (4/4)       │
│    ├─ CH 1  Bulk TCP       445.0 Mbps   ✓                                              │
│    ├─ CH 2  Video 4K       118.5 Mbps   ✓                                              │
│    ├─ CH 3  Lidar MID360    24.8 Mbps   ✓                                              │
│    └─ CH 4  RS485           0.1 Mbps    ✓                                              │
│                                         ─────────────                                   │
│                                           588.4 Mbps                                    │
│                                                                                         │
│    ┌─ CH 2 Video: Frame Timing ─────────────────────────────────────────────────────┐  │
│    │  ▁▂▁▂▁▂▁▃▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▅▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂  │  │
│    │  0s                              30s                            60s │  │
│    │  Frames: 1,800  |  Avg jitter: 2.3ms  |  Max: 8.1ms  |  Drops: 0    │  │
│    └────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                         │
│    ┌─ CH 3 Lidar: Scan Timing ──────────────────────────────────────────────────────┐  │
│    │  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  │
│    │  0s                              30s                            60s │  │
│    │  Scans: 600/600 (100%)  |  Avg interval: 100.1ms  |  Packets lost: 0│  │
│    └────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                         │
│    ┌─ CH 4 RS485: RTT Distribution ─────────────────────────────────────────────────┐  │
│    │       ▁                                                                        │  │
│    │      ▃█▃                                                                       │  │
│    │     ▅███▅          RTT Over Time                                               │  │
│    │    ▇█████▇         ▁▁▁▂▁▁▁▁▃▁▁▁▁▁▂▁▁▁▁▁▁▁▁▁▂▁▁▁▁▁▁▁▁▁▁▂▁▁▁▁                   │  │
│    │   ▇███████▇        0s              30s              60s                        │  │
│    │   ────────────                                                                 │  │
│    │   0  2  4  6  8 ms                                                             │  │
│    │  Commands: 1,200  |  Success: 100%  |  Median: 3.2ms  |  P95: 5.8ms            │  │
│    └────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                         │
│ 3. Stress Test                                 1:30 → 2:30         ✗ FAIL (1/4)        │
│    ...                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

## Traffic Type Plot Specifications

### Bulk TCP/UDP - No Plot

Bulk TCP/UDP traffic doesn't need detailed plots - the throughput number is sufficient.
- Optionally show a small throughput sparkline if data available
- Otherwise, just show the summary number

### Video 4K Plots

**Plot: Frame Timing Sparkline**
- **X-axis:** Time within segment
- **Y-axis:** Inter-frame interval deviation from target (ms)
- **Visualization:** Sparkline showing jitter
- **Height:** 40px
- **Target frame interval:** 33.3ms (30fps) or 16.7ms (60fps)

**Summary stats below plot:**
- Total frames received
- Average jitter (ms)
- Max jitter (ms)
- Dropped frames count

```typescript
interface VideoSegmentMetrics {
  frameCount: number;
  frameTimings: number[];      // Inter-frame intervals in ms
  avgJitterMs: number;
  maxJitterMs: number;
  droppedFrames: number;
  targetIntervalMs: number;    // 33.3 for 30fps, 16.7 for 60fps
}
```

### Lidar Plots

**Plot: Scan Timing Sparkline**
- **X-axis:** Scan number (or time)
- **Y-axis:** Scan interval deviation from target (ms)
- **Visualization:** Sparkline showing consistency
- **Height:** 40px
- **Target intervals:** 100ms (10Hz MID-360), 50ms (20Hz VLP-16)

**Summary stats below plot:**
- Scans completed / expected
- Completion percentage
- Average scan interval
- Packets lost count/percent

```typescript
interface LidarSegmentMetrics {
  scanCount: number;
  expectedScans: number;
  scanTimings: number[];       // Interval between scan completions
  avgIntervalMs: number;
  packetsReceived: number;
  packetsExpected: number;
  packetsLost: number;
  lossPercent: number;
}
```

### RS485 Plots

**Plot 1: RTT Histogram**
- **X-axis:** RTT buckets (0-2ms, 2-4ms, 4-6ms, etc.)
- **Y-axis:** Count
- **Visualization:** Vertical bar chart
- **Width:** 120px
- **Height:** 60px

**Plot 2: RTT Timeline Sparkline**
- **X-axis:** Command number or time
- **Y-axis:** RTT (ms)
- **Visualization:** Sparkline
- **Width:** 200px
- **Height:** 40px

**Summary stats below plots:**
- Total commands sent
- Success rate (%)
- Median RTT (ms)
- P95 RTT (ms)
- Max RTT (ms)

```typescript
interface Rs485SegmentMetrics {
  commandCount: number;
  successCount: number;
  failCount: number;
  rttValues: number[];         // RTT for each command in ms
  medianRttMs: number;
  p95RttMs: number;
  maxRttMs: number;
  avgRttMs: number;
}
```

## Requirements

### REQ-K1: SegmentPlot Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentPlot.tsx`

```typescript
interface SegmentPlotProps {
  channel: string;             // "CH 2"
  trafficType: string;         // "Video 4K", "Lidar MID360", "RS485"
  metrics: VideoSegmentMetrics | LidarSegmentMetrics | Rs485SegmentMetrics;
}

export function SegmentPlot({ channel, trafficType, metrics }: SegmentPlotProps) {
  // Determine which plot to render based on trafficType
  if (trafficType.toLowerCase().includes('video')) {
    return <VideoPlot channel={channel} metrics={metrics as VideoSegmentMetrics} />;
  }
  if (trafficType.toLowerCase().includes('lidar')) {
    return <LidarPlot channel={channel} metrics={metrics as LidarSegmentMetrics} />;
  }
  if (trafficType.toLowerCase().includes('rs485')) {
    return <Rs485Plot channel={channel} metrics={metrics as Rs485SegmentMetrics} />;
  }
  // Bulk TCP/UDP - no plot
  return null;
}
```

### REQ-K2: Sparkline Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/Sparkline.tsx`

```typescript
interface SparklineProps {
  data: number[];              // Values to plot
  width?: number;              // Default 400
  height?: number;             // Default 40
  color?: string;              // Default "rgb(59, 130, 246)" (blue-500)
  highlightMax?: boolean;      // Show max point in red
  baseline?: number;           // Optional reference line
}

export function Sparkline({ data, width = 400, height = 40, color, highlightMax, baseline }: SparklineProps) {
  // Render using SVG path
  // Scale data to fit height
  // Optionally show baseline reference line
}
```

### REQ-K3: Histogram Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/Histogram.tsx`

```typescript
interface HistogramProps {
  data: number[];              // Raw values to bucket
  bucketSize: number;          // e.g., 2 for 0-2, 2-4, 4-6ms buckets
  width?: number;              // Default 120
  height?: number;             // Default 60
  color?: string;
  xLabel?: string;             // e.g., "ms"
}

export function Histogram({ data, bucketSize, width = 120, height = 60, color, xLabel }: HistogramProps) {
  // Bucket the data
  // Render vertical bars
  // Show x-axis labels
}
```

### REQ-K4: VideoPlot Component

```typescript
import { Sparkline } from './Sparkline';

function VideoPlot({ channel, metrics }: { channel: string; metrics: VideoSegmentMetrics }) {
  // Calculate jitter values (deviation from target interval)
  const jitterValues = metrics.frameTimings.map(t => Math.abs(t - metrics.targetIntervalMs));

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Video: Frame Timing
      </div>
      <Sparkline
        data={jitterValues}
        height={40}
        highlightMax={true}
        baseline={0}
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>Frames: <span className="text-white">{metrics.frameCount.toLocaleString()}</span></span>
        <span>Avg jitter: <span className="text-white">{metrics.avgJitterMs.toFixed(1)}ms</span></span>
        <span>Max: <span className="text-white">{metrics.maxJitterMs.toFixed(1)}ms</span></span>
        <span>Drops: <span className={metrics.droppedFrames > 0 ? 'text-red-400' : 'text-white'}>
          {metrics.droppedFrames}
        </span></span>
      </div>
    </div>
  );
}
```

### REQ-K5: LidarPlot Component

```typescript
import { Sparkline } from './Sparkline';

function LidarPlot({ channel, metrics }: { channel: string; metrics: LidarSegmentMetrics }) {
  // Calculate timing deviation from expected interval
  const targetInterval = metrics.avgIntervalMs; // or calculate from scan rate
  const timingDeviation = metrics.scanTimings.map(t => Math.abs(t - targetInterval));

  const completionPercent = ((metrics.scanCount / metrics.expectedScans) * 100).toFixed(1);

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Lidar: Scan Timing
      </div>
      <Sparkline
        data={timingDeviation}
        height={40}
        highlightMax={true}
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>Scans: <span className="text-white">{metrics.scanCount}/{metrics.expectedScans}</span>
          <span className="text-gray-500"> ({completionPercent}%)</span>
        </span>
        <span>Avg interval: <span className="text-white">{metrics.avgIntervalMs.toFixed(1)}ms</span></span>
        <span>Lost: <span className={metrics.packetsLost > 0 ? 'text-red-400' : 'text-white'}>
          {metrics.packetsLost} ({metrics.lossPercent.toFixed(2)}%)
        </span></span>
      </div>
    </div>
  );
}
```

### REQ-K6: Rs485Plot Component

```typescript
import { Sparkline } from './Sparkline';
import { Histogram } from './Histogram';

function Rs485Plot({ channel, metrics }: { channel: string; metrics: Rs485SegmentMetrics }) {
  const successPercent = ((metrics.successCount / metrics.commandCount) * 100).toFixed(1);

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} RS485: RTT Analysis
      </div>
      <div className="flex gap-4">
        {/* Histogram */}
        <div>
          <Histogram
            data={metrics.rttValues}
            bucketSize={2}
            width={120}
            height={60}
            xLabel="ms"
          />
        </div>
        {/* Timeline sparkline */}
        <div className="flex-1">
          <div className="text-xs text-gray-500 mb-1">RTT Over Time</div>
          <Sparkline
            data={metrics.rttValues}
            height={50}
            highlightMax={true}
          />
        </div>
      </div>
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>Commands: <span className="text-white">{metrics.commandCount.toLocaleString()}</span></span>
        <span>Success: <span className={metrics.failCount > 0 ? 'text-yellow-400' : 'text-white'}>
          {successPercent}%
        </span></span>
        <span>Median: <span className="text-white">{metrics.medianRttMs.toFixed(1)}ms</span></span>
        <span>P95: <span className="text-white">{metrics.p95RttMs.toFixed(1)}ms</span></span>
        <span>Max: <span className="text-white">{metrics.maxRttMs.toFixed(1)}ms</span></span>
      </div>
    </div>
  );
}
```

### REQ-K7: Integrate Plots into SegmentResultsPanel

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx`

After rendering the channel rows and aggregate, render plots for specialized traffic:

```typescript
{/* Channel rows */}
{segment.channels.map((ch, i) => (
  <ChannelRow key={ch.channel} channel={ch} isLast={i === segment.channels.length - 1} />
))}

{/* Aggregate */}
<div className="text-right text-gray-400 border-t border-gray-700 pt-1 mt-1">
  {segment.aggregateMbps.toFixed(1)} Mbps
</div>

{/* Per-channel plots for specialized traffic */}
{segment.channels
  .filter(ch => hasDetailedMetrics(ch.trafficType))
  .map(ch => (
    <SegmentPlot
      key={`plot-${ch.channel}`}
      channel={ch.channel}
      trafficType={ch.trafficType}
      metrics={ch.detailedMetrics}
    />
  ))
}
```

### REQ-K8: Backend - Store Detailed Metrics

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/load_test.py`

When storing segment results, include detailed timing data for specialized traffic:

```python
# For Video channels
if traffic_type.startswith("video"):
    port_result["detailedMetrics"] = {
        "type": "video",
        "frameCount": video_stats.frame_count,
        "frameTimings": video_stats.frame_timings[:1000],  # Cap at 1000 samples
        "avgJitterMs": video_stats.avg_jitter_ms,
        "maxJitterMs": video_stats.max_jitter_ms,
        "droppedFrames": video_stats.dropped_frames,
        "targetIntervalMs": video_stats.target_interval_ms,
    }

# For Lidar channels
if traffic_type.startswith("lidar"):
    port_result["detailedMetrics"] = {
        "type": "lidar",
        "scanCount": lidar_stats.scan_count,
        "expectedScans": lidar_stats.expected_scans,
        "scanTimings": lidar_stats.scan_timings[:1000],
        "avgIntervalMs": lidar_stats.avg_interval_ms,
        "packetsReceived": lidar_stats.packets_received,
        "packetsExpected": lidar_stats.packets_expected,
        "packetsLost": lidar_stats.packets_lost,
        "lossPercent": lidar_stats.loss_percent,
    }

# For RS485 channels
if traffic_type == "rs485":
    port_result["detailedMetrics"] = {
        "type": "rs485",
        "commandCount": rs485_stats.command_count,
        "successCount": rs485_stats.success_count,
        "failCount": rs485_stats.fail_count,
        "rttValues": rs485_stats.rtt_values[:2000],  # Cap at 2000 samples
        "medianRttMs": rs485_stats.median_rtt_ms,
        "p95RttMs": rs485_stats.p95_rtt_ms,
        "maxRttMs": rs485_stats.max_rtt_ms,
        "avgRttMs": rs485_stats.avg_rtt_ms,
    }
```

### REQ-K9: Data Size Limits

To prevent storing excessive data:

| Traffic Type | Array Field | Max Samples | Rationale |
|--------------|-------------|-------------|-----------|
| Video | frameTimings | 1,000 | ~33 seconds at 30fps |
| Lidar | scanTimings | 1,000 | ~100 seconds at 10Hz |
| RS485 | rttValues | 2,000 | ~20 seconds at 100 cmd/sec |

If segment duration exceeds these limits, downsample to fit.

### REQ-K10: Plot Styling

| Element | Style |
|---------|-------|
| Plot container | `bg-gray-800/30 rounded-lg p-3 mt-2` |
| Plot title | `text-sm font-medium text-gray-400 mb-2` |
| Sparkline default color | `rgb(59, 130, 246)` (blue-500) |
| Sparkline max highlight | `rgb(239, 68, 68)` (red-500) |
| Histogram bars | `rgb(59, 130, 246)` (blue-500) |
| Stats text | `text-xs text-gray-400` |
| Stats values | `text-white` |
| Warning values | `text-yellow-400` or `text-red-400` |

### REQ-K11: Print Styling

Ensure plots render well when printed:
- Use solid colors (no transparency issues)
- Sufficient contrast for grayscale
- Don't rely on color alone (add text labels)

```css
@media print {
  .segment-plot {
    break-inside: avoid;
    border: 1px solid #ccc;
  }
  .sparkline path {
    stroke: #333;
  }
  .histogram rect {
    fill: #666;
  }
}
```

### REQ-K12: Test IDs

| Element | Test ID |
|---------|---------|
| Plot container | `segment-{index}-plot-{channel}` |
| Sparkline SVG | `sparkline-{channel}` |
| Histogram SVG | `histogram-{channel}` |

---

# PART L: TESTING & VALIDATION PLAN

## Overview

Before implementation, validate that existing functionality works correctly. The `device_type` custom field was reported as not saving - this suggests potential backend issues with the PATCH endpoint.

## Pre-Implementation Testing

### L1: Backend API Validation

**Test the PATCH endpoint directly:**

```bash
# 1. Get a test result ID
curl http://localhost:3001/api/v1/history | jq '.[0].id'

# 2. Test PATCH for each field
TEST_ID=<id_from_above>

# Test asset_id
curl -X PATCH "http://localhost:3001/api/v1/history/${TEST_ID}" \
  -H "Content-Type: application/json" \
  -d '{"asset_id": "TEST-ROBOT-001"}' | jq

# Test device_type
curl -X PATCH "http://localhost:3001/api/v1/history/${TEST_ID}" \
  -H "Content-Type: application/json" \
  -d '{"device_type": "Argus Gen3"}' | jq

# Test notes
curl -X PATCH "http://localhost:3001/api/v1/history/${TEST_ID}" \
  -H "Content-Type: application/json" \
  -d '{"notes": "Test note content"}' | jq

# 3. Verify persistence - fetch the record again
curl "http://localhost:3001/api/v1/history/${TEST_ID}" | jq '{asset_id, device_type, notes}'
```

### L2: Expected Backend Behavior

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/history.py`

Verify the PATCH endpoint:
1. Accepts `asset_id`, `device_type`, and `notes` fields
2. Updates the database record
3. Returns the updated record
4. Persists across server restarts

### L3: Known Issues to Investigate

| Field | Issue | Investigation |
|-------|-------|---------------|
| `device_type` | Not saving | Check if field exists in DB schema, check PATCH handler |
| `asset_id` | Unknown | Test to verify |
| `notes` | Unknown | Test to verify |

### L4: Database Schema Check

```bash
# Connect to SQLite and check schema
sqlite3 /path/to/results.db ".schema test_runs"

# Expected columns should include:
# - asset_id TEXT
# - device_type TEXT
# - notes TEXT
```

### L5: Frontend Validation

After backend is confirmed working:

1. Load a saved test result in browser
2. Edit Asset ID field → verify saves on blur/enter
3. Edit Device Type field → verify saves on blur/enter
4. Edit Notes field → verify saves on blur/enter
5. Refresh page → verify all fields persisted
6. Check browser console for any errors during save

## Post-Implementation Visual Testing

### L6: Manual Visual Verification Checklist

After implementing all parts, manually verify on the kiosk:

**Metrics Cards:**
- [ ] "Aggregate" metric removed
- [ ] "Packet Loss" metric removed
- [ ] Min/Avg/Max throughput shown
- [ ] Duration shows Planned vs Actual

**Channel Activity Chart:**
- [ ] Chart populates for saved results (not empty)
- [ ] Channels sorted correctly (CH 1, CH 2, ...)

**Throughput Plot:**
- [ ] X-axis shows correct times (not all "0:00")
- [ ] Lines render for each channel

**Packet Loss Plot:**
- [ ] Shows data for RS485/Lidar tests
- [ ] Shows "No data" message for bulk TCP tests

**Latency Plot:**
- [ ] Shows data for RS485 tests
- [ ] Shows "No data" message for other traffic types

**Segment Results Panel:**
- [ ] Events displayed with nested channels
- [ ] Tree connectors (├─ └─) render correctly
- [ ] Pass/fail badges show correct counts
- [ ] Aggregate throughput shown per segment

**Per-Segment Plots:**
- [ ] Video channels show frame timing sparkline
- [ ] Lidar channels show scan timing sparkline
- [ ] RS485 channels show RTT histogram + timeline
- [ ] Bulk TCP shows no plot

**Failure Analysis (EventFailureGrid):**
- [ ] Grid shows all events with pass/fail icons
- [ ] Failed events highlighted
- [ ] Details section only for failed events
- [ ] Failure reasons displayed correctly

**Event Log:**
- [ ] Removed from page (no longer visible)

**On-Screen Keyboard:**
- [ ] Appears when tapping Asset ID
- [ ] Appears when tapping Device Type
- [ ] Appears when tapping Notes
- [ ] Keys respond to touch
- [ ] Done button saves and closes
- [ ] Backdrop click closes without saving

**Export Options:**
- [ ] PDF export works (browser print)
- [ ] USB export shows drive selection
- [ ] Browser download appears on remote access
- [ ] Browser download hidden on kiosk

### L7: Print Testing

- [ ] Print preview shows all content
- [ ] Plots render in print (not blank)
- [ ] Colors have sufficient contrast
- [ ] Page breaks at reasonable points

---

# PART M: BROWSER DOWNLOAD OPTION

## Overview

Add a "Download" option for saving test results when viewing from a remote browser (laptop). This should only appear when NOT on the kiosk (i.e., when accessing via network IP rather than localhost).

## Detection Logic

**Kiosk Detection:**
```typescript
const isKiosk = () => {
  // On kiosk, browser accesses via localhost
  // Remote access uses the Pi's IP address (e.g., 10.0.0.40)
  const hostname = window.location.hostname;
  return hostname === 'localhost' || hostname === '127.0.0.1';
};
```

## Design Mockup

**On Kiosk (localhost):**
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                              [BACK] [🖨️] [💾] [DONE]        │
└──────────────────────────────────────────────────────────────────────────────┘
                                                       ↑
                                                   USB only
```

**On Remote Browser (laptop):**
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                         [BACK] [🖨️] [💾] [⬇️] [DONE]       │
└──────────────────────────────────────────────────────────────────────────────┘
                                                  ↑    ↑
                                                USB  Download
```

Or combine into a single export menu:
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                              [BACK] [🖨️] [EXPORT ▾] [DONE]  │
└──────────────────────────────────────────────────────────────────────────────┘
                                                          │
                                               ┌──────────┴──────────┐
                                               │ 💾 Save to USB      │
                                               │ ⬇️ Download JSON    │  ← Only on remote
                                               │ ⬇️ Download CSV     │  ← Only on remote
                                               └─────────────────────┘
```

## Requirements

### REQ-M1: Kiosk Detection Hook

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/hooks/useIsKiosk.ts`

```typescript
export function useIsKiosk(): boolean {
  const hostname = window.location.hostname;
  return hostname === 'localhost' || hostname === '127.0.0.1';
}
```

### REQ-M2: Browser Download Function

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

```typescript
const handleBrowserDownload = (format: 'json' | 'csv') => {
  if (!testData) return;

  const filename = `NetworkTest_${testData.asset_id || testData.id}_${
    new Date().toISOString().split('T')[0]
  }`;

  if (format === 'json') {
    const blob = new Blob([JSON.stringify(testData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}.json`;
    a.click();
    URL.revokeObjectURL(url);
  } else if (format === 'csv') {
    // Convert to CSV format
    const csv = convertTestDataToCsv(testData);
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }
};
```

### REQ-M3: CSV Conversion

```typescript
const convertTestDataToCsv = (data: TestResultData): string => {
  const lines: string[] = [];

  // Header info
  lines.push(`Test ID,${data.id}`);
  lines.push(`Test Type,${data.test_type}`);
  lines.push(`Asset ID,${data.asset_id || ''}`);
  lines.push(`Device Type,${data.device_type || ''}`);
  lines.push(`Started,${data.started_at}`);
  lines.push(`Completed,${data.completed_at || ''}`);
  lines.push(`Result,${data.overall_result}`);
  lines.push('');

  // Port results header
  lines.push('Segment,Channel,Traffic Type,Throughput (Mbps),Status,Packet Loss %');

  // Port results data
  for (const segment of (data.metrics_history || [])) {
    const seg = segment as any;
    for (const ch of (seg.channels || [])) {
      lines.push([
        seg.event_name || seg.index,
        ch.port || ch.channel,
        ch.trafficType || 'Bulk TCP',
        ch.throughputMbps?.toFixed(2) || '0',
        ch.status || 'unknown',
        ch.lossPercent?.toFixed(3) || '0',
      ].join(','));
    }
  }

  return lines.join('\n');
};
```

### REQ-M4: Export Menu Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/ExportMenu.tsx`

```typescript
interface ExportMenuProps {
  testId: number;
  assetId?: string;
  onExportPdf: () => void;
  onExportUsb: () => void;
  onDownloadJson?: () => void;  // Only passed when not kiosk
  onDownloadCsv?: () => void;   // Only passed when not kiosk
}

export function ExportMenu({
  onExportPdf,
  onExportUsb,
  onDownloadJson,
  onDownloadCsv,
}: ExportMenuProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-[100px] h-[60px] rounded-xl font-bold bg-gray-600 hover:bg-gray-500 btn-press"
      >
        EXPORT ▾
      </button>

      {isOpen && (
        <div className="absolute bottom-full mb-2 right-0 bg-card border border-card-border rounded-lg shadow-lg min-w-[180px]">
          <button
            onClick={() => { onExportPdf(); setIsOpen(false); }}
            className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2"
          >
            🖨️ Print / PDF
          </button>
          <button
            onClick={() => { onExportUsb(); setIsOpen(false); }}
            className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2"
          >
            💾 Save to USB
          </button>
          {onDownloadJson && (
            <button
              onClick={() => { onDownloadJson(); setIsOpen(false); }}
              className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2"
            >
              ⬇️ Download JSON
            </button>
          )}
          {onDownloadCsv && (
            <button
              onClick={() => { onDownloadCsv(); setIsOpen(false); }}
              className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2"
            >
              ⬇️ Download CSV
            </button>
          )}
        </div>
      )}
    </div>
  );
}
```

### REQ-M5: Integrate Export Menu

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

Replace individual export buttons with ExportMenu:

```typescript
const isKiosk = useIsKiosk();

// In footer:
<ExportMenu
  testId={testData?.id || 0}
  assetId={testData?.asset_id}
  onExportPdf={handleExportPdf}
  onExportUsb={handleUsbExport}
  onDownloadJson={!isKiosk ? () => handleBrowserDownload('json') : undefined}
  onDownloadCsv={!isKiosk ? () => handleBrowserDownload('csv') : undefined}
/>
```

### REQ-M6: Test IDs

| Element | Test ID |
|---------|---------|
| Export menu button | `export-menu-btn` |
| Export menu dropdown | `export-menu-dropdown` |
| Print/PDF option | `export-pdf-option` |
| USB option | `export-usb-option` |
| Download JSON option | `export-json-option` |
| Download CSV option | `export-csv-option` |

### REQ-M7: Menu Positioning

Menu should open **upward** (bottom-full) since footer is at bottom of screen:
- `absolute bottom-full mb-2` positions above the button
- `right-0` aligns to right edge of button

### REQ-M8: Click Outside to Close

```typescript
useEffect(() => {
  const handleClickOutside = (e: MouseEvent) => {
    if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
      setIsOpen(false);
    }
  };

  if (isOpen) {
    document.addEventListener('mousedown', handleClickOutside);
  }

  return () => document.removeEventListener('mousedown', handleClickOutside);
}, [isOpen]);
```

---

## Files to Create

| File | Description |
|------|-------------|
| `/packages/kiosk-ui/src/components/common/OnScreenKeyboard.tsx` | Main keyboard component |
| `/packages/kiosk-ui/src/components/TestResults/EventFailureGrid.tsx` | Event-grouped failure analysis grid |
| `/packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx` | New nested segment results view |
| `/packages/kiosk-ui/src/components/TestResults/SegmentPlot.tsx` | Per-segment traffic-specific plots |
| `/packages/kiosk-ui/src/components/TestResults/Sparkline.tsx` | Reusable sparkline component |
| `/packages/kiosk-ui/src/components/TestResults/Histogram.tsx` | Reusable histogram component |
| `/packages/kiosk-ui/src/components/TestResults/ExportMenu.tsx` | Dropdown menu for export options |
| `/packages/kiosk-ui/src/hooks/useIsKiosk.ts` | Hook to detect kiosk vs remote browser access |

## Files to Modify

| File | Changes |
|------|---------|
| `/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx` | Add keyboard state and trigger |
| `/packages/kiosk-ui/src/components/TestResults/MetricsCards.tsx` | Update props, remove broken metrics, add new metrics, show planned/actual duration |
| `/packages/kiosk-ui/src/pages/TestResults/index.tsx` | Calculate planned and actual duration, calculate min/max/avg throughput |
| `/packages/kiosk-ui/src/components/common/index.ts` | Export OnScreenKeyboard |
| `/packages/kiosk-ui/src/hooks/index.ts` | Export useIsKiosk hook |
| `/packages/kiosk-ui/src/components/TestResults/index.ts` | Export ExportMenu component |
| `/packages/kiosk-backend/src/services/results_storage.py` | Fix config loading to check both `duration_seconds` and `test_duration_seconds`, include raw config in response |

---

## Acceptance Criteria

### Keyboard
1. [ ] Keyboard appears when tapping Asset ID field
2. [ ] Keyboard appears when tapping Device Type field
3. [ ] Keyboard appears when tapping Notes field
4. [ ] Typing updates preview in real-time
5. [ ] Backspace removes last character
6. [ ] Clear removes all text
7. [ ] Shift toggles uppercase (auto-disables after one char)
8. [ ] Space adds space character
9. [ ] Done saves value and closes keyboard
10. [ ] Tapping backdrop closes keyboard (discards changes)
11. [ ] Keys have visible press feedback
12. [ ] Notes field supports Enter for newlines
13. [ ] All keys are large enough for finger touch (50px minimum)

### Metrics
14. [ ] "Aggregate" metric card is removed
15. [ ] "Packet Loss" metric card is removed
16. [ ] Duration shows BOTH planned and actual time
17. [ ] Actual duration is calculated from `started_at` → `completed_at` timestamps
18. [ ] Planned duration is extracted from config (checking both `duration_seconds` and `test_duration_seconds`)
19. [ ] For event-chunked tests, planned duration is calculated from timeline events
20. [ ] Duration correctly displays hours for long tests (e.g., "1h 23m")
21. [ ] "Min" throughput metric card is shown
22. [ ] "Avg" throughput metric card is shown
23. [ ] "Max" throughput metric card is shown
24. [ ] Min/Max/Avg are calculated from actual port_results data
25. [ ] Zero values are excluded from min/max/avg calculations
26. [ ] Tests ended early show clear indication (Actual < Planned)

### Channel Activity Chart
27. [ ] Channel Activity Chart populates when viewing saved results from database
28. [ ] metrics_history data is converted to ChannelActivityData[] format
29. [ ] Channels are sorted naturally (CH 1, CH 2, ..., CH 10)
30. [ ] Each channel shows segments as colored bars
31. [ ] Summary value shows "Max: X Mbps" for each channel
32. [ ] Empty metrics_history shows empty chart (no error)
33. [ ] Port names are converted to channel names (port1 -> CH 1)

### Throughput Plot
34. [ ] X-axis shows correct time values (not all "0:00")
35. [ ] Segments converted to MetricsSample format with timestamp_ms
36. [ ] Channel array converted to Record<string, {...}> format
37. [ ] Port names converted to channel names (port1 -> CH 1)
38. [ ] Segment start and end times create step-like visualization
39. [ ] Time format appropriate for test duration (M:SS or H:MM)

### Segment Results Panel
40. [ ] PortDetailsTable replaced with SegmentResultsPanel
41. [ ] Segments grouped by event with nested channel rows
42. [ ] Segment header shows: index, name, time range, pass/fail badge
43. [ ] Channel rows show: tree connector, channel, traffic type, throughput, status
44. [ ] Failed channels show failure reason
45. [ ] Segment subtotal shows aggregate throughput
46. [ ] Summary footer shows: segment count, duration, pass rate, avg throughput
47. [ ] Tree connectors use ├─ and └─ correctly
48. [ ] Print-friendly (no interactive elements)

### Packet Loss Plot
49. [ ] Packet Loss plot renders correctly for saved results (not all zeros)
50. [ ] Segments converted to PacketLossSample format with timestamp_ms
51. [ ] Channel array converted to Record<string, {...}> format
52. [ ] Port names converted to channel names (port1 -> CH 1)
53. [ ] Plot only shown when hasPacketLossData() returns true
54. [ ] "No data available" placeholder shown for bulk TCP/UDP tests
55. [ ] RS485 and Lidar traffic types show actual loss_percent data

### Latency Plot
56. [ ] Latency plot renders correctly for saved results (not all zeros)
57. [ ] Segments converted to LatencySample format with timestamp_ms
58. [ ] Channel array converted to Record<string, {...}> format
59. [ ] Port names converted to channel names (port1 -> CH 1)
60. [ ] Both jitterMs and latency_ms fields are checked
61. [ ] Plot only shown when hasLatencyData() returns true
62. [ ] "No data available" placeholder shown for bulk TCP/UDP tests
63. [ ] RS485 traffic types show actual jitter/latency data

### Failure Analysis Redesign
64. [ ] FailureAnalysisPanel replaced with EventFailureGrid
65. [ ] Event Overview grid shows all events with pass/fail per channel
66. [ ] Grid header shows channel names as columns
67. [ ] Each event row shows: index, name, time range, status icons, failure count
68. [ ] Failed event rows highlighted with `bg-red-900/10`
69. [ ] Failure Details section only shows for events with failures
70. [ ] Each failure shows: channel, traffic type, actual value, expected value, failure reason
71. [ ] Summary header shows "X failures in Y of Z events"
72. [ ] Similar timeouts collapsed (e.g., "CH 2-4: Connection timeout")
73. [ ] Expected thresholds vary by traffic type (Video ≥100, Lidar ≥20, etc.)
74. [ ] metrics_history converted to EventSummary[] format
75. [ ] Responsive: grid on desktop, stacked cards on mobile

### Event Log Removal
76. [ ] EventLogPanel removed from TestResults page
77. [ ] Events conversion code removed from index.tsx
78. [ ] EventLogPanel.tsx file kept for potential future use

### Per-Segment Inline Plots (Part K)
79. [REQ-K1] [ ] Video channels show Frame Timing sparkline plot
80. [REQ-K2] [ ] Video plot shows: frame count, avg jitter, max jitter, drops
81. [REQ-K3] [ ] Lidar channels show Scan Timing sparkline plot
82. [REQ-K4] [ ] Lidar plot shows: scans completed/expected, avg interval, packets lost
83. [REQ-K5] [ ] RS485 channels show RTT histogram + timeline sparkline
84. [REQ-K6] [ ] RS485 plot shows: command count, success %, median RTT, P95 RTT, max RTT
85. [REQ-K7] [ ] Bulk TCP/UDP channels show no plot (just summary number)
86. [REQ-K8] [ ] Plots appear below channel list within each segment
87. [REQ-K9] [ ] Sparkline component renders SVG with proper scaling
88. [REQ-K10] [ ] Histogram component buckets data and renders vertical bars
89. [REQ-K11] [ ] Plot data capped at reasonable limits (1000-2000 samples)
90. [REQ-K12] [ ] Plots render correctly when printed (solid colors, good contrast)
91. [REQ-K13] [ ] Backend stores detailedMetrics for Video/Lidar/RS485 channels

### Testing & Validation (Part L)
92. [REQ-L1] [ ] Backend PATCH `/api/v1/history/{id}` correctly saves `device_type` field
93. [REQ-L2] [ ] Backend PATCH correctly saves `asset_id` field
94. [REQ-L3] [ ] Backend PATCH correctly saves `notes` field
95. [REQ-L4] [ ] Backend GET `/api/v1/history/{id}` returns saved custom fields
96. [REQ-L5] [ ] Database `test_runs` table has `device_type` column
97. [REQ-L6] [ ] All plots render with sample data (no blank sections)
98. [REQ-L7] [ ] Duration displays correctly for tests under 1 minute
99. [REQ-L8] [ ] Duration displays correctly for tests over 1 hour
100. [REQ-L9] [ ] Throughput min/max/avg exclude zero values
101. [REQ-L10] [ ] Segment Results Panel handles 20+ segments without UI issues
102. [REQ-L11] [ ] Print preview shows all content without blank areas

### Browser Download (Part M)
103. [REQ-M1] [ ] `useIsKiosk()` returns true when hostname is localhost
104. [REQ-M1] [ ] `useIsKiosk()` returns true when hostname is 127.0.0.1
105. [REQ-M1] [ ] `useIsKiosk()` returns false when hostname is IP address (e.g., 10.0.0.40)
106. [REQ-M4] [ ] ExportMenu dropdown opens upward (above button)
107. [REQ-M8] [ ] ExportMenu closes when clicking outside
108. [REQ-M5] [ ] "Download JSON" option only appears on remote browser
109. [REQ-M5] [ ] "Download CSV" option only appears on remote browser
110. [REQ-M4] [ ] USB save option always appears
111. [REQ-M4] [ ] Print/PDF option always appears
112. [REQ-M2] [ ] JSON download creates valid JSON file
113. [REQ-M3] [ ] CSV download creates valid CSV with headers
114. [REQ-M2] [ ] Downloaded filename includes asset_id and date
115. [REQ-M6] [ ] Menu has correct test IDs for automation

---

## Dependencies

- None

## Priority

High - Users cannot enter asset information and metrics are misleading.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW - On-screen keyboard |
| 1.1 | 2026-01-15 | Claude | Added Part B: Metrics fixes (remove Aggregate/Packet Loss, fix Duration, add Min/Max/Avg) |
| 1.2 | 2026-01-15 | Claude | Added Part C: Planned vs Actual Duration. Root cause analysis of 10s bug (field name mismatch). Backend + frontend fixes to show both durations. |
| 1.3 | 2026-01-15 | Claude | Added Part D: Channel Activity Chart Fix. Empty chart when viewing saved results - conversion from segments to channel-grouped format missing. |
| 1.4 | 2026-01-15 | Claude | Added Part E: Throughput Plot X-Axis Fix. Shows "0:00" because timestamp_ms doesn't exist in stored data - needs conversion from start_time/end_time. |
| 1.5 | 2026-01-15 | Claude | Added Part F: Replace Port Details Table with Segment Results Panel. Nested view showing events with channels underneath, much more useful than 112-row flat table. |
| 1.6 | 2026-01-15 | Claude | Added Part G: Packet Loss Plot Fix. Same timestamp/array issues as ThroughputPlot, plus conditional rendering since bulk TCP/UDP don't have loss data. |
| 1.7 | 2026-01-15 | Claude | Added Part H: Latency Plot Fix. Same issues, plus checking both latency_ms and jitterMs field names. Conditional rendering for traffic types without latency data. |
| 1.8 | 2026-01-15 | Claude | Added Part I: Failure Analysis Redesign. Replace flat 112-row table with event grid + details. Shows pass/fail matrix per event, only expands details for failed events. Collapses similar failures. |
| 1.9 | 2026-01-15 | Claude | Added Part J: Remove Event Log Panel. Redundant with SegmentResultsPanel and EventFailureGrid. Was broken for database-loaded results anyway. |
| 1.10 | 2026-01-15 | Claude | Added Part K: Per-Segment Inline Plots. Video shows frame timing sparkline, Lidar shows scan timing, RS485 shows RTT histogram + timeline. Deferred visualization now shown in report. |
| 1.11 | 2026-01-15 | Claude | Added Part L: Testing & Validation Plan. Manual test checklist for verifying custom fields save correctly (device_type was broken). Backend API curl commands for validation. |
| 1.12 | 2026-01-15 | Claude | Added Part M: Browser Download Option. Export menu with conditional download options for remote browser access. Kiosk detection via hostname. JSON and CSV download functions. |
