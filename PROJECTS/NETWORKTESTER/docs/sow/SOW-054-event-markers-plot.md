# SOW-054: Event Markers in Throughput Plot

## Overview

**Status**: PROPOSED
**Priority**: MEDIUM
**Estimated Complexity**: Low-Medium
**Affected Components**: Frontend (ThroughputPlot.tsx, useTestEngine.ts)
**Dependencies**: SOW-035 (Adaptive Plot Visualization)

## Problem Statement

When running tests with multiple timeline events (e.g., MiniTest profile), there is no visual indication in the throughput plot when events trigger. The user cannot easily correlate throughput changes with event boundaries.

**Current Behavior:**
- Plot shows continuous throughput data
- Events trigger and change traffic types silently
- User must mentally track elapsed time vs. event times
- Difficult to identify which event caused throughput changes

**Desired Behavior:**
- Vertical marker lines appear at event trigger times
- Each marker labeled with event name
- Clear visual separation between test phases
- Easy correlation between traffic changes and events

## User Story

As a network tester operator, I want to see vertical markers on the throughput plot when events trigger, so that I can clearly identify which event caused specific throughput patterns.

## Proposed Solution

### Visual Design

```
┌─────────────────────────────────────────────────────────────────┐
│ Throughput (Mbps)                                               │
│ 1000 ┤          E              E                                │
│      │          v              v                                │
│  800 ┤   ╭──────e───╮          e                               │
│      │  ╱       n    ╲         n      ╭──────────────          │
│  600 ┤─╱        t     ╲        t     ╱                         │
│      │          ┊      ╲       ┊    ╱                          │
│  400 ┤          2       ╲──────3───╯                           │
│      │          ┊              ┊                                │
│  200 ┤          ┊              ┊                                │
│      │          ┊              ┊                                │
│    0 ┼──────────┴──────────────┴────────────────────────► Time │
│      0s        30s            60s                         120s  │
└─────────────────────────────────────────────────────────────────┘
        ┊ = vertical event marker (dashed line)
        Labels rotated 90° running along the line
```

### Marker Specifications

| Property | Value | Notes |
|----------|-------|-------|
| Line Style | Dashed | Distinguishes from grid lines |
| Line Color | White/Gray with 60% opacity | Visible but not distracting |
| Line Width | 1px | Thin, unobtrusive |
| Label Orientation | **-90° rotated (vertical)** | `rotate(-90)` in SVG - text reads bottom-to-top |
| Label Position | Along marker line, near bottom | Text baseline starts at bottom of plot, reads upward |
| Label Font | 10px, same as axis labels | Consistent styling |
| Label Color | White with 80% opacity | Readable but subtle |
| Label Anchor | Start of text at bottom | Positioned just inside plot area |

### Implementation Approach

#### 1. Data Source

Events are already tracked in `useTestEngine`:
```typescript
// From plan.events
const sortedEvents = [...plan.events].sort((a, b) => a.time - b.time);

// Each event has:
interface TimelineEvent {
  time: number;          // Trigger time in seconds
  name: string;          // Event display name
  channelConfigs: [...]; // Traffic configuration
}
```

#### 2. Add Events Prop Type

```typescript
// types.ts (LoadTest) - add to ThroughputPlotProps
interface ThroughputPlotProps {
  // ... existing props
  events?: TimelineEvent[];  // Optional: events for marker rendering
}
```

#### 3. Pass Events to Plot Component

```typescript
// TestPageLayout.tsx
<ThroughputPlot
  data={historyRef.current}
  events={plan.events}  // NEW: pass events for markers
  elapsed={testEngine.elapsed}
  ...
/>
```

#### 4. Render Markers in ThroughputPlot

```typescript
// ThroughputPlot.tsx - in SVG render
{events.map((event, idx) => {
  const x = xScale(event.time);
  // Only show markers within visible range (skip t=0)
  if (event.time === 0 || x < 0 || x > width) return null;

  return (
    <g key={`event-marker-${idx}`}>
      {/* Vertical dashed line */}
      <line
        x1={x}
        y1={0}
        x2={x}
        y2={height}
        stroke="rgba(255,255,255,0.6)"
        strokeWidth={1}
        strokeDasharray="4,4"
      />
      {/* Event label - rotated 90° along the line */}
      <text
        x={x + 3}
        y={height - 10}
        fill="rgba(255,255,255,0.8)"
        fontSize={10}
        transform={`rotate(-90, ${x + 3}, ${height - 10})`}
        className="pointer-events-none"
      >
        {event.name}
      </text>
    </g>
  );
})}
```

### Edge Cases

1. **Marker at time=0**: Skip rendering (test start, not meaningful)
2. **Overlapping labels**: If events are < 5s apart in visible window, offset labels by +15px horizontal (rightward) for alternating events to prevent text overlap
3. **Window scroll**: Only render markers within visible time range
4. **Many events**: If > 8 events visible, hide labels and show only lines (tooltip on hover for name)

### Configuration Options (Future)

- Toggle markers on/off via settings
- Configurable marker colors
- Show/hide labels independently of lines

## Acceptance Criteria

1. [ ] Vertical dashed lines appear at each event trigger time
2. [ ] Event names displayed along each marker line (rotated -90°, reading bottom-to-top)
3. [ ] Markers only render within visible plot window
4. [ ] Markers do not interfere with throughput data readability
5. [ ] First event at t=0 is not marked (or marked differently as "Start")
6. [ ] Markers update correctly when plot window scrolls
7. [ ] Works with all plot modes (throughput, quality, latency)
8. [ ] `events` prop added to ThroughputPlotProps as optional `TimelineEvent[]`

## Testing Plan

1. **MiniTest Profile**: Has 3 events at different times - verify all markers appear
2. **Custom Profile**: Create profile with events at 5s, 10s, 60s - verify spacing
3. **Edge Cases**: Event at t=0, event beyond visible window, many events close together
4. **Visual Verification**: Screenshots comparing with/without markers

## Files to Modify

| File | Changes |
|------|---------|
| `ThroughputPlot.tsx` | Add event markers rendering logic |
| `TestPageLayout.tsx` | Pass `events` prop to ThroughputPlot |
| `types.ts` (LoadTest) | Add `events` prop type to ThroughputPlotProps |

## Estimated Effort

- Implementation: 2-3 hours
- Testing: 1 hour
- Total: ~4 hours

## Alternatives Considered

1. **Annotations in plot data**: Store event markers as special data points
   - Rejected: Mixes data concerns, complicates data structure

2. **Separate timeline above plot**: Show events in a dedicated strip
   - Rejected: Already have timeline panel, redundant

3. **Color-coded background regions**: Different background for each event
   - Rejected: Too visually busy, interferes with data readability

## Related SOWs

- SOW-035: Adaptive Plot Visualization (plot modes)
- SOW-050: Per-Event Plot Mode Switching (event configs)
- SOW-036: Event-Chunked Implementation (event execution)
