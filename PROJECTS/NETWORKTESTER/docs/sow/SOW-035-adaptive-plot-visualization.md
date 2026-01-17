# SOW-035: Adaptive Plot Visualization (Revised)

## Overview

**Status**: NOT STARTED
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Frontend (ThroughputPlot, useThroughputHistory, useTestEngine)
**Dependencies**: SOW-034 (Test Methods), SOW-049 (API Alignment)

## Problem Statement

The current ThroughputPlot component only displays throughput (Mbps) on a fixed 0-1000 Mbps scale. This works well for bulk TCP/UDP tests but provides limited value for:

1. **Video Tests**: Throughput is fixed (8-40 Mbps). The interesting metrics are jitter, packet loss, and frame loss.
2. **Lidar Tests**: Throughput is fixed (7-40 Mbps). The interesting metrics are packet loss, out-of-order percentage, and scan integrity.
3. **RS485 Tests**: Throughput is negligible (~kbps). The only interesting metric is RTT latency.
4. **Segment Progress**: During event-chunked tests, the plot doesn't show segment boundaries or testing state clearly.

## Current State Analysis

### What We Have

**ThroughputPlot.tsx** (339 lines):
- Canvas-based line chart
- Fixed Y-axis: 0-1000 Mbps
- Time window selector: 5s, 10s, 30s, 60s, 120s, 300s
- Per-channel color-coded lines with data point markers
- Stored window preference in localStorage

**useThroughputHistory.ts**:
- Simple hook storing `{ timestamp, values: Record<string, number> }` (throughput only)
- Pruning based on window size

**Backend Metrics Available** (from `load_test.py`):

| Traffic Type | Available Metrics |
|--------------|-------------------|
| bulk-tcp/udp | throughputMbps, status |
| video-* | throughputMbps, frameLossPercent, decodeErrors, ptsGaps |
| lidar-* | throughputMbps, lossPercent, outOfOrderPercent, scanLossPercent |
| rs485-* | throughputMbps (~0), rttAvgMs, rttP95Ms, jitterMs, successRatePercent |

**Key insight**: The backend already provides all the metrics we need. The frontend just needs to display them appropriately.

## Requirements

### REQ-1: Traffic-Aware Plot Mode Selection

The plot automatically selects the best visualization mode based on active traffic types.

#### 1.1 Mode Detection Logic

```typescript
type PlotMode = 'throughput' | 'quality' | 'latency';

function detectPlotMode(channelConfigs: ChannelConfig[]): PlotMode {
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.trafficType);

  if (activeTypes.length === 0) return 'throughput';

  // Categorize
  const hasRS485 = activeTypes.some(t => t.startsWith('rs485-'));
  const hasBulk = activeTypes.some(t => t.startsWith('bulk-'));
  const hasVideo = activeTypes.some(t => t.startsWith('video-'));
  const hasLidar = activeTypes.some(t => t.startsWith('lidar-'));

  // Pure RS485 → Latency mode (RTT is the only meaningful metric)
  if (hasRS485 && !hasBulk && !hasVideo && !hasLidar) {
    return 'latency';
  }

  // Pure video/lidar → Quality mode (jitter/loss matters more than throughput)
  if ((hasVideo || hasLidar) && !hasBulk) {
    return 'quality';
  }

  // Has bulk traffic → Throughput mode (even if mixed with video/lidar)
  return 'throughput';
}
```

**Rationale**: When bulk traffic is present, throughput is the primary concern because bulk tests push to MAX bandwidth. Video/lidar have fixed, low bandwidth targets, so quality metrics become more important.

#### 1.2 Mixed Traffic Handling

When mixing bulk traffic with video/lidar in the same event (e.g., CH1: video-4k30, CH2: bulk-tcp):

| Configuration | Plot Mode | Justification |
|---------------|-----------|---------------|
| bulk + video | throughput | Bulk is the stress component; video quality available in ChannelStatusTable |
| bulk + lidar | throughput | Bulk is the stress component; lidar quality available in ChannelStatusTable |
| bulk + rs485 | throughput | RS485 bandwidth is negligible; RTT visible in segment results |
| video + lidar | quality | Both are quality-focused; show loss/jitter for all |
| video + rs485 | quality | Video dominates visually; RS485 RTT in segment results |
| lidar + rs485 | quality | Lidar dominates visually; RS485 RTT in segment results |

**Design Decision**: We intentionally do NOT implement a "combined" dual-Y-axis mode because:
1. It adds significant visual complexity
2. Comparing different scales (Mbps vs ms vs %) on one chart is confusing
3. The ChannelStatusTable already shows per-channel quality metrics
4. Segment results contain full metrics for all traffic types

**Future Enhancement**: If users request it, we could add status badges to throughput mode showing quality health (e.g., `CH1: video ✓` or `CH1: video ⚠ 2.3% loss`).

### REQ-2: Throughput Mode (Default)

For bulk-tcp, bulk-udp, and mixed traffic tests.

```
┌─ THROUGHPUT ────────────────────────────────────────────────┐
│ Mbps                                               [60s ▼]  │
│ 1000 ┤  ████████████████████████████████                    │
│      │  ████████████████████████████████  CH1: 945 Mbps     │
│  800 ┤  ████████████████████████████████                    │
│      │  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  CH2: 812 Mbps     │
│  600 ┤  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓                    │
│      │                                                      │
│  400 ┤                                                      │
│      │                                                      │
│  200 ┤                                                      │
│      │                                                      │
│    0 ┼──────────────────────────────────────────────────────│
│      -60s         -40s         -20s              now        │
└─────────────────────────────────────────────────────────────┘
```

**Implementation**: Current implementation is essentially correct. Minor enhancements:
- Show mode label in top-left: "THROUGHPUT"
- Keep existing time window dropdown in top-right
- Y-axis remains fixed at 1000 Mbps

### REQ-3: Quality Mode (Video/Lidar)

For video-* and lidar-* tests where quality metrics matter more than throughput.

```
┌─ QUALITY ───────────────────────────────────────────────────┐
│                                                    [60s ▼]  │
│ Loss %                                                      │
│  5.0 ┤                                                      │
│      │                                                      │
│  2.5 ┤ ────────────────────threshold──────────────────────  │
│      │      ___                                             │
│  1.0 ┤ ─────/   \──────────────────────  CH1: 0.8%          │
│      │ ~~~~/     \~~~~~~~~~~~~~~~~~~~~~~~  CH2: 0.2%        │
│    0 ┼──────────────────────────────────────────────────────│
│                                                             │
│ Jitter (ms)                                                 │
│  10  ┤                                                      │
│      │                                                      │
│   5  ┤ ────────────────────threshold──────────────────────  │
│      │           /\                                         │
│   2  ┤ ─────────/──\─────────────────────  CH1: 2.1ms       │
│      │ ~~~~~~~~/    \~~~~~~~~~~~~~~~~~~~~~  CH2: 1.5ms      │
│    0 ┼──────────────────────────────────────────────────────│
│      -60s         -40s         -20s              now        │
└─────────────────────────────────────────────────────────────┘
```

**Implementation**:
- Two stacked mini-plots (50% height each)
- Top: Packet/Frame Loss (%)
- Bottom: Jitter (ms)
- Threshold lines from profile settings (dashed, gray)
- Different Y-axis scales (auto-scaled based on data range with sensible defaults)
- For lidar: Show "Out-of-Order %" instead of jitter

### REQ-4: Latency Mode (RS485)

For rs485-* tests where RTT latency is the only meaningful metric.

```
┌─ LATENCY ───────────────────────────────────────────────────┐
│ RTT (ms)                                           [60s ▼]  │
│                                                             │
│  50  ┤                                                      │
│      │                                                      │
│  40  ┤                                                      │
│      │           ⚠ spike                                    │
│  30  ┤          /\                                          │
│      │         /  \                                         │
│  20  ┤ ───────/────\────────────threshold──────────────────  │
│      │       /      \     ___                               │
│  10  ┤ ─────/────────\───/   \───────────  avg: 8.2ms       │
│      │ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  min-max band     │
│    0 ┼──────────────────────────────────────────────────────│
│      -60s         -40s         -20s              now        │
│                                                             │
│  Success Rate:  ████████████████████████████░░░░  98.5%     │
└─────────────────────────────────────────────────────────────┘
```

**Implementation**:
- Single plot for RTT
- Show min-max band as shaded area (shows jitter visually)
- Average RTT line
- Threshold line from profile settings
- Success rate bar at bottom (optional, if space allows)
- Y-axis auto-scaled: max(p95 * 1.5, threshold * 2)

### REQ-5: Segment Progress Visualization

For event-chunked tests, show segment boundaries and states within the plot.

```
┌─ THROUGHPUT ────────────────────────────────────────────────┐
│ Mbps        ┃ Baseline     ┃ Load Test    ┃ Recovery      │
│             ┃ (populated)  ┃ (testing)    ┃ (pending)     │
│                                                             │
│ 1000 ┤  ████████████████████░░░░░░░░░░░░░│                  │
│      │  ████████████████████░░░░░░░░░░░░░│                  │
│  800 ┤  ████ 945 Mbps █████░░░ testing ░░│                  │
│      │  ████████████████████░░░░░░░░░░░░░│                  │
│  600 ┤  ████████████████████░░░░░░░░░░░░░│                  │
│      │                     ▲                                │
│      │                     │ now                            │
│    0 ┼─────────────────────┼────────────────────────────────│
│      0s          60s       ┃        120s       ┃    180s   │
└─────────────────────────────────────────────────────────────┘

Legend:
  ████ = Populated (actual data)
  ░░░░ = Testing (animated, pulsing)
       = Pending (light gray background)
  ┃    = Segment boundary
```

**Implementation**:
- Vertical dashed lines at segment boundaries
- Segment names in small text above plot area
- Segment state indicators:
  - Populated: Normal data display
  - Testing: Animated pulsing overlay with expected throughput estimate
  - Pending: Light gray background fill

### REQ-6: Enhanced Data History

Extend useThroughputHistory to store all metrics, not just throughput.

```typescript
export interface MetricsDataPoint {
  timestamp: number;
  // Per-channel metrics
  channels: Record<string, ChannelMetricsSnapshot>;
  // Current segment info (for event-chunked)
  segment?: {
    index: number;
    name: string;
    state: 'pending' | 'testing' | 'populated';
  };
}

export interface ChannelMetricsSnapshot {
  throughputMbps: number;
  status: 'idle' | 'active' | 'testing' | 'error';
  // Quality metrics (video/lidar)
  lossPercent?: number;
  jitterMs?: number;
  outOfOrderPercent?: number;
  frameLossPercent?: number;
  // Latency metrics (RS485)
  rttAvgMs?: number;
  rttP95Ms?: number;
  rttMinMs?: number;
  rttMaxMs?: number;
  successRatePercent?: number;
}
```

## Design Constraints

1. **Fixed Container Size**: Plot container is 50% of bottom section (per SOW-031). No changes to container size.
2. **Auto Mode Only**: No manual mode selector. Mode is determined by active traffic types.
3. **Minimal Controls**: Only the existing time window dropdown. No additional buttons.
4. **Backward Compatible**: Must work with existing polling mechanism and API responses.

## Implementation Plan

### Phase 1: Refactor Data Model (Priority: HIGH)

| Step | Task | Files |
|------|------|-------|
| 1.1 | Create `MetricsDataPoint` interface | `types/plotMetrics.ts` (new) |
| 1.2 | Update `useThroughputHistory` → `useMetricsHistory` | `hooks/useMetricsHistory.ts` |
| 1.3 | Update `useTestEngine` to populate all metrics | `hooks/useTestEngine.ts` |

### Phase 2: Mode Selection (Priority: HIGH)

| Step | Task | Files |
|------|------|-------|
| 2.1 | Add `detectPlotMode()` function | `components/LoadTest/plotUtils.ts` (new) |
| 2.2 | Pass mode to ThroughputPlot | `pages/LoadTest/index.tsx` |
| 2.3 | Add mode prop and mode label to plot | `components/LoadTest/ThroughputPlot.tsx` |

### Phase 3: Quality Mode Implementation (Priority: HIGH)

| Step | Task | Files |
|------|------|-------|
| 3.1 | Create dual-axis rendering for quality mode | `ThroughputPlot.tsx` |
| 3.2 | Add threshold line rendering | `ThroughputPlot.tsx` |
| 3.3 | Handle lidar vs video metrics (OoO vs jitter) | `ThroughputPlot.tsx` |

### Phase 4: Latency Mode Implementation (Priority: MEDIUM)

| Step | Task | Files |
|------|------|-------|
| 4.1 | Create RTT plot rendering | `ThroughputPlot.tsx` |
| 4.2 | Add min-max band visualization | `ThroughputPlot.tsx` |
| 4.3 | Add success rate bar | `ThroughputPlot.tsx` |

### Phase 5: Segment Visualization (Priority: MEDIUM)

| Step | Task | Files |
|------|------|-------|
| 5.1 | Add segment boundary markers | `ThroughputPlot.tsx` |
| 5.2 | Add segment state overlays | `ThroughputPlot.tsx` |
| 5.3 | Add segment name labels | `ThroughputPlot.tsx` |

## Acceptance Criteria

### Phase 1 Complete When:
- [ ] `useMetricsHistory` stores full metrics snapshots
- [ ] `useTestEngine` extracts and passes all available metrics from backend response
- [ ] Existing throughput plot still works with new data structure

### Phase 2 Complete When:
- [ ] Plot mode auto-detects based on channel configs
- [ ] Mode label shows in plot (top-left)
- [ ] Mode changes immediately when channel configs change

### Phase 3 Complete When:
- [ ] Video tests show Loss % and Jitter on split Y-axes
- [ ] Lidar tests show Loss % and Out-of-Order % on split Y-axes
- [ ] Threshold lines display for each metric
- [ ] Values update in real-time as data arrives

### Phase 4 Complete When:
- [ ] RS485 tests show RTT latency plot
- [ ] Min-max band shows jitter visually
- [ ] Success rate indicator shows

### Phase 5 Complete When:
- [ ] Segment boundaries visible as vertical lines
- [ ] Segment names shown above plot
- [ ] Testing segments have animated overlay
- [ ] Pending segments have gray background

## Test Scenarios

| Scenario | Expected Mode | Key Metrics Displayed |
|----------|---------------|----------------------|
| CH1: bulk-tcp | throughput | Throughput (Mbps) |
| CH1: video-4k30 | quality | Loss %, Jitter (ms) |
| CH1: lidar-mid360 | quality | Loss %, Out-of-Order % |
| CH1: rs485-standard | latency | RTT (ms), Success Rate |
| CH1: bulk-tcp, CH2: video-4k30 | throughput | Throughput (both channels) |
| CH1: video-4k30, CH2: lidar-vlp16 | quality | Loss %, Jitter/OoO |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Canvas performance with multiple metrics | Medium | Limit history to 300 points, use requestAnimationFrame |
| Y-axis scaling with dynamic data | Low | Use sensible defaults with auto-scale upper bound |
| Mode switching during test | Low | Mode determined at test start, not mid-test |

## Dependencies

| SOW | Relationship |
|-----|--------------|
| SOW-031 | Original ThroughputPlot implementation and container layout |
| SOW-034 | Test methods and segment data structure |
| SOW-049 | API alignment ensuring backend provides all metrics |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-10 | Claude | Original SOW |
| 2.0 | 2026-01-13 | Claude | Complete rewrite based on current implementation context. Simplified to 3 modes (removed combined mode). Focused on what backend already provides. |
| 2.1 | 2026-01-13 | Claude | Added § 1.2 Mixed Traffic Handling with decision matrix and design rationale. |
