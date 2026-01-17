# SOW-072: Split TX/RX Plot Integration

## Overview

Integrate the SplitThroughputPlot component (created in SOW-070) into the LoadTest page, replacing the current single ThroughputPlot with the new dual TX/RX visualization.

## Problem Statement

1. **Component Not Wired**: SplitThroughputPlot.tsx exists but is not connected to the LoadTest page
2. **Data Flow Missing**: The component needs txData, rxData, and rxStates - these need to be derived from existing data sources
3. **Feature Parity**: Need to ensure all existing ThroughputPlot functionality is preserved or mapped to the new component

## Requirements

### REQ-1: Replace ThroughputPlot with SplitThroughputPlot

**Location:** `src/pages/LoadTest/index.tsx`

**Current:**
```tsx
<ThroughputPlot
  channelMetrics={channelMetrics}
  history={throughputHistory}
  metricsHistory={metricsHistory}
  events={events}
  elapsed={elapsed}
  mode={plotMode}
  rxMetrics={rxMetrics}
  showRxOverlay={showRxOverlay}
/>
```

**New:**
```tsx
<SplitThroughputPlot
  txData={txData}
  rxData={rxData}
  rxStates={rxStates}
  events={events}
  channels={activeChannels}
  trafficType={primaryTrafficType}
  elapsed={elapsed}
  isConnected={isConnected}
  isPingOnly={isPingOnly}
/>
```

### REQ-2: Data Transformation - TX Data

Convert existing `throughputHistory` to `SplitPlotDataPoint[]` format:

```typescript
// In useTestEngine or LoadTest page
const txData: SplitPlotDataPoint[] = useMemo(() => {
  const points: SplitPlotDataPoint[] = [];

  throughputHistory.forEach(entry => {
    Object.entries(entry.values).forEach(([channel, value]) => {
      points.push({
        timestamp: entry.timestamp,
        channel,
        value,
      });
    });
  });

  return points;
}, [throughputHistory]);
```

### REQ-3: Data Transformation - RX Data

Convert existing `rxMetrics` to `SplitPlotDataPoint[]` format:

```typescript
// rxMetrics has structure: Record<string, RxChannelMetrics>
// RxChannelMetrics has intervals: RxInterval[]

const rxData: SplitPlotDataPoint[] = useMemo(() => {
  if (!rxMetrics) return [];

  const points: SplitPlotDataPoint[] = [];

  Object.entries(rxMetrics).forEach(([channel, metrics]) => {
    metrics.intervals?.forEach(interval => {
      // Convert interval start time to timestamp
      // interval.start is in seconds from segment start
      const timestamp = segmentStartTime + interval.start * 1000;

      points.push({
        timestamp,
        channel,
        value: interval.throughput_mbps,
      });
    });
  });

  return points;
}, [rxMetrics, segmentStartTime]);
```

### REQ-4: RX Data States

Track RX data availability per segment:

```typescript
interface RxDataState {
  segmentIndex: number;
  startTime: number;  // Wall-clock timestamp
  endTime: number;
  state: 'waiting' | 'fetching' | 'available' | 'timeout';
  data?: SplitPlotDataPoint[];
}

// State management in useTestEngine
const [rxStates, setRxStates] = useState<RxDataState[]>([]);

// Update states based on segment transitions
useEffect(() => {
  if (currentSegmentIndex > 0) {
    // Previous segment completed - start fetching
    setRxStates(prev => prev.map((s, i) =>
      i === currentSegmentIndex - 1
        ? { ...s, state: 'fetching' }
        : s
    ));
  }
}, [currentSegmentIndex]);

// When RX data arrives
useEffect(() => {
  if (rxMetrics) {
    setRxStates(prev => prev.map((s, i) =>
      i === currentSegmentIndex - 1
        ? { ...s, state: 'available', data: convertRxMetrics(rxMetrics) }
        : s
    ));
  }
}, [rxMetrics]);
```

### REQ-5: Determine Primary Traffic Type

For Y-axis label, determine the primary traffic type from active channels:

```typescript
const primaryTrafficType = useMemo(() => {
  // Get first non-off, non-ping traffic type
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off' && c.trafficType !== 'ping')
    .map(c => c.trafficType);

  return activeTypes[0] || 'bulk-tcp';  // Default to bulk
}, [channelConfigs]);
```

### REQ-6: Ping-Only Detection

Detect when all channels are ping-only:

```typescript
const isPingOnly = useMemo(() => {
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.trafficType);

  return activeTypes.length > 0 && activeTypes.every(t => t === 'ping');
}, [channelConfigs]);
```

### REQ-7: Active Channels List

Provide list of active channel names:

```typescript
const activeChannels = useMemo(() => {
  return channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.channel);
}, [channelConfigs]);
```

### REQ-8: Connection Status

Pass connection status for error overlay:

```typescript
// From useTestEngine or WebSocket status
const isConnected = connectionStatus === 'connected';
```

### REQ-9: Backward Compatibility

During transition, support both plot types via feature flag:

```typescript
// In Settings or environment
const USE_SPLIT_PLOT = true;  // Toggle for testing

// In LoadTest page
{USE_SPLIT_PLOT ? (
  <SplitThroughputPlot
    txData={txData}
    rxData={rxData}
    // ... other props
  />
) : (
  <ThroughputPlot
    // ... existing props
  />
)}
```

### REQ-10: Height Consistency

Ensure split plot maintains same visual height as original:

```typescript
// Original ThroughputPlot height: 280px (from constants)
// SplitThroughputPlot default height: 280px

<SplitThroughputPlot
  height={280}
  // ... other props
/>
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        useTestEngine                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  throughputHistory ──────────────────────► txData                │
│  (ThroughputDataPoint[])                   (SplitPlotDataPoint[])│
│                                                                  │
│  rxMetrics ──────────────────────────────► rxData                │
│  (Record<string, RxChannelMetrics>)        (SplitPlotDataPoint[])│
│                                                                  │
│  testState + segmentIndex ───────────────► rxStates              │
│                                            (RxDataState[])       │
│                                                                  │
│  channelConfigs ─────────────────────────► activeChannels        │
│                                            primaryTrafficType    │
│                                            isPingOnly            │
│                                                                  │
│  connectionStatus ───────────────────────► isConnected           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     SplitThroughputPlot                          │
│                                                                  │
│  Props:                                                          │
│  - txData: SplitPlotDataPoint[]                                  │
│  - rxData: SplitPlotDataPoint[]                                  │
│  - rxStates: RxDataState[]                                       │
│  - events: TimelineEvent[]                                       │
│  - channels: string[]                                            │
│  - trafficType: string                                           │
│  - elapsed: number                                               │
│  - isConnected: boolean                                          │
│  - isPingOnly: boolean                                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Implementation Steps

1. **Add data transformation hooks** in `useTestEngine.ts`:
   - `useTxData(throughputHistory)` → `SplitPlotDataPoint[]`
   - `useRxData(rxMetrics, segmentStartTime)` → `SplitPlotDataPoint[]`
   - `useRxStates(testState, segmentIndex)` → `RxDataState[]`

2. **Add derived values** in LoadTest page:
   - `primaryTrafficType`
   - `isPingOnly`
   - `activeChannels`

3. **Replace ThroughputPlot** with SplitThroughputPlot in JSX

4. **Test with various profiles**:
   - Bulk TCP (throughput mode)
   - Video (quality mode)
   - Lidar (packet rate)
   - RS485 (command rate)
   - Ping (inactive state)
   - Mixed traffic

5. **Remove old ThroughputPlot** (after validation)

## Test IDs

Existing test IDs from SplitThroughputPlot:
- `split-plot-container`
- `split-plot-window-button`
- `split-plot-window-dropdown`

## Acceptance Criteria

1. [ ] SplitThroughputPlot renders in LoadTest page
2. [ ] TX data displays correctly from throughputHistory
3. [ ] RX data displays when available from rxMetrics
4. [ ] Delta line appears when both TX and RX data exist
5. [ ] Y-axis label matches primary traffic type
6. [ ] Ping-only profiles show inactive state
7. [ ] Connection lost shows error overlay
8. [ ] Event markers display with correct status colors
9. [ ] Time window dropdown functions correctly
10. [ ] Plot height matches original (280px)
11. [ ] Performance acceptable with Matrix Sweep profile (72 events)

## Files to Modify

| File | Changes |
|------|---------|
| `src/pages/LoadTest/index.tsx` | Replace ThroughputPlot with SplitThroughputPlot |
| `src/components/TestPage/hooks/useTestEngine.ts` | Add data transformation hooks |
| `src/components/LoadTest/index.ts` | Export SplitThroughputPlot |

## Dependencies

- SOW-070: Split TX/RX Plot Design (component implemented)
- SOW-055: RX Data Overlay (existing rxMetrics data source)

## Priority

High - Completes the split plot visualization feature.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
