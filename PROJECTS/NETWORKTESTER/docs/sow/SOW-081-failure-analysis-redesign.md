# SOW-081: Failure Analysis Panel Redesign

## Overview

Redesign the Failure Analysis panel to show an event-based grid view instead of a flat list. For tests with multiple events (segments), the current flat list of failures lacks context about which event each failure occurred in.

## Problem Statement

The current FailureAnalysisPanel shows a flat list of every failed channel:

```
FAILED CHANNELS
┌─────────────────────────────────────────────┐
│ CH 2             LOW THROUGHPUT             │
│ Expected: ≥100 Mbps   Actual: 45.2 Mbps     │
├─────────────────────────────────────────────┤
│ CH 3             HIGH PACKET LOSS           │
│ Expected: ≤1%         Actual: 3.5%          │
├─────────────────────────────────────────────┤
│ ...many more rows...                        │
└─────────────────────────────────────────────┘
```

**Problems:**
1. A 28-event × 4-channel test can show many failure rows
2. No event context - can't tell which event failures occurred in
3. No grouping - can't identify patterns across events
4. No quick overview - must scroll through entire list

## Solution

Replace with an event-based grid showing pass/fail status per channel per event:

```
EVENT OVERVIEW
Event                    Time          CH 1    CH 2    CH 3    CH 4
1. Baseline              0:00→0:30      ✓       ✓       ✓       ✓
2. Video+Lidar           0:30→1:30      ✓       ✓       ✓       ✓
3. Stress Test           1:30→2:30      ✓       ✗       ✗       ✗    ← 3 failures
4. Recovery              2:30→3:00      ✓       ✗       ✗       ✗    ← 3 failures

FAILURE DETAILS
3. Stress Test (1:30 → 2:30):
   CH 2 (Video 4K):     45.2 Mbps                 LOW THROUGHPUT
   CH 3 (Lidar MID360): 24.8 Mbps                 CONNECTION TIMEOUT
```

---

## Requirements

### REQ-1: EventFailureGrid Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/EventFailureGrid.tsx` (CREATE NEW)

Create a new component that displays the event-based pass/fail grid.

```typescript
// Re-use existing types from SegmentResultsPanel where possible
import type { SegmentResult, ChannelResult } from './SegmentResultsPanel';

export interface EventFailureGridProps {
  segments: SegmentResult[];  // From convertToSegmentResults()
  channelNames: string[];     // ["CH 1", "CH 2", "CH 3", "CH 4"]
}

export function EventFailureGrid({ segments, channelNames }: EventFailureGridProps): JSX.Element {
  // Component implementation uses REQ-2 through REQ-6
  return (
    <div data-testid="event-failure-grid" className="bg-card border border-card-border rounded-lg p-4">
      {/* REQ-5: Summary Header */}
      {/* REQ-2: Grid Header Row */}
      {/* REQ-3: Event Rows */}
      {/* REQ-4: Failure Details Section */}
    </div>
  );
}
```

### REQ-2: Grid Header Row

Display channel names as column headers with responsive grid:

```tsx
<div className="grid gap-2 text-sm" style={{
  gridTemplateColumns: `200px 100px repeat(${channelNames.length}, 60px) auto`
}}>
  <div className="font-bold text-gray-400">Event</div>
  <div className="font-bold text-gray-400">Time</div>
  {channelNames.map(ch => (
    <div key={ch} className="font-bold text-gray-400 text-center">{ch}</div>
  ))}
  <div className="font-bold text-gray-400 text-right">Issues</div>
</div>
```

### REQ-3: Event Rows with Status Icons

Each row shows:
- Event index and name (truncated if needed)
- Time range in M:SS→M:SS format
- Pass (✓ green) or fail (✗ red) icon per channel
- Failure count indicator if any

```tsx
const StatusIcon = ({ status }: { status: 'pass' | 'fail' }) => (
  <span className={`text-lg ${status === 'pass' ? 'text-green-500' : 'text-red-500'}`}
        data-testid={`status-icon-${status}`}>
    {status === 'pass' ? '✓' : '✗'}
  </span>
);
```

**Test ID:** `data-testid="event-row-{index}"`

### REQ-4: Failure Details Section

Only show for segments with failures:

```tsx
const failedSegments = segments.filter(seg => seg.failCount > 0);

{failedSegments.length > 0 && (
  <div className="mt-4">
    <h4 className="text-sm font-bold text-gray-400 mb-3">FAILURE DETAILS</h4>
    <div className="space-y-4">
      {failedSegments.map(segment => (
        <div key={segment.index}
             className="bg-gray-800/50 rounded-lg p-3"
             data-testid={`failure-details-${segment.index}`}>
          <div className="font-bold text-red-400 mb-2">
            {segment.index}. {segment.eventName} ({formatTime(segment.startTime)} → {formatTime(segment.endTime)}):
          </div>
          <div className="space-y-1 ml-4">
            {segment.channels
              .filter(ch => ch.status === 'fail')
              .map(ch => (
                <div key={ch.channel} className="flex items-baseline gap-4 text-sm">
                  <span className="font-medium text-white w-20">{ch.channel}</span>
                  <span className="text-gray-400 w-32">({ch.trafficType})</span>
                  <span className="text-red-400 w-24">{ch.throughputMbps.toFixed(1)} Mbps</span>
                  <span className="text-red-400 font-bold uppercase text-xs">{ch.failureReason || 'FAILED'}</span>
                </div>
              ))
            }
          </div>
        </div>
      ))}
    </div>
  </div>
)}
```

### REQ-5: Summary Header

Show total failure count in header:

```tsx
const totalFailures = segments.reduce((sum, seg) => sum + seg.failCount, 0);
const failedEventCount = segments.filter(seg => seg.failCount > 0).length;

<h3 className="font-bold text-lg text-red-400 mb-4 flex items-center justify-between"
    data-testid="failure-summary-header">
  <span className="flex items-center gap-2">
    <span className="text-xl">✗</span>
    FAILURE ANALYSIS
  </span>
  <span className="text-sm font-normal text-gray-400">
    {totalFailures} failures in {failedEventCount} of {segments.length} events
  </span>
</h3>
```

### REQ-6: Format Time Helper

Use same formatting as SegmentResultsPanel:

```typescript
const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${String(secs).padStart(2, '0')}`;
};
```

### REQ-7: Add Variable Definitions and Import

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**MUST BE IMPLEMENTED BEFORE REQ-8.**

**Step 1: Add import** (in the imports block at top of file, around lines 7-28):
```typescript
import {
  // ... existing imports ...
  EventFailureGrid,  // ADD THIS
} from '../../components/TestResults';
```

**Step 2: Add variable definitions** in the component body, after the `plannedDuration` calculation (around line 524-530):

```typescript
// SOW-081: Convert metrics history to segment results for EventFailureGrid
const segmentResults = testData?.metrics_history
  ? convertToSegmentResults(testData.metrics_history)
  : [];

// SOW-081: Extract unique channel names from all segments
const channelNames = (() => {
  const names = new Set<string>();
  segmentResults.forEach(seg => {
    seg.channels.forEach(ch => names.add(ch.channel));
  });
  return Array.from(names).sort((a, b) => {
    const numA = parseInt(a.replace(/\D/g, '')) || 0;
    const numB = parseInt(b.replace(/\D/g, '')) || 0;
    return numA - numB;
  });
})();
```

### REQ-8: Replace FailureAnalysisPanel Usage

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**Depends on REQ-7.** Replace the existing FailureAnalysisPanel with EventFailureGrid:

**Current (lines 802-813):**
```typescript
{/* SOW-062 REQ-7: Failure Analysis (only on FAIL) */}
{overallResult === 'fail' && failures.length > 0 && (
  <FailureAnalysisPanel
    failures={failures}
    possibleCauses={[
      'Network cable quality or connection issues',
      'Switch port configuration or duplex mismatch',
      'Network congestion from other traffic',
      'Hardware malfunction in the device under test',
    ]}
  />
)}
```

**Replace with:**
```typescript
{/* SOW-081: Event-based Failure Analysis Grid */}
{overallResult === 'fail' && segmentResults.length > 0 && (
  <EventFailureGrid
    segments={segmentResults}
    channelNames={channelNames}
  />
)}

{/* Fallback for legacy results without segment data */}
{overallResult === 'fail' && segmentResults.length === 0 && failures.length > 0 && (
  <FailureAnalysisPanel
    failures={failures}
    possibleCauses={[
      'Network cable quality or connection issues',
      'Switch port configuration or duplex mismatch',
      'Network congestion from other traffic',
      'Hardware malfunction in the device under test',
    ]}
  />
)}
```

### REQ-9: Keep FailureAnalysisPanel File

Keep the existing FailureAnalysisPanel.tsx as fallback for legacy results that don't have segment data.

### REQ-10: Export New Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/index.ts`

Add export for new component:

```typescript
export { EventFailureGrid, type EventFailureGridProps } from './EventFailureGrid';
```

---

## Test IDs

| Element | Test ID |
|---------|---------|
| Event failure grid container | `event-failure-grid` |
| Event row (by index) | `event-row-{index}` |
| Failure details (by segment index) | `failure-details-{index}` |
| Summary header | `failure-summary-header` |
| Status icon | `status-icon-pass` or `status-icon-fail` |

---

## Files to Modify

| File | Action |
|------|--------|
| `packages/kiosk-ui/src/components/TestResults/EventFailureGrid.tsx` | Create new |
| `packages/kiosk-ui/src/components/TestResults/index.ts` | Add export |
| `packages/kiosk-ui/src/pages/TestResults/index.tsx` | Use EventFailureGrid, add channelNames extraction |
| `packages/kiosk-ui/src/components/TestResults/FailureAnalysisPanel.tsx` | Keep unchanged |

---

## Acceptance Criteria

1. [ ] EventFailureGrid.tsx component created
2. [ ] Component imports and uses SegmentResult/ChannelResult types
3. [ ] Grid displays event name, time range, and pass/fail status per channel
4. [ ] Pass shown as green ✓, fail shown as red ✗
5. [ ] Failure count shown on rows with failures
6. [ ] Failure details section only appears for segments with failures
7. [ ] Summary header shows total failures and affected event count
8. [ ] Component exported from index.ts
9. [ ] TestResults page uses EventFailureGrid when segmentResults exist
10. [ ] Falls back to FailureAnalysisPanel for results without segment data
11. [ ] All test IDs present per specification
12. [ ] Build succeeds with no TypeScript errors

---

## Testing

1. Build: `cd packages/kiosk-ui && npm run build`
2. Run a multi-event load test that fails on some events
3. Navigate to Test Results
4. Verify event grid shows pass/fail per channel per event
5. Verify failure details only shown for segments with failures
6. Verify summary header shows correct counts
7. Test with legacy result (no segments) - should show old FailureAnalysisPanel

---

## Priority

Medium - Improves failure analysis UX for multi-event tests.

## Dependencies

- SOW-079 Part F (SegmentResultsPanel) - Already implemented, provides SegmentResult type

## Estimated Effort

2-3 hours

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-16 | Claude | Initial SOW |
| 1.1 | 2026-01-16 | Claude | Fixed type references to match actual ChannelResult/SegmentResult interfaces, corrected REQ-7 code snippets |
| 1.2 | 2026-01-16 | Claude | Added REQ-7 variable definitions, consolidated REQ-8 channel names extraction into REQ-7, clarified implementation order |
| 1.3 | 2026-01-16 | Claude | Added container div with data-testid="event-failure-grid" in REQ-1, added export to EventFailureGridProps, added import statement to REQ-7, fixed line number reference |
