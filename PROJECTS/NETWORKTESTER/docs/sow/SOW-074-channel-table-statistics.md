# SOW-074: Channel Table Min/Max/Avg Statistics

## Overview

Redesign the ChannelStatusTable to replace the oversized throughput bar with compact statistics columns showing Min, Max, and Average values per segment.

## Problem Statement

The current table dedicates excessive horizontal space to a throughput progress bar that provides little value beyond the numeric display. This space could show more useful statistical information.

**Current Layout:**
```
┌──────┬─────────┬───────┬────────┬──────────────────────────────────────┐
│ CH   │ TRAFFIC │ PROTO │ TARGET │ ACTUAL                               │
├──────┼─────────┼───────┼────────┼──────────────────────────────────────┤
│ CH 1 │ bulk    │ TCP   │ 50Mbps │ 48.5 Mbps [████████████████████████] │
└──────┴─────────┴───────┴────────┴──────────────────────────────────────┘
```

The progress bar takes ~60% of the ACTUAL column width but only shows what the number already tells you.

## Solution

Replace the wide progress bar with Min/Max/Avg statistics columns that provide actionable insight into throughput consistency during each segment.

**Proposed Layout:**
```
┌──────┬─────────┬───────┬────────┬─────────────┬───────┬───────┬───────┐
│ CH   │ TRAFFIC │ PROTO │ TARGET │ CURRENT     │  MIN  │  MAX  │  AVG  │
├──────┼─────────┼───────┼────────┼─────────────┼───────┼───────┼───────┤
│ CH 1 │ bulk    │ TCP   │ 50Mbps │ 48.5 [████] │ 45.2  │ 52.1  │ 48.3  │
└──────┴─────────┴───────┴────────┴─────────────┴───────┴───────┴───────┘
```

## Requirements

### REQ-1: New Column Structure

Replace the ACTUAL column with four columns:

| Column | Width | Content |
|--------|-------|---------|
| CURRENT | ~100px | Current value + mini progress bar |
| MIN | ~60px | Minimum value this segment |
| MAX | ~60px | Maximum value this segment |
| AVG | ~60px | Running average this segment |

### REQ-2: Mini Progress Bar

Shrink the progress bar to a compact inline indicator:

```tsx
// Current (too wide)
<div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden min-w-[40px]">

// New (compact)
<div className="w-12 h-2 bg-gray-700 rounded overflow-hidden">
```

Width: 48px (`w-12`) - just enough to show relative magnitude.

### REQ-3: Statistics Tracking State

Add state to track per-channel statistics:

```typescript
interface ChannelStats {
  channel: string;
  min: number | null;
  max: number | null;
  sum: number;
  count: number;
  segmentIndex: number;  // Reset when this changes
}

// In component or hook
const [channelStats, setChannelStats] = useState<Map<string, ChannelStats>>(new Map());
```

### REQ-4: Statistics Update Logic

Update statistics on each metrics update:

```typescript
useEffect(() => {
  channelMetrics.forEach(metric => {
    if (metric.throughputMbps === undefined || metric.throughputMbps === 0) return;

    setChannelStats(prev => {
      const existing = prev.get(metric.channel);
      const value = metric.throughputMbps;

      // Reset if segment changed
      if (existing && existing.segmentIndex !== currentSegmentIndex) {
        return new Map(prev).set(metric.channel, {
          channel: metric.channel,
          min: value,
          max: value,
          sum: value,
          count: 1,
          segmentIndex: currentSegmentIndex,
        });
      }

      // Update existing stats
      if (existing) {
        return new Map(prev).set(metric.channel, {
          ...existing,
          min: Math.min(existing.min ?? value, value),
          max: Math.max(existing.max ?? value, value),
          sum: existing.sum + value,
          count: existing.count + 1,
        });
      }

      // Initialize new channel
      return new Map(prev).set(metric.channel, {
        channel: metric.channel,
        min: value,
        max: value,
        sum: value,
        count: 1,
        segmentIndex: currentSegmentIndex,
      });
    });
  });
}, [channelMetrics, currentSegmentIndex]);
```

### REQ-5: Average Calculation

Calculate average from sum and count:

```typescript
const getAverage = (stats: ChannelStats | undefined): number | null => {
  if (!stats || stats.count === 0) return null;
  return stats.sum / stats.count;
};
```

### REQ-6: Segment Reset Behavior

Statistics reset when:
- `currentSegmentIndex` changes (new segment starts)
- Test stops and restarts
- User navigates away and back

Do NOT reset when:
- Metrics temporarily stop (connection hiccup)
- Cooldown period between segments

### REQ-7: Props Update

Add `currentSegmentIndex` prop to ChannelStatusTable:

```typescript
export interface ChannelStatusTableProps {
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelCount?: number;
  currentSegmentIndex?: number;  // NEW: For resetting stats per segment
}
```

### REQ-8: Display Format

Format all statistics consistently:

```typescript
// Format with appropriate precision
const formatValue = (value: number | null): string => {
  if (value === null) return '-';
  if (value >= 100) return value.toFixed(0);
  if (value >= 10) return value.toFixed(1);
  return value.toFixed(2);
};
```

| Value Range | Format | Example |
|-------------|--------|---------|
| >= 100 | Integer | `125` |
| >= 10 | 1 decimal | `48.5` |
| < 10 | 2 decimals | `5.23` |

### REQ-9: Column Styling

Apply consistent styling to statistics columns:

```tsx
// MIN column - show in amber if significantly below target
<td className={`px-2 py-1 font-mono text-right ${
  min && target && min < target * 0.8 ? 'text-amber-400' : 'text-gray-300'
}`}>
  {formatValue(min)}
</td>

// MAX column - normal display
<td className="px-2 py-1 font-mono text-right text-gray-300">
  {formatValue(max)}
</td>

// AVG column - show in green if close to target
<td className={`px-2 py-1 font-mono text-right ${
  avg && target && avg >= target * 0.95 ? 'text-green-400' : 'text-gray-300'
}`}>
  {formatValue(avg)}
</td>
```

### REQ-10: Footer Row Update

Update the TOTAL footer row to include aggregate statistics:

```
┌──────────────────┬────────┬─────────────┬───────┬───────┬───────┐
│ TOTAL            │ TARGET │ CURRENT     │  MIN  │  MAX  │  AVG  │
├──────────────────┼────────┼─────────────┼───────┼───────┼───────┤
│ 3 active         │ 150    │ 145.5 [███] │ 140.1 │ 152.3 │ 146.2 │
└──────────────────┴────────┴─────────────┴───────┴───────┴───────┘
```

### REQ-11: Header Styling

Update table header for new columns:

```tsx
<thead className="bg-gray-800">
  <tr>
    <th className="w-[50px] px-2 py-1.5 text-left">CH</th>
    <th className="w-[80px] px-2 py-1.5 text-left">TRAFFIC</th>
    <th className="w-[50px] px-2 py-1.5 text-left">PROTO</th>
    <th className="w-[60px] px-2 py-1.5 text-right">TARGET</th>
    <th className="w-[100px] px-2 py-1.5 text-left">CURRENT</th>
    <th className="w-[55px] px-2 py-1.5 text-right">MIN</th>
    <th className="w-[55px] px-2 py-1.5 text-right">MAX</th>
    <th className="w-[55px] px-2 py-1.5 text-right">AVG</th>
  </tr>
</thead>
```

## UI Mockup

**Idle State (no data yet):**
```
┌──────┬─────────┬───────┬────────┬─────────────┬───────┬───────┬───────┐
│ CH   │ TRAFFIC │ PROTO │ TARGET │ CURRENT     │  MIN  │  MAX  │  AVG  │
├──────┼─────────┼───────┼────────┼─────────────┼───────┼───────┼───────┤
│ CH 1 │ bulk    │ TCP   │ 50     │ -           │   -   │   -   │   -   │
│ CH 2 │ video   │ UDP   │ 25     │ -           │   -   │   -   │   -   │
├──────┴─────────┴───────┼────────┼─────────────┼───────┼───────┼───────┤
│ TOTAL                  │ 75     │ -           │   -   │   -   │   -   │
└────────────────────────┴────────┴─────────────┴───────┴───────┴───────┘
```

**Running State (with data):**
```
┌──────┬─────────┬───────┬────────┬─────────────┬───────┬───────┬───────┐
│ CH   │ TRAFFIC │ PROTO │ TARGET │ CURRENT     │  MIN  │  MAX  │  AVG  │
├──────┼─────────┼───────┼────────┼─────────────┼───────┼───────┼───────┤
│ CH 1 │ bulk    │ TCP   │ 50     │ 48.5 [████] │ 45.2  │ 52.1  │ 48.3  │
│ CH 2 │ video   │ UDP   │ 25     │ 24.8 [████] │ 23.1  │ 25.5  │ 24.6  │
├──────┴─────────┴───────┼────────┼─────────────┼───────┼───────┼───────┤
│ TOTAL                  │ 75     │ 73.3 [████] │ 68.3  │ 77.6  │ 72.9  │
└────────────────────────┴────────┴─────────────┴───────┴───────┴───────┘
```

**Segment Reset (when "CH1 @ 75%" starts, stats reset to fresh):**
```
│ CH 1 │ bulk    │ TCP   │ 75     │ 71.2 [███ ] │ 71.2  │ 71.2  │ 71.2  │
                                    ↑ First sample after reset
```

## Test IDs

| Element | Test ID |
|---------|---------|
| MIN column cell | `channel-stat-min-{channel}` |
| MAX column cell | `channel-stat-max-{channel}` |
| AVG column cell | `channel-stat-avg-{channel}` |
| Total MIN | `total-stat-min` |
| Total MAX | `total-stat-max` |
| Total AVG | `total-stat-avg` |

## Acceptance Criteria

1. [ ] CURRENT column shows value with compact 48px progress bar
2. [ ] MIN column shows minimum throughput for current segment
3. [ ] MAX column shows maximum throughput for current segment
4. [ ] AVG column shows running average for current segment
5. [ ] Statistics reset when segment index changes
6. [ ] Statistics display "-" when no data available
7. [ ] Footer row shows aggregate statistics across all channels
8. [ ] Values formatted appropriately (integer for >=100, 1 decimal for >=10, 2 decimals otherwise)
9. [ ] MIN highlighted in amber when significantly below target
10. [ ] AVG highlighted in green when meeting target

## Files to Modify

| File | Changes |
|------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/ChannelStatusTable.tsx` | Add statistics columns, tracking state, reset logic |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/types.ts` | Add ChannelStats interface |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/LoadTest/index.tsx` | Pass currentSegmentIndex prop to table |

**Note:** ChannelStatusTable also exists in InterferenceTest and ProductionTest folders. This SOW modifies only the LoadTest version. If statistics are desired on other test pages, create separate SOWs.

## Dependencies

- **SOW-073** (segment transition logging) - shares `currentSegmentIndex` concept; should be implemented together

## Priority

Medium - UX improvement that provides more actionable test insights.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
| 1.1 | 2026-01-15 | Claude | Audit fix: Full absolute file paths, noted ChannelStatusTable exists in multiple folders |
