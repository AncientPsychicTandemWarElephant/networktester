# SOW-082: Per-Segment Inline Plots

## Overview

Add inline mini-plots below each segment in the SegmentResultsPanel. These plots show detailed timing/quality data for video, lidar, and RS485 traffic that is valuable for post-test analysis.

## Problem Statement

The current SegmentResultsPanel shows only throughput numbers per channel:

```
2. Video + Lidar + RS485                       0:30 → 1:30         ✓ PASS
   ├─ CH 1  Bulk TCP       445.0 Mbps   ✓
   ├─ CH 2  Video 4K       118.5 Mbps   ✓
   ├─ CH 3  Lidar MID360    24.8 Mbps   ✓
   └─ CH 4  RS485           0.1 Mbps    ✓
```

For video, lidar, and RS485 traffic types, throughput alone doesn't tell the full story:
- **Video**: Frame timing jitter, dropped frames, inter-frame intervals
- **Lidar**: Scan completeness, packet loss, timing consistency
- **RS485**: Round-trip times, command success rate, latency distribution

This data IS captured by the backend but not visualized.

## Solution

Add collapsible inline plots below segments that have video/lidar/RS485 traffic:

```
2. Video + Lidar + RS485                       0:30 → 1:30         ✓ PASS
   ├─ CH 1  Bulk TCP       445.0 Mbps   ✓
   ├─ CH 2  Video 4K       118.5 Mbps   ✓
   ├─ CH 3  Lidar MID360    24.8 Mbps   ✓
   └─ CH 4  RS485           0.1 Mbps    ✓

   ┌─ CH 2 Video: Frame Timing ─────────────────────────────────────┐
   │  ▁▂▁▂▁▃▁▂▁▂▁▂▁▂▅▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂▁▂              │
   │  Frames: 1,800  |  Avg jitter: 2.3ms  |  Max: 8.1ms  |  Drops: 0│
   └────────────────────────────────────────────────────────────────┘
```

---

## Requirements

### REQ-1: Sparkline Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/Sparkline.tsx` (CREATE NEW)

Create a lightweight SVG sparkline component:

```typescript
export interface SparklineProps {
  data: number[];              // Values to plot
  width?: number;              // Default 300
  height?: number;             // Default 40
  color?: string;              // Default "rgb(59, 130, 246)" (blue-500)
  highlightMax?: boolean;      // Show max point in red
  className?: string;
}

export function Sparkline({
  data,
  width = 300,
  height = 40,
  color = 'rgb(59, 130, 246)',
  highlightMax = false,
  className = '',
}: SparklineProps): JSX.Element {
  if (!data || data.length === 0) {
    return <div className={`w-full bg-gray-800 rounded ${className}`} style={{ height }} />;
  }

  const max = Math.max(...data);
  const min = Math.min(...data);
  const range = max - min || 1;

  // Generate SVG path
  const points = data.map((v, i) => {
    const x = (i / (data.length - 1)) * width;
    const y = height - ((v - min) / range) * (height - 4) - 2;
    return `${x},${y}`;
  });

  const pathD = `M ${points.join(' L ')}`;

  return (
    <svg
      width={width}
      height={height}
      className={`bg-gray-800 rounded ${className}`}
      data-testid="sparkline"
    >
      <path
        d={pathD}
        fill="none"
        stroke={color}
        strokeWidth="1.5"
      />
      {highlightMax && (
        <circle
          cx={(data.indexOf(max) / (data.length - 1)) * width}
          cy={height - ((max - min) / range) * (height - 4) - 2}
          r="3"
          fill="rgb(239, 68, 68)"
        />
      )}
    </svg>
  );
}
```

### REQ-2: SegmentPlot Metrics Types

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/types.ts`

Add metrics interfaces for inline plot visualization. These are DISTINCT from the existing `VideoMetricsData`, `LidarMetricsData`, `Rs485MetricsData` types in `../Results/` (which are per-test summary metrics). These new types contain time-series data for sparkline plots.

```typescript
// SOW-082: Video plot metrics (frame timing for sparkline)
// Note: Different from VideoMetricsData which is per-test summary
export interface VideoPlotMetrics {
  frameCount: number;
  frameTimings: number[];      // Inter-frame intervals in ms (for sparkline)
  avgJitterMs: number;
  maxJitterMs: number;
  droppedFrames: number;
  targetIntervalMs: number;    // 33.3 for 30fps, 16.7 for 60fps
}

// SOW-082: Lidar plot metrics (scan timing for sparkline)
// Note: Different from LidarMetricsData which is per-test summary
export interface LidarPlotMetrics {
  scanCount: number;
  expectedScans: number;
  scanTimings: number[];       // Interval between scan completions (for sparkline)
  avgIntervalMs: number;
  packetsReceived: number;
  packetsExpected: number;
  packetsLost: number;
  lossPercent: number;
}

// SOW-082: RS485 plot metrics (RTT timeline for sparkline)
// Note: Different from Rs485MetricsData which is per-test summary
export interface Rs485PlotMetrics {
  commandCount: number;
  successCount: number;
  failCount: number;
  rttValues: number[];         // RTT for each command in ms (for sparkline)
  medianRttMs: number;
  p95RttMs: number;
  maxRttMs: number;
  avgRttMs: number;
}

// Union type for segment plot data
export type SegmentPlotData =
  | { type: 'video'; metrics: VideoPlotMetrics }
  | { type: 'lidar'; metrics: LidarPlotMetrics }
  | { type: 'rs485'; metrics: Rs485PlotMetrics }
  | { type: 'bulk'; metrics: null };
```

### REQ-3: VideoPlot Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/VideoPlot.tsx` (CREATE NEW)

```typescript
import { Sparkline } from './Sparkline';
import type { VideoPlotMetrics } from './types';

interface VideoPlotProps {
  channel: string;
  metrics: VideoPlotMetrics;
}

export function VideoPlot({ channel, metrics }: VideoPlotProps) {
  // Calculate jitter values (deviation from target interval)
  const jitterValues = metrics.frameTimings.map(t =>
    Math.abs(t - metrics.targetIntervalMs)
  );

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="video-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Video: Frame Timing
      </div>
      <Sparkline
        data={jitterValues}
        height={40}
        highlightMax={true}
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

### REQ-4: LidarPlot Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LidarPlot.tsx` (CREATE NEW)

```typescript
import { Sparkline } from './Sparkline';
import type { LidarPlotMetrics } from './types';

interface LidarPlotProps {
  channel: string;
  metrics: LidarPlotMetrics;
}

export function LidarPlot({ channel, metrics }: LidarPlotProps) {
  const completionPercent = metrics.expectedScans > 0
    ? (metrics.scanCount / metrics.expectedScans) * 100
    : 100;

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="lidar-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Lidar: Scan Timing
      </div>
      <Sparkline
        data={metrics.scanTimings}
        height={40}
        color="rgb(34, 197, 94)"
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>Scans: <span className="text-white">{metrics.scanCount}/{metrics.expectedScans}</span></span>
        <span>Completion: <span className={completionPercent < 99 ? 'text-yellow-400' : 'text-white'}>
          {completionPercent.toFixed(1)}%
        </span></span>
        <span>Avg interval: <span className="text-white">{metrics.avgIntervalMs.toFixed(1)}ms</span></span>
        <span>Packets lost: <span className={metrics.packetsLost > 0 ? 'text-red-400' : 'text-white'}>
          {metrics.packetsLost}
        </span></span>
      </div>
    </div>
  );
}
```

### REQ-5: Rs485Plot Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/Rs485Plot.tsx` (CREATE NEW)

```typescript
import { Sparkline } from './Sparkline';
import type { Rs485PlotMetrics } from './types';

interface Rs485PlotProps {
  channel: string;
  metrics: Rs485PlotMetrics;
}

export function Rs485Plot({ channel, metrics }: Rs485PlotProps) {
  const successRate = metrics.commandCount > 0
    ? (metrics.successCount / metrics.commandCount) * 100
    : 100;

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="rs485-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} RS485: RTT Timeline
      </div>
      <Sparkline
        data={metrics.rttValues}
        height={40}
        color="rgb(168, 85, 247)"
        highlightMax={true}
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>Commands: <span className="text-white">{metrics.commandCount.toLocaleString()}</span></span>
        <span>Success: <span className={successRate < 100 ? 'text-yellow-400' : 'text-white'}>
          {successRate.toFixed(1)}%
        </span></span>
        <span>Median RTT: <span className="text-white">{metrics.medianRttMs.toFixed(1)}ms</span></span>
        <span>P95: <span className="text-white">{metrics.p95RttMs.toFixed(1)}ms</span></span>
      </div>
    </div>
  );
}
```

### REQ-6: SegmentPlot Router Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentPlot.tsx` (CREATE NEW)

```typescript
import { VideoPlot } from './VideoPlot';
import { LidarPlot } from './LidarPlot';
import { Rs485Plot } from './Rs485Plot';
import type { SegmentPlotData } from './types';

export interface SegmentPlotProps {
  channel: string;
  trafficType: string;
  plotData?: SegmentPlotData;
}

export function SegmentPlot({ channel, trafficType, plotData }: SegmentPlotProps) {
  if (!plotData || plotData.type === 'bulk' || !plotData.metrics) {
    return null;
  }

  const lowerType = trafficType.toLowerCase();

  if (lowerType.includes('video') && plotData.type === 'video') {
    return <VideoPlot channel={channel} metrics={plotData.metrics} />;
  }

  if (lowerType.includes('lidar') && plotData.type === 'lidar') {
    return <LidarPlot channel={channel} metrics={plotData.metrics} />;
  }

  if (lowerType.includes('rs485') && plotData.type === 'rs485') {
    return <Rs485Plot channel={channel} metrics={plotData.metrics} />;
  }

  return null;
}
```

### REQ-7: Extend ChannelResult Type

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx`

Add optional metrics field to ChannelResult:

```typescript
import type { SegmentPlotData } from './types';

interface ChannelResult {
  channel: string;
  trafficType: string;
  throughputMbps: number;
  status: 'pass' | 'fail';
  failureReason?: string;
  plotData?: SegmentPlotData;  // NEW: Optional detailed metrics
}
```

### REQ-8: Render Plots in SegmentResultsPanel

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx`

**Step 1: Add import** at top of file (after line 3):
```typescript
import { SegmentPlot } from './SegmentPlot';
```

**Step 2: Add plot rendering** inside the segment map, after the segment subtotal div (after line 142, before the closing `</div>` of the segment):

```tsx
{/* SOW-082: Per-channel inline plots for video/lidar/rs485 */}
{segment.channels
  .filter(ch => ch.plotData && ch.plotData.type !== 'bulk')
  .map(ch => (
    <SegmentPlot
      key={`${segment.index}-${ch.channel}-plot`}
      channel={ch.channel}
      trafficType={ch.trafficType}
      plotData={ch.plotData}
    />
  ))
}
```

### REQ-9: Export Components

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/index.ts`

Add exports:

```typescript
export { Sparkline, type SparklineProps } from './Sparkline';
export { VideoPlot } from './VideoPlot';
export { LidarPlot } from './LidarPlot';
export { Rs485Plot } from './Rs485Plot';
export { SegmentPlot, type SegmentPlotProps } from './SegmentPlot';
export type {
  VideoPlotMetrics,
  LidarPlotMetrics,
  Rs485PlotMetrics,
  SegmentPlotData
} from './types';
```

---

## Test IDs

| Element | Test ID |
|---------|---------|
| Sparkline SVG | `sparkline` |
| Video plot container | `video-plot` |
| Lidar plot container | `lidar-plot` |
| RS485 plot container | `rs485-plot` |

---

## Files to Create

| File | Description |
|------|-------------|
| `Sparkline.tsx` | Reusable SVG sparkline component |
| `VideoPlot.tsx` | Video frame timing visualization |
| `LidarPlot.tsx` | Lidar scan timing visualization |
| `Rs485Plot.tsx` | RS485 RTT timeline visualization |
| `SegmentPlot.tsx` | Router component for traffic type |

## Files to Modify

| File | Changes |
|------|---------|
| `types.ts` | Add metrics interfaces |
| `SegmentResultsPanel.tsx` | Add plotData to ChannelResult, render SegmentPlot |
| `index.ts` | Add exports |

---

## Acceptance Criteria

1. [ ] Sparkline.tsx renders SVG path from data array
2. [ ] VideoPlot shows frame timing sparkline with jitter stats
3. [ ] LidarPlot shows scan timing sparkline with completion stats
4. [ ] Rs485Plot shows RTT timeline with latency stats
5. [ ] SegmentPlot routes to correct component based on traffic type
6. [ ] Plots render inline below segments in SegmentResultsPanel
7. [ ] Bulk TCP/UDP channels show no plot (returns null)
8. [ ] All metrics interfaces defined in types.ts
9. [ ] All components exported from index.ts
10. [ ] Build succeeds with no TypeScript errors

---

## Backend Requirement (Out of Scope)

**Note:** This SOW covers frontend visualization only. The backend must provide `plotData` in the segment results for plots to appear. If backend doesn't return this data, plots simply won't render (graceful degradation).

Future SOW may be needed for:
- Backend: Capture and store frame timing data
- Backend: Include plotData in load test results API response

---

## Testing

1. Build: `cd packages/kiosk-ui && npm run build`
2. Create mock segment data with plotData populated
3. Render SegmentResultsPanel with mock data
4. Verify plots appear for video/lidar/rs485 channels
5. Verify no plots for bulk-tcp channels

---

## Priority

Low - Enhancement feature, requires backend data support.

## Dependencies

- SOW-079 Part F (SegmentResultsPanel) - Already implemented

## Estimated Effort

3-4 hours (frontend only, excludes backend data population)

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-16 | Claude | Initial SOW |
| 1.1 | 2026-01-16 | Claude | Fixed: Added `export` to SparklineProps interface, added `export` to SegmentPlotProps interface, fixed dynamic Tailwind class to use inline style |
| 1.2 | 2026-01-16 | Claude | Renamed types to avoid confusion with existing *MetricsData types: VideoPlotMetrics, LidarPlotMetrics, Rs485PlotMetrics, SegmentPlotData. Renamed field from metricsData to plotData. Added precise line references for REQ-8. |
