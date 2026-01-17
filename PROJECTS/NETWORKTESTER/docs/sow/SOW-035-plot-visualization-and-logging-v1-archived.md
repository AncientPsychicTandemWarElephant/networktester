# SOW-035: Adaptive Plot Visualization and Rich Logging

## Overview

**Status**: Phase 1 IMPLEMENTED (Plot Mode + Rich Logging Types)
**Priority**: MEDIUM
**Estimated Complexity**: Medium
**Affected Components**: Frontend (ThroughputPlot, LiveLog, useTestEngine)
**Dependencies**: SOW-034 (Test Methods and Metrics)

## Problem Statement

Current visualization has limitations:

1. **Single Plot Type**: Only shows throughput (Mbps), not relevant for video/RS485 tests
2. **No Pending State**: Plot doesn't show test progress for event-chunked method
3. **Basic Logging**: Log shows minimal information, not actionable insights
4. **No Backfill**: When data arrives after segment completion, plot doesn't update history

## Design Constraints

**IMPORTANT**: The following constraints MUST be respected:

1. **Plot Container Size**: The plot container size is FIXED (50% of bottom section per SOW-031). Plot mode changes swap the content inside the container - they do NOT change the container size or add surrounding UI elements.

2. **No Manual Mode Selector**: Plot mode is AUTO-ONLY based on detected traffic types. There is no manual mode selector button or dropdown. The user does not choose the mode - it is automatically determined.

3. **No Additional Controls**: Do not add new buttons, dropdowns, or controls around the plot area. Use the existing time window dropdown only.

4. **Data Source**: All data comes from the existing metrics polling (SOW-034). The frontend detects segment completion by polling `/load-test/{session_id}/metrics` and checking the `current_segment` and `segments[]` fields.

## Requirements

### REQ-1: Adaptive Plot Modes

The plot should automatically adapt based on traffic types being tested.

#### 1.1 Mode Selection Logic

```typescript
type PlotMode = 'throughput' | 'quality' | 'latency' | 'combined';

function getPlotMode(channelConfigs: ChannelConfig[]): PlotMode {
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.trafficType);

  const categories = {
    bulk: activeTypes.filter(t => t.startsWith('bulk-')).length,
    video: activeTypes.filter(t => t.startsWith('video-')).length,
    lidar: activeTypes.filter(t => t.startsWith('lidar-')).length,
    rs485: activeTypes.filter(t => t.startsWith('rs485-')).length,
  };

  // Pure RS485 test → Latency mode
  if (categories.rs485 > 0 && categories.bulk === 0) {
    return 'latency';
  }

  // Pure bulk test → Throughput mode
  if (categories.bulk > 0 && categories.video === 0 && categories.lidar === 0) {
    return 'throughput';
  }

  // Pure video/lidar test → Quality mode
  if ((categories.video > 0 || categories.lidar > 0) && categories.bulk === 0) {
    return 'quality';
  }

  // Mixed → Combined mode with dual Y-axis
  return 'combined';
}
```

#### 1.2 Throughput Mode (Bulk Tests)

For `bulk-tcp`, `bulk-udp`, `bulk-*-bidir` tests.

```
┌─ THROUGHPUT ──────────────────────────────────────────────┐
│ Mbps                                                      │
│ 1000 ┤  ████████████████████████████████                  │
│      │  ████████████████████████████████  CH1: 945 Mbps   │
│  800 ┤  ████████████████████████████████                  │
│      │  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  CH2: 812 Mbps   │
│  600 ┤  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓                  │
│      │                                                    │
│  400 ┤                                                    │
│      │                                                    │
│  200 ┤                                                    │
│      │                                                    │
│    0 ┼────────────────────────────────────────────────────│
│      0s        30s        60s        90s       120s       │
│      ├── Event 1: Baseline ──┼── Event 2: Max Load ──────┤│
└───────────────────────────────────────────────────────────┘
```

**Features:**
- Y-axis: 0-1000 Mbps (auto-scale if needed)
- Per-channel color-coded bars/lines
- Event boundaries marked on X-axis
- Current values shown in legend

#### 1.3 Quality Mode (Video/LiDAR Tests)

For `video-*`, `lidar-*` tests where jitter/loss matters more than raw throughput.

```
┌─ VIDEO/LIDAR QUALITY ─────────────────────────────────────┐
│                                                           │
│  ┌─ Jitter (ms) ────────────────────────────────────────┐ │
│  │ 10ms ┤                          ⚠ spike              │ │
│  │      │                         /\                    │ │
│  │  5ms ┤ ─────────threshold─────/──\────────────────── │ │
│  │      │  ~~~~~~~~~~~~~~~~~~~~/    \~~~  CH1 jitter    │ │
│  │  0ms ┼───────────────────────────────────────────────│ │
│  └──────────────────────────────────────────────────────┘ │
│                                                           │
│  ┌─ Packet Loss (%) ────────────────────────────────────┐ │
│  │ 1.0% ┤                                               │ │
│  │      │                                               │ │
│  │ 0.5% ┤ ─────────threshold──────────────────────────  │ │
│  │      │      _____                                    │ │
│  │   0% ┼─────/     \───────────────────────────────────│ │
│  └──────────────────────────────────────────────────────┘ │
│      0s        30s        60s        90s       120s       │
│      ├─ Baseline ─┼─ Add Interference ─┼─ Recovery ─────┤ │
└───────────────────────────────────────────────────────────┘
```

**Features:**
- Split into two sub-plots: Jitter and Packet Loss
- Threshold lines shown (from profile settings)
- Warning indicators when thresholds exceeded
- Event boundaries marked

#### 1.4 Latency Mode (RS485 Tests)

For `rs485-*` tests where RTT latency is the primary metric.

```
┌─ RS485 LATENCY ───────────────────────────────────────────┐
│ RTT (ms)                                                  │
│                                                           │
│  50ms ┤                                                   │
│       │                                                   │
│  40ms ┤                                                   │
│       │                                                   │
│  30ms ┤           ⚠                                       │
│       │          /|\  spike                               │
│  20ms ┤ ────────/─┼─\──────────────────  max acceptable   │
│       │        /  │  \                                    │
│  10ms ┤ ~~~~~~/~~~│~~~\~~~~~~~~~~~~~~~~~~~~~~  avg RTT    │
│       │  ▒▒▒▒▒▒▒▒▒│▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒  min-max band   │
│   0ms ┼───────────────────────────────────────────────────│
│       0s        30s        60s        90s       120s      │
│                                                           │
│  Success Rate: ████████████████████████████░░ 98.5%       │
└───────────────────────────────────────────────────────────┘
```

**Features:**
- Y-axis: RTT in milliseconds
- Min-max band showing RTT range
- Average line
- Success rate bar at bottom
- Threshold line from profile

#### 1.5 Combined Mode (Mixed Traffic)

For tests mixing bulk + video/lidar traffic types.

```
┌─ COMBINED VIEW ───────────────────────────────────────────┐
│ Throughput                                        Quality │
│ (Mbps)                                         (ms / %)   │
│                                                           │
│ 1000 ┤  ████████████████████████████          ┤ 10       │
│      │  ████ CH1: bulk-tcp █████████          │          │
│  800 ┤  ████████████████████████████          ┤ 8        │
│      │                                         │          │
│  600 ┤                                         ┤ 6        │
│      │                                         │          │
│  400 ┤                              ~~~~jitter~~│ 4       │
│      │                                         │          │
│  200 ┤  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░          ┤ 2        │
│      │  ░░░ CH2: video-4k30 ░░░░░░░░  25 Mbps │          │
│    0 ┼────────────────────────────────────────┼ 0        │
│      0s        30s        60s        90s       120s      │
│                                                           │
│  Legend: ████ Throughput   ~~~~ Jitter   ---- Loss       │
└───────────────────────────────────────────────────────────┘
```

**Features:**
- Dual Y-axis: Left for throughput (Mbps), Right for quality (ms/%)
- Color-coded per channel
- Legend explaining line types
- Works for up to 4 channels

### REQ-2: Pending State and Backfill Visualization

For event-chunked tests (Method C), data arrives at segment completion. The plot must show pending state and backfill when data arrives.

#### 2.1 Segment States

```typescript
type SegmentState = 'pending' | 'testing' | 'populated';

interface PlotSegment {
  eventName: string;
  startTime: number;
  endTime: number;
  state: SegmentState;
  data?: SegmentData;  // Populated when state === 'populated'
}
```

#### 2.2 Visual Treatment

**Pending Segment** (future, not yet started):
- Light gray background
- No data shown

**Testing Segment** (currently running):
- Animated gray fill that grows with elapsed time
- "Testing..." indicator
- Pulsing/breathing animation to show activity

**Populated Segment** (data received):
- Full color data visualization
- Smooth transition from gray to colored

#### 2.3 During Test Visualization

```
┌─ THROUGHPUT ──────────────────────────────────────────────┐
│ Mbps        SEGMENT 1          SEGMENT 2       SEGMENT 3  │
│             (populated)        (testing)       (pending)  │
│                                                           │
│ 1000 ┤  ████████████████████░░░░░░░░░░░░░░░░░░           │
│      │  ████████████████████░░░░░░░░░░░░░░░░░░           │
│  800 ┤  ████ 945 Mbps ██████░░░░ Testing... ░░           │
│      │  ████████████████████░░░░░░░░░░░░░░░░░░           │
│  600 ┤  ████████████████████░░░░░░░░░░░░░░░░░░           │
│      │                      ▲                             │
│      │                      │ current time                │
│    0 ┼──────────────────────┼─────────────────────────────│
│      0s        30s        60s        90s       120s       │
└───────────────────────────────────────────────────────────┘

████ = Populated data
░░░░ = Testing (animated, growing)
     = Pending (light gray, future)
```

#### 2.4 After Segment Completes (Backfill)

```
┌─ THROUGHPUT ──────────────────────────────────────────────┐
│ Mbps        SEGMENT 1          SEGMENT 2       SEGMENT 3  │
│             (populated)        (populated)     (testing)  │
│                                                           │
│ 1000 ┤  ████████████████████▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░│
│      │  ████████████████████▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░│
│  800 ┤  ████ 945 Mbps ██████▓▓▓▓▓ 812 Mbps ▓▓▓░ Testing ░│
│      │  ████████████████████▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░│
│  600 ┤  ████████████████████▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░│
│      │                                        ▲           │
│    0 ┼────────────────────────────────────────┼───────────│
│      0s        30s        60s        90s       120s       │
└───────────────────────────────────────────────────────────┘

████ = Segment 1 data
▓▓▓▓ = Segment 2 data (just backfilled with animation)
░░░░ = Segment 3 (currently testing)
```

#### 2.5 Backfill Animation

When segment data arrives:
1. Gray "testing" area transitions to colored data
2. Use CSS transition (0.5s ease-in-out)
3. Data appears as solid block (average) or stepped line
4. Brief highlight effect to draw attention to new data

### REQ-3: Rich Logging System

Transform the basic log into an actionable information stream.

#### 3.1 Log Entry Types

```typescript
type LogLevel = 'info' | 'success' | 'warning' | 'error' | 'event' | 'summary';

interface RichLogEntry {
  timestamp: string;
  level: LogLevel;
  message: string;
  details?: LogDetails;
}

interface LogDetails {
  // For interval/segment results
  channels?: ChannelLogData[];
  aggregate?: { throughputMbps: number; efficiency?: number };

  // For events
  eventName?: string;
  configChanges?: ConfigChange[];

  // For warnings
  threshold?: { metric: string; value: number; limit: number };
}

interface ChannelLogData {
  channel: string;
  trafficType: string;
  throughputMbps: number;
  jitterMs?: number;
  lossPercent?: number;
  rttMs?: number;
  status: 'ok' | 'warning' | 'error';
}
```

#### 3.2 Test Start Log

```
┌──────────────────────────────────────────────────────────┐
│ 10:00:01 [INFO] ═══════════════════════════════════════  │
│          Load test started                               │
│          ───────────────────────────────────────────     │
│          Method: Event-Chunked                           │
│          Duration: 180s (3 segments)                     │
│          Channels:                                       │
│            CH1: video-4k30 (25 Mbps target)              │
│            CH2: lidar-vlp16 (10 Mbps target)             │
│            CH3: off                                      │
│          ═══════════════════════════════════════         │
└──────────────────────────────────────────────────────────┘
```

#### 3.3 Event Trigger Log

```
┌──────────────────────────────────────────────────────────┐
│ 10:01:00 [EVENT] ▶ "Add Interference" triggered          │
│          ┌─────────────────────────────────────────────  │
│          │ CH1: video-4k30 → video-4k30 (unchanged)      │
│          │ CH2: lidar-vlp16 → lidar-vlp16 (unchanged)    │
│          │ CH3: off → bulk-udp (ADDED)                   │
│          └─────────────────────────────────────────────  │
└──────────────────────────────────────────────────────────┘
```

#### 3.4 Interval/Segment Result Log

**For Continuous Method (every 5-10 seconds):**
```
┌──────────────────────────────────────────────────────────┐
│ 10:01:05 [INFO] Interval 1/24 complete:                  │
│          ┌─────────────────────────────────────────────  │
│          │ CH1 (video-4k30):  24.8 Mbps  J:1.2ms  L:0.02%│
│          │ CH2 (lidar-vlp16): 19.5 Mbps  OOO:0.00%       │
│          │ Aggregate: 44.3 Mbps                          │
│          └─────────────────────────────────────────────  │
└──────────────────────────────────────────────────────────┘
```

**For Event-Chunked Method (at segment completion):**
```
┌──────────────────────────────────────────────────────────┐
│ 10:02:00 [SUCCESS] Segment "Baseline" complete (60s)     │
│          ┌─────────────────────────────────────────────  │
│          │ CH1 (video-4k30):                             │
│          │   Throughput: 24.8 Mbps (target: 25)    ✓     │
│          │   Jitter: 1.2 ms (max: 5)               ✓     │
│          │   Loss: 0.02% (max: 0.1%)               ✓     │
│          │   Burst events: 0                       ✓     │
│          │                                               │
│          │ CH2 (lidar-vlp16):                            │
│          │   Throughput: 9.8 Mbps (target: 10)     ✓     │
│          │   Loss: 0.01% (max: 0.5%)               ✓     │
│          │   Out-of-order: 0.00%                   ✓     │
│          └─────────────────────────────────────────────  │
└──────────────────────────────────────────────────────────┘
```

#### 3.5 Warning Log

```
┌──────────────────────────────────────────────────────────┐
│ 10:02:31 [WARN] ⚠ CH1: Jitter exceeded threshold         │
│          │ Current: 4.8 ms                               │
│          │ Threshold: 5.0 ms                             │
│          │ Status: MARGINAL                              │
│                                                          │
│ 10:03:15 [WARN] ⚠ CH2: Packet loss elevated              │
│          │ Current: 0.6%                                 │
│          │ Threshold: 0.5%                               │
│          │ Status: FAILING                               │
└──────────────────────────────────────────────────────────┘
```

#### 3.6 Final Summary Log

```
┌──────────────────────────────────────────────────────────┐
│ 10:05:00 [SUMMARY] ══════════════════════════════════════│
│          TEST COMPLETE                                   │
│          ────────────────────────────────────────────    │
│          Duration: 180 seconds (3 segments)              │
│          Method: Event-Chunked                           │
│                                                          │
│          RESULTS BY CHANNEL:                             │
│          ┌─────────────────────────────────────────────  │
│          │ CH1 (video-4k30):    PASS ✓                   │
│          │   Avg Throughput: 24.5 Mbps                   │
│          │   Avg Jitter: 2.1 ms                          │
│          │   Total Loss: 0.05%                           │
│          │                                               │
│          │ CH2 (lidar-vlp16):   PASS ✓                   │
│          │   Avg Throughput: 9.7 Mbps                    │
│          │   Out-of-order: 0.01%                         │
│          │                                               │
│          │ CH3 (bulk-udp):      PASS ✓                   │
│          │   Avg Throughput: 890 Mbps                    │
│          └─────────────────────────────────────────────  │
│                                                          │
│          AGGREGATE: 924.2 Mbps (92.4% efficiency)        │
│                                                          │
│          SEGMENT COMPARISON:                             │
│          ┌─────────────────────────────────────────────  │
│          │ Baseline (0-60s):      All channels OK        │
│          │ Interference (60-150s): CH1 jitter elevated   │
│          │ Recovery (150-180s):   All channels OK        │
│          └─────────────────────────────────────────────  │
│          ══════════════════════════════════════════════  │
└──────────────────────────────────────────────────────────┘
```

#### 3.7 Log Styling

```typescript
const LOG_STYLES: Record<LogLevel, LogStyle> = {
  info: {
    icon: 'ℹ',
    bgColor: 'bg-gray-800',
    borderColor: 'border-gray-600',
    textColor: 'text-gray-300',
  },
  success: {
    icon: '✓',
    bgColor: 'bg-green-900/30',
    borderColor: 'border-green-600',
    textColor: 'text-green-400',
  },
  warning: {
    icon: '⚠',
    bgColor: 'bg-yellow-900/30',
    borderColor: 'border-yellow-600',
    textColor: 'text-yellow-400',
  },
  error: {
    icon: '✕',
    bgColor: 'bg-red-900/30',
    borderColor: 'border-red-600',
    textColor: 'text-red-400',
  },
  event: {
    icon: '▶',
    bgColor: 'bg-blue-900/30',
    borderColor: 'border-blue-600',
    textColor: 'text-blue-400',
  },
  summary: {
    icon: '═',
    bgColor: 'bg-purple-900/30',
    borderColor: 'border-purple-600',
    textColor: 'text-purple-300',
  },
};
```

### REQ-4: Plot Component Refactoring

#### 4.1 New Component Structure

```typescript
import { ThresholdConfig } from '@networktester/types'; // See SOW-034 for definition

// Main adaptive plot component
// NOTE: Mode is computed internally from channelConfigs, not passed as prop
interface AdaptivePlotProps {
  testMethod: 'continuous' | 'event-chunked';  // From metrics.test_method
  segments?: PlotSegment[];                     // Only for event-chunked
  channelConfigs: ChannelConfig[];
  thresholds?: ThresholdConfig;                 // From SOW-034
  currentTime: number;
  totalDuration: number;
  history: ThroughputDataPoint[];               // From useThroughputHistory
}

// Sub-components for each mode
<ThroughputPlot />      // Mode: throughput
<QualityPlot />         // Mode: quality (split jitter/loss)
<LatencyPlot />         // Mode: latency (RTT focus)
<CombinedPlot />        // Mode: combined (dual Y-axis)

// Shared components
<PlotSegmentOverlay />  // Pending/testing/populated states
<EventMarkers />        // Vertical lines at event boundaries
<ThresholdLines />      // Horizontal threshold indicators
<PlotLegend />          // Channel color legend
```

#### 4.2 State Management

```typescript
interface PlotState {
  mode: PlotMode;
  segments: PlotSegment[];
  history: DataPoint[];        // For continuous method
  yAxisRange: { min: number; max: number };
  secondaryYAxisRange?: { min: number; max: number };  // For combined mode
}

// Update plot when segment completes (backfill)
function handleSegmentComplete(segmentIndex: number, data: SegmentData) {
  setSegments(prev => prev.map((seg, i) =>
    i === segmentIndex
      ? { ...seg, state: 'populated', data }
      : seg
  ));

  // Trigger backfill animation
  triggerBackfillAnimation(segmentIndex);
}
```

## Implementation Order

### Phase 1: Adaptive Plot Modes

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 1.1 | Frontend | Add PlotMode type and selection logic | HIGH |
| 1.2 | Frontend | Create ThroughputPlot component | HIGH |
| 1.3 | Frontend | Create QualityPlot component | HIGH |
| 1.4 | Frontend | Create LatencyPlot component | MEDIUM |
| 1.5 | Frontend | Create CombinedPlot component | MEDIUM |
| 1.6 | Frontend | Create AdaptivePlot wrapper | HIGH |

### Phase 2: Pending/Backfill Visualization

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 2.1 | Frontend | Add segment state tracking | HIGH |
| 2.2 | Frontend | Create PlotSegmentOverlay component | HIGH |
| 2.3 | Frontend | Implement testing animation (growing gray) | MEDIUM |
| 2.4 | Frontend | Implement backfill animation | MEDIUM |
| 2.5 | Frontend | Add event boundary markers | LOW |

### Phase 3: Rich Logging

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 3.1 | Frontend | Extend LogEntry type with RichLogEntry | HIGH |
| 3.2 | Frontend | Create styled log entry components | HIGH |
| 3.3 | Frontend | Implement test start log | HIGH |
| 3.4 | Frontend | Implement event trigger log | HIGH |
| 3.5 | Frontend | Implement interval/segment result log | HIGH |
| 3.6 | Frontend | Implement warning log | MEDIUM |
| 3.7 | Frontend | Implement final summary log | HIGH |
| 3.8 | Backend | Send rich log data in API responses | MEDIUM |

### Phase 4: Integration

| Step | Component | Change | Priority |
|------|-----------|--------|----------|
| 4.1 | Frontend | Connect plot to test methods (A/C) | HIGH |
| 4.2 | Frontend | Auto-select plot mode from channel configs | HIGH |
| 4.3 | Frontend | Sync log with segment completion | HIGH |
| 4.4 | Frontend | Add aggregate throughput to log | MEDIUM |

## Acceptance Criteria

### Phase 1 Complete When:
- [ ] Plot automatically selects mode based on traffic types
- [ ] Throughput mode shows Mbps for bulk tests
- [ ] Quality mode shows jitter/loss for video tests
- [ ] Latency mode shows RTT for RS485 tests
- [ ] Combined mode shows dual Y-axis for mixed tests

### Phase 2 Complete When:
- [ ] Pending segments shown as light gray
- [ ] Testing segment shows animated growing gray area
- [ ] Backfill animates when segment data arrives
- [ ] Event boundaries clearly marked
- [ ] Smooth transitions between states

### Phase 3 Complete When:
- [ ] Test start shows full configuration summary
- [ ] Event triggers show config changes
- [ ] Interval results show per-channel metrics
- [ ] Warnings highlight threshold violations
- [ ] Final summary shows complete results comparison
- [ ] Log entries are styled by type (color, icon)

## Data Flow Diagram

This diagram shows how data flows from backend to frontend for visualization.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA FLOW                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────┐         ┌─────────────────┐         ┌─────────────────┐   │
│  │   Agent     │ iperf3  │     Backend     │  REST   │    Frontend     │   │
│  │  (Device)   │ ──────► │  (load_test.py) │ ──────► │ (useTestEngine) │   │
│  └─────────────┘ results └─────────────────┘ /metrics└─────────────────┘   │
│                                  │                           │              │
│                                  │                           ▼              │
│                                  │              ┌─────────────────────────┐ │
│                                  │              │    State Updates        │ │
│                                  │              ├─────────────────────────┤ │
│                                  │              │ • channelMetrics[]      │ │
│                                  │              │ • throughputHistory[]   │ │
│                                  │              │ • segments[] (Method C) │ │
│                                  │              │ • logEntries[]          │ │
│                                  │              └───────────┬─────────────┘ │
│                                  │                          │               │
│                                  │              ┌───────────▼─────────────┐ │
│                                  │              │     Components          │ │
│                                  │              ├─────────────────────────┤ │
│                                  │              │ • AdaptivePlot          │ │
│                                  │              │   (auto mode select)    │ │
│                                  │              │ • LiveLog               │ │
│                                  │              │   (rich entries)        │ │
│                                  │              │ • ChannelStatusTable    │ │
│                                  │              └─────────────────────────┘ │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Polling and Segment Detection

The frontend detects test progress and segment completion via polling:

```typescript
// useTestEngine.ts - Polling Loop (every 500ms)

const metricsResponse = await api.get(`/load-test/${sessionId}/metrics`);

// Continuous Method (Method A):
// - history[] updated with each poll
// - No segments tracking needed

// Event-Chunked Method (Method C):
// - Check current_segment to detect progress
// - Check segments[].state to detect completion
// - When segment.state changes from 'testing' to 'populated':
//   1. Update plot with backfill animation
//   2. Add rich log entry with segment results

if (metrics.test_method === 'event-chunked') {
  const currentSeg = metrics.current_segment;
  const segments = metrics.segments || [];

  // Detect newly completed segments
  segments.forEach((seg, i) => {
    if (seg.state === 'populated' && prevSegments[i]?.state === 'testing') {
      handleSegmentComplete(i, seg.data);
    }
  });
}
```

## UI Layout

**IMPORTANT**: The plot renders inside a FIXED container. No mode selector is shown.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           LOAD TEST PAGE                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│  [Profile ▼] [✏️] [⚡5m] [🎬10m] [🔁60m]    ⏸ 1:05/3:00    [RUN PLAN]      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─ Timeline Visual ─────────────────────────────────────────────────────┐  │
│  │  ... (events timeline)                                                 │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─ Channel Status Table ────────────────────────────────────────────────┐  │
│  │  CH1: ████ video-4k30   24.8 Mbps   J:1.2ms   L:0.02%                 │  │
│  │  CH2: ████ lidar-vlp16  9.5 Mbps    OOO:0.01%                         │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌─ Live Log (50%) ────────────────┐ ┌─ Plot (50%) ───────────────────┐    │
│  │ 10:01:05 [INFO] Interval 1/24   │ │        [60s ▼]  <- time window │    │
│  │   CH1: 24.8 Mbps  J:1.2ms       │ │ ┌──────────────────────────────│    │
│  │   CH2: 9.5 Mbps   OOO:0.01%     │ │ │   QUALITY MODE (auto)        │    │
│  │                                  │ │ │   ~~~~ jitter ~~~~           │    │
│  │ 10:01:00 [EVENT] ▶ Baseline     │ │ │   ---- loss ----             │    │
│  │   started                        │ │ │                              │    │
│  │                                  │ │ └──────────────────────────────│    │
│  └──────────────────────────────────┘ └────────────────────────────────┘    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Key Points:**
- Plot mode label (e.g., "QUALITY MODE") is rendered INSIDE the plot area (top-left corner, small text)
- Mode is automatically determined - no user selection
- Time window dropdown (from SOW-031) is the only control
- Plot fills its 50% container regardless of mode

### Segment Progress (Inside Plot)

For event-chunked tests, segment progress is shown INSIDE the plot area:

```
┌─ Plot Container (FIXED SIZE) ────────────────────────────────────────────┐
│        [60s ▼]                                                            │
│ ┌────────────────────────────────────────────────────────────────────────│
│ │ THROUGHPUT (auto)          Segment 2/3: "Interference" 65%             │
│ │ Mbps                                                                    │
│ │ 1000 ┤  ████████████████████░░░░░░░░░░░░░░░░░░                         │
│ │      │  ████ populated █████░░░░ testing ░░░░                          │
│ │  800 ┤  ████████████████████░░░░░░░░░░░░░░░░░░                         │
│ │      │                      ▲                                           │
│ │      │                      │ now                                       │
│ │    0 ┼──────────────────────┼──────────────────────────────────────────│
│ └────────────────────────────────────────────────────────────────────────│
└───────────────────────────────────────────────────────────────────────────┘
```

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Plot performance with many data points | Medium | Use canvas rendering, limit history |
| Complex state management | Medium | Use React context for plot state |
| Log overwhelming with data | Low | Collapsible detail sections |
| Auto-mode selects wrong visualization | Low | Algorithm uses clear traffic type categories; edge cases documented |
| Polling misses segment completion | Low | 500ms polling interval with state diffing; segment states are persistent |

## Dependencies

- SOW-034 (Test Methods and Metrics) for segment data structure and API schema
- SOW-033 (Load Test API Alignment) for base API contract
- SOW-031 (Throughput Plot) for existing ThroughputPlot component and container layout
- Threshold configs from profile settings (`ThresholdConfig` from SOW-034)

## Related SOWs

| SOW | Relationship |
|-----|--------------|
| SOW-031 | Provides existing ThroughputPlot component, 50/50 layout, time window dropdown |
| SOW-033 | Provides base API contract with `test_method` field |
| SOW-034 | Provides segment data structure, `ThresholdConfig`, metrics response schema |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-10 | Claude | Initial SOW from brainstorm session |
| 2.0 | 2026-01-10 | Claude | Added Design Constraints section (fixed container, auto-only mode, no new controls), added Data Flow Diagram, added Polling and Segment Detection, added UI Layout mockups, updated dependencies to reference SOW-033 and SOW-034 explicitly |
