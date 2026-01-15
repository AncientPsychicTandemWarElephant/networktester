# SOW-070: Split TX/RX Plot Design

## Overview

Replace the single throughput plot with a split dual-plot layout showing transmit (TX) data on top and receive (RX) data on bottom. This provides clearer visualization of bidirectional traffic and makes packet loss immediately visible.

## Problem Statement

1. **Single Plot Confusion**: Current plot mixes TX and RX data, making it hard to see the relationship between sent and received traffic.

2. **Loss Not Obvious**: Packet/frame loss is only visible in summary stats, not visually on the plot.

3. **RX Data Delayed**: Receive data arrives after segment completion (deferred analysis), but current plot doesn't clearly show this delay.

4. **Mixed Traffic Types**: Different traffic types (iperf3, video, lidar, RS485) have different units, making a unified plot confusing.

## Requirements

### REQ-1: Split Plot Layout

**Structure:**
```
┌─────────────────────────────────────────────────────────────────────────┐
│ TX (Transmit)                                              Delta (loss)│
│ ▲ Y-axis (auto-scale)                                              ▲   │
│ │                                                                  │   │
│ │    [TX data lines - solid, no dots]                              │   │
│ │                         ·····delta (dashed)·····                 │   │
│ │                                                                  │   │
├─┼──────────────────────────────────────────────────────────────────┼───┤
│ RX (Receive)                                                           │
│ ▲ Y-axis (auto-scale independently)                                    │
│ │                                                                      │
│ │    [RX data lines - solid, no dots]                                  │
│ │    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░                                   │
│ │    ░░░ Fetching data ░░░░░░░░░░░░░                                   │
│ │                                                                      │
├─┴──────────────────────────────────────────────────────────────────────┤
│    -120        -90         -60         -30           0    (Shared X)   │
└────────────────────────────────────────────────────────────────────────┘
```

**Specifications:**
| Aspect | Value |
|--------|-------|
| Height ratio | 50/50 split |
| X-axis | Shared, displayed at bottom only |
| Y-axis (TX) | Left side, auto-scale |
| Y-axis (RX) | Left side, auto-scale independently |
| Y-axis (Delta) | Right side of TX plot, scaled for small values |
| Gap between plots | 8px (solid line separator) |

### REQ-2: Axis Behavior

**X-Axis (Time):**
- Shared between both plots
- Locked scrolling (always same time window)
- Displayed only at bottom to save vertical space

**Y-Axis Scaling:**
- Each plot auto-scales INDEPENDENTLY (not matched)
- Rationale: Independent scales show detail better in each plot; loss is shown by delta line
- Minimum Y-axis range: 10 units (prevents excessive zoom on low-variance data)
- Maximum Y-axis: 120% of max data value (gives headroom)

**Delta Y-Axis:**
- Positioned on right side of TX plot
- Scale: 0 to 10% of TX Y-axis max (biased for small differences)
- If delta exceeds scale, clamp to top of axis

### REQ-3: Line Styling

**Data Lines:**
| Property | Value |
|----------|-------|
| Style | Solid lines |
| Dots | None (removed - too cluttered with multiple channels) |
| Width | 2px |
| Colors | Same color per channel on both TX and RX plots |

**Delta Line (Aggregate):**
| Property | Value |
|----------|-------|
| Style | Dashed (4px dash, 4px gap) |
| Color | Purple (`#a855f7`) - distinct from channel colors |
| Calculation | SUM(TX all channels) - SUM(RX all channels) |
| Visibility | Only shown when RX data exists for ALL active channels at that timestamp |
| Negative values | Allowed (shows buffered data arriving late) |
| Display timing | Appears within 500ms of RX data availability |

**Note:** Single aggregate delta line (not per-channel) for simplicity. Per-channel loss can be computed from the data but is not visualized on the plot.

### REQ-4: Event Markers

**Behavior:**
- Vertical lines span BOTH plots (full height from top of TX to bottom of RX)
- Event label displayed only at TOP of TX plot (rotated -90°)
- Same color coding as SOW-069 (pending=gray, active=blue, completed=green)

**Implementation:**
```typescript
// Event marker spans both canvases
function drawEventMarker(event: TimelineEvent, x: number, status: EventStatus) {
  const color = EVENT_STATUS_COLORS[status];

  // Draw on TX canvas (full height)
  txCtx.strokeStyle = color;
  txCtx.lineWidth = status === 'active' ? 2 : 1;
  txCtx.setLineDash(status === 'active' ? [] : [4, 4]);
  txCtx.beginPath();
  txCtx.moveTo(x, 0);
  txCtx.lineTo(x, txCanvas.height);
  txCtx.stroke();

  // Draw on RX canvas (full height)
  rxCtx.strokeStyle = color;
  rxCtx.lineWidth = status === 'active' ? 2 : 1;
  rxCtx.setLineDash(status === 'active' ? [] : [4, 4]);
  rxCtx.beginPath();
  rxCtx.moveTo(x, 0);
  rxCtx.lineTo(x, rxCanvas.height);
  rxCtx.stroke();

  // Label only on TX canvas at top
  drawEventLabel(txCtx, event.name, x, PADDING.top);
}
```

### REQ-5: RX Data States

Since RX data is deferred (arrives after segment completes), show clear visual states:

**State 1: Waiting for Data**
- Before segment completes
- Show text: "Waiting for data..." (centered in region)
- Text color: `#9ca3af` (gray-400)
- No lines drawn in that time region

**State 2: Fetching Data**
- During cooldown/fetch period (minimum display: 1 second)
- Show grey blocked-out area with text: "Fetching data"
- Grey color: `rgba(107, 114, 128, 0.3)` (semi-transparent)
- Text color: `rgba(255, 255, 255, 0.8)`

**State 3: Data Available**
- After fetch completes
- Draw RX data lines normally
- Calculate and show delta on TX plot

```typescript
interface RxDataState {
  segmentIndex: number;
  startTime: number;
  endTime: number;
  state: 'waiting' | 'fetching' | 'available';
  data?: DataPoint[];
}
```

### REQ-6: Traffic Type Units

Each traffic type uses native units for authenticity:

| Traffic Type | TX Units | RX Units | Y-Axis Label |
|--------------|----------|----------|--------------|
| iperf3 (UDP) | Mbps | Mbps | "Throughput (Mbps)" |
| Video | frames/sec | frames/sec | "Frame Rate (fps)" |
| Lidar | packets/sec | packets/sec | "Packet Rate (pkt/s)" |
| RS485 | commands/sec | responses/sec | "Command Rate (cmd/s)" |
| Ping | (inactive) | (inactive) | N/A |

**Y-Axis Label Updates:**
- Label changes within 100ms of traffic type change
- If mixed traffic types in profile, use primary type's label (first non-ping traffic type)
- Plot title shows: "TX (Transmit)" and "RX (Receive)"

### REQ-7: Ping Handling

For ping traffic type:
- TX plot: Inactive state
- RX plot: Inactive state
- Ping results shown in summary table only (latency, loss %)

**Inactive State Styling:**
| Property | Value |
|----------|-------|
| Background | `rgba(55, 65, 81, 0.5)` (darker semi-transparent) |
| Text | "N/A - Ping" centered |
| Text color | `#9ca3af` (gray-400) |
| Text size | 14px sans-serif |
| Grid lines | Not drawn |

### REQ-8: Channel Colors

**Requirement:** Same color per channel across both plots.

```typescript
const CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3b82f6', // Blue
  'CH 2': '#22c55e', // Green
  'CH 3': '#f59e0b', // Amber
  'CH 4': '#ef4444', // Red
};

// Delta line uses distinct color
const DELTA_COLOR = '#a855f7'; // Purple
```

### REQ-9: No Legend (Space Saving)

- No separate legend component
- Users correlate colors to channel table above plot
- Channel labels NOT shown on plot lines (too cluttered)

### REQ-10: Error States

**TX Data Error (stream fails mid-test):**
- Show last valid data point for 5 seconds
- Then show "TX Data Error" text overlay
- Line continues as dashed red from last valid point
- Test ID: `split-plot-tx-error`

**RX Fetch Timeout:**
- After 30 seconds of "Fetching data" state, show "Fetch Timeout"
- Overlay color changes to: `rgba(239, 68, 68, 0.3)` (red tint)
- Test ID: `split-plot-rx-timeout-{segmentIndex}`

**Network Disconnection:**
- Detected via useTestEngine connection status
- Both plots show "Connection Lost" overlay (full plot coverage)
- Overlay color: `rgba(239, 68, 68, 0.4)` (red tint)
- Test ID: `split-plot-connection-lost`

### REQ-11: Performance Requirements

| Aspect | Requirement |
|--------|-------------|
| Max visible data points | 1000 per canvas (downsample if exceeded) |
| Render throttling | Maximum 30 FPS using requestAnimationFrame |
| Memory limit | Prune history older than 5 minutes from memory |
| Point culling | Skip rendering points closer than 2px apart |
| Canvas clearing | Use clearRect only on dirty regions when possible |

**Downsampling Strategy:**
When data points exceed 1000, use LTTB (Largest Triangle Three Buckets) algorithm to preserve visual fidelity while reducing point count.

## UI Mockup

```
┌─────────────────────────────────────────────────────────────────────────┐
│ TX (Transmit)                                              Delta (Mbps)│
│ ▲ Mbps                                                              ▲  │
│ │                     ┊Event A    ┊Event B                          │  │
│100├─────────────────────┊───────────┊─────────────────────────────  10 │
│   │      ╭─────────────╮┊           ┊    ╭──────────╮                  │
│ 80├──────┤ CH1 (blue)  ├┊───────────┊────┤          ├──────────────  8 │
│   │      ╰─────────────╯┊    ╭──────┊────╯          │                  │
│ 60├─────────────────────┊────┤ CH2  ┊               │───────────────  6 │
│   │      (green)        ┊    ╰──────┊───────────────╯   ·····delta     │
│ 40├─────────────────────┊───────────┊·····················(purple)──  4 │
│   │                     ┊           ┊                                  │
│ 20├─────────────────────┊───────────┊───────────────────────────────  2 │
│   │                     ┊           ┊                                  │
│  0├─────────────────────┊───────────┊───────────────────────────────  0 │
├───┴─────────────────────┴───────────┴───────────────────────────────┴──┤
│ RX (Receive)                                                           │
│ ▲ Mbps                  ┊           ┊                                  │
│100├─────────────────────┊───────────┊──────────────────────────────────│
│   │      ╭─────────────╮┊           ┊    ╭──────────╮                  │
│ 80├──────┤ CH1 (blue)  ├┊───────────┊────┤          ├──────────────────│
│   │      ╰─────────────╯┊    ╭──────┊────╯          │                  │
│ 60├─────────────────────┊────┤ CH2  ┊               │──────────────────│
│   │      (green)        ┊    ╰──────┊───────────────╯                  │
│ 40├─────────────────────┊───────────┊──────────────────────────────────│
│   │ ░░░░░░░░░░░░░░░░░░░ ┊           ┊                                  │
│ 20├─░░ Fetching data ░░─┊───────────┊──────────────────────────────────│
│   │ ░░░░░░░░░░░░░░░░░░░ ┊           ┊                                  │
│  0├─────────────────────┊───────────┊──────────────────────────────────│
├───┴─────────────────────┴───────────┴──────────────────────────────────┤
│    -120        -90         -60         -30           0    (Shared X)   │
└────────────────────────────────────────────────────────────────────────┘
```

## Technical Implementation

### Component Structure

```typescript
// New split plot component
interface SplitPlotProps {
  txData: DataPoint[];
  rxData: DataPoint[];
  rxState: RxDataState[];  // Per-segment RX state
  events: TimelineEvent[];
  channels: string[];
  trafficType: TrafficType;
  timeWindow: { start: number; end: number };
  isConnected: boolean;  // For connection lost detection
}

function SplitThroughputPlot({
  txData,
  rxData,
  rxState,
  events,
  channels,
  trafficType,
  timeWindow,
  isConnected,
}: SplitPlotProps) {
  const txCanvasRef = useRef<HTMLCanvasElement>(null);
  const rxCanvasRef = useRef<HTMLCanvasElement>(null);

  // Shared X-axis calculation
  const xScale = useMemo(() => calculateXScale(timeWindow), [timeWindow]);

  // Independent Y-axis calculations
  const txYScale = useMemo(() => calculateYScale(txData, 10), [txData]);
  const rxYScale = useMemo(() => calculateYScale(rxData, 10), [rxData]);
  const deltaYScale = useMemo(() => ({
    min: 0,
    max: Math.max(10, txYScale.max * 0.1),  // 10% of TX max
  }), [txYScale]);

  // ... rendering logic
}
```

### Data Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ useTestEngine   │────>│ metricsHistory  │────>│ SplitPlot       │
│ (real-time TX)  │     │ (combined data) │     │ (visualization) │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              ▲
┌─────────────────┐           │
│ Segment Results │───────────┘
│ (deferred RX)   │
└─────────────────┘
```

### Delta Calculation (Aggregate)

```typescript
function calculateAggregateDelta(
  txData: DataPoint[],
  rxData: DataPoint[],
  channels: string[]
): DeltaPoint[] {
  const delta: DeltaPoint[] = [];

  // Group data by timestamp
  const txByTime = groupByTimestamp(txData);
  const rxByTime = groupByTimestamp(rxData);

  for (const [timestamp, txPoints] of txByTime) {
    const rxPoints = rxByTime.get(timestamp);

    // Only calculate delta if ALL channels have RX data
    if (!rxPoints || !channels.every(ch =>
      rxPoints.some(p => p.channel === ch)
    )) {
      continue;
    }

    const txSum = txPoints.reduce((sum, p) => sum + p.value, 0);
    const rxSum = rxPoints.reduce((sum, p) => sum + p.value, 0);

    delta.push({
      timestamp,
      value: txSum - rxSum,  // Positive = loss
    });
  }

  return delta;
}
```

### Fetching Data Overlay

```typescript
function drawFetchingOverlay(
  ctx: CanvasRenderingContext2D,
  startX: number,
  endX: number,
  height: number,
  state: 'waiting' | 'fetching' | 'timeout'
) {
  const colors = {
    waiting: 'rgba(107, 114, 128, 0.2)',
    fetching: 'rgba(107, 114, 128, 0.3)',
    timeout: 'rgba(239, 68, 68, 0.3)',
  };

  const labels = {
    waiting: 'Waiting for data...',
    fetching: 'Fetching data',
    timeout: 'Fetch Timeout',
  };

  // Semi-transparent overlay
  ctx.fillStyle = colors[state];
  ctx.fillRect(startX, 0, endX - startX, height);

  // Label text
  ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
  ctx.font = '14px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(labels[state], (startX + endX) / 2, height / 2);
}
```

## Test IDs

| Element | Test ID |
|---------|---------|
| Split plot container | `split-plot-container` |
| TX plot canvas | `split-plot-tx-canvas` |
| RX plot canvas | `split-plot-rx-canvas` |
| TX Y-axis label | `split-plot-tx-ylabel` |
| RX Y-axis label | `split-plot-rx-ylabel` |
| Delta Y-axis label | `split-plot-delta-ylabel` |
| Delta line | `split-plot-delta-line` |
| Shared X-axis | `split-plot-xaxis` |
| Event marker (by index) | `split-plot-event-{eventIndex}` |
| Waiting overlay | `split-plot-waiting-{segmentIndex}` |
| Fetching overlay | `split-plot-fetching-{segmentIndex}` |
| Timeout overlay | `split-plot-rx-timeout-{segmentIndex}` |
| TX error overlay | `split-plot-tx-error` |
| Connection lost overlay | `split-plot-connection-lost` |
| Ping inactive (TX) | `split-plot-ping-inactive-tx` |
| Ping inactive (RX) | `split-plot-ping-inactive-rx` |
| Time window button | `split-plot-window-button` |
| Time window dropdown | `split-plot-window-dropdown` |

## Acceptance Criteria

1. [ ] Plot splits into TX (top) and RX (bottom) at 50/50 ratio with 8px gap
2. [ ] X-axis shared at bottom, Y-axes independent per plot
3. [ ] Aggregate delta line (dashed purple) shown on TX plot with right Y-axis
4. [ ] Delta appears within 500ms of RX data availability
5. [ ] Delta only appears when ALL active channels have RX data
6. [ ] Event markers span both plots, label at top only
7. [ ] Lines are solid 2px without dots
8. [ ] Same channel color on both TX and RX plots
9. [ ] "Waiting for data" shown before segment completes
10. [ ] Grey "Fetching data" overlay shown during RX fetch period (min 1 sec)
11. [ ] "Fetch Timeout" shown after 30 seconds of fetching
12. [ ] Y-axis labels change within 100ms of traffic type change
13. [ ] Ping traffic shows both plots inactive with "N/A - Ping"
14. [ ] Connection lost shows red overlay on both plots
15. [ ] No legend - users reference channel table
16. [ ] Performance: renders at 30 FPS with up to 1000 data points

## Files to Modify

| File | Changes |
|------|---------|
| `src/components/LoadTest/ThroughputPlot.tsx` | Replace with SplitThroughputPlot |
| `src/components/LoadTest/SplitThroughputPlot.tsx` | New component |
| `src/components/LoadTest/plotUtils.ts` | Add delta calculation, overlay drawing, LTTB downsampling |
| `src/components/LoadTest/types.ts` | Add RxDataState, SplitPlotProps |
| `src/types/plotMetrics.ts` | Add traffic type unit mappings |

## Dependencies

- SOW-052: Video Per-Second Metrics (RX data source)
- SOW-055: RX Data Overlay (deferred analysis pattern)
- SOW-056: Lidar Per-Second Metrics (RX data source)
- SOW-069: Timeline Scroll & Event Status (event marker colors)

## Deferred Items

- **RTT Latency Visualization**: RS485 round-trip time will be shown in results report, not on plot
- **Mixed Traffic Type Handling**: If a profile has multiple traffic types, use primary type's units
- **Per-Channel Delta Lines**: Could be added later; current implementation shows aggregate only

## Priority

High - Significantly improves data visualization and user understanding of test results.

## Implementation Notes

### v1.2 Implementation Status

**Implemented:**
- ✅ SplitThroughputPlot.tsx - New component with TX/RX split layout
- ✅ plotUtils.ts - Helper functions (LTTB downsampling, delta calculation, overlays)
- ✅ 50/50 vertical split with 8px gap
- ✅ Shared X-axis at bottom
- ✅ Independent Y-axis auto-scaling per plot
- ✅ Aggregate delta line (dashed purple) on TX plot
- ✅ Event markers spanning both plots with status colors
- ✅ RX data state overlays (waiting, fetching, timeout)
- ✅ Ping inactive state handling
- ✅ Connection lost error overlay
- ✅ 30 FPS render throttling with requestAnimationFrame
- ✅ LTTB downsampling for 1000+ data points
- ✅ Traffic type-specific Y-axis labels
- ✅ Time window dropdown selector

**Integration Required:**
- ⚠️ Component created but not yet wired into LoadTest page
- ⚠️ Needs data flow from useTestEngine to provide txData/rxData
- ⚠️ Needs rxStates from deferred analysis system

**Files Created/Modified:**
- `src/components/LoadTest/SplitThroughputPlot.tsx` - New component
- `src/components/LoadTest/plotUtils.ts` - Added SOW-070 utilities

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW from brainstorming session |
| 1.1 | 2026-01-15 | Claude | Fixed issues from architect review: clarified aggregate delta (not per-channel), specified Y-axis scaling details, added error states (REQ-10), added performance requirements (REQ-11), completed test IDs, specified ping inactive styling, fixed gap to exact 8px |
| 1.2 | 2026-01-15 | Claude | Implementation: Created SplitThroughputPlot.tsx component and plotUtils.ts helpers. All visual features implemented. Integration with LoadTest page deferred. |
