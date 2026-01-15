# SOW-073: Segment Transition Logging and Plot Marker Clarity

## Overview

Improve the log message sequencing and plot marker positioning during segment transitions to accurately reflect the actual state of the test, eliminating confusion caused by announcing the next event before the current segment has completed.

## Problem Statement

### Issue 1: Confusing Log Messages

Current log output during segment transitions is confusing:

```
20:57:57 - EVENT: CH1 @ 75%        ← Says next event is starting
20:57:58 - CH 1: 46.1 Mbps         ← But still showing old segment data
20:58:01 - CH 1: 50.3 Mbps         ← Still old segment data
20:58:05 - Cooldown: 4s remaining  ← Cooldown for OLD segment
20:58:09 - SEGMENT COMPLETE: "CH1 @ 50%"  ← Old segment finally completes
```

The "EVENT: CH1 @ 75%" message fires when the scheduled time is reached, but the actual transition involves:
1. Stopping current iperf process (buffered data still arriving)
2. Cooldown period
3. Fetching RX metrics
4. Marking segment complete
5. Starting new segment

This creates a jarring UX where the log says "75% starting!" while still processing 50% data.

### Issue 2: Misaligned Plot Markers

The throughput plot shows event markers at the **scheduled** time, but data doesn't switch until several seconds later:

```
Plot visualization:

    │ ← Marker at scheduled time (20:57:57)
    │
 ───┼──────────────────────────────────────────────
    │  50.3   50.3   50.3  [cooldown]  72.5   75.1
    │  ↑ Old segment data continues    ↑ New data finally starts
    │                                   (20:58:09)
```

The single marker doesn't show the ~12 second transition period, causing visual confusion between marker position and actual data.

## Solution

### Solution 1: Three-Phase Logging

Replace single "EVENT" announcement with three-phase logging that reflects actual state:

```
20:57:57 - SEGMENT ENDING: "CH1 @ 50%"     ← Transition initiated
20:57:58 - CH 1: 50.3 Mbps                  ← Final data from segment
20:58:05 - Cooldown: 4s remaining           ← Cooldown period
20:58:09 - SEGMENT COMPLETE: "CH1 @ 50%"   ← Segment finished
20:58:09 - SEGMENT STARTED: "CH1 @ 75%"    ← New segment begins
```

### Solution 2: Two Markers Per Transition on Plot

Replace single event marker with TWO markers that bracket the transition period:

```
Plot visualization:

    [amber]                    [blue]
       │                          │
       │      Transition Zone     │
       │    ◄────────────────────►│
       │                          │
 ──────┼──────────────────────────┼─────────────────
       │  50.3   50.3  [cooldown] │ 72.5   75.1
       │                          │
  "ENDING: 50%"            "STARTED: 75%"
```

This shows:
- **Amber dashed line**: When transition was initiated (scheduled time)
- **Blue solid line**: When new segment data actually begins

## Requirements

### REQ-1: Three-Phase Segment Logging

Replace the current single "EVENT" log with three distinct messages:

| Phase | Message Format | When Emitted |
|-------|----------------|--------------|
| Ending | `SEGMENT ENDING: "{name}"` | When timer reaches next event time |
| Complete | `SEGMENT COMPLETE: "{name}"` | After cooldown and RX fetch (existing) |
| Started | `SEGMENT STARTED: "{name}"` | When new traffic generation begins |

### REQ-2: Log Message Format

**SEGMENT ENDING:**
```
▶ ▶ SEGMENT ENDING: "CH1 @ 50%"
```
- Icon: `▶ ▶` (yellow/amber - transitioning)
- Indicates transition has been initiated
- Current segment's traffic is being stopped

**SEGMENT COMPLETE:** (existing, keep as-is)
```
✓ ✓ SEGMENT COMPLETE: "CH1 @ 50%" - 48 Mbps (5% efficiency)
```
- Icon: `✓ ✓` (green - success)
- Includes final metrics summary

**SEGMENT STARTED:**
```
▶ ▶ SEGMENT STARTED: "CH1 @ 75%"
```
- Icon: `▶ ▶` (blue - active)
- Indicates new traffic generation has begun
- Emitted when iperf/traffic actually starts, not when scheduled

### REQ-3: Remove Premature EVENT Announcement

Remove or replace the current "EVENT: {name}" log that fires at scheduled time:

**Current (remove):**
```typescript
// In test engine when timer hits next event
log('EVENT', `EVENT: ${nextEvent.name}`);
```

**New (replace with SEGMENT ENDING):**
```typescript
// In test engine when timer hits next event
log('TRANSITION', `SEGMENT ENDING: "${currentEvent.name}"`);
```

### REQ-4: Add SEGMENT STARTED Log

Add new log when traffic actually begins:

```typescript
// After iperf/traffic successfully starts for new segment
log('EVENT', `SEGMENT STARTED: "${newEvent.name}"`);
```

### REQ-5: Icon and Color Consistency

| Message Type | Icon | Color | Meaning |
|--------------|------|-------|---------|
| SEGMENT ENDING | `▶ ▶` | Amber (#f59e0b) | Transition in progress |
| SEGMENT COMPLETE | `✓ ✓` | Green (#22c55e) | Segment finished |
| SEGMENT STARTED | `▶ ▶` | Blue (#3b82f6) | New segment active |

### REQ-6: First Segment Handling

For the first segment (no previous segment to end):
- Skip "SEGMENT ENDING" (nothing to end)
- Emit only "SEGMENT STARTED: {name}"

```typescript
if (isFirstSegment) {
  log('EVENT', `SEGMENT STARTED: "${event.name}"`);
} else {
  log('TRANSITION', `SEGMENT ENDING: "${previousEvent.name}"`);
  // ... cooldown, RX fetch ...
  log('COMPLETE', `SEGMENT COMPLETE: "${previousEvent.name}" - ${metrics}`);
  log('EVENT', `SEGMENT STARTED: "${event.name}"`);
}
```

### REQ-7: Last Segment Handling

For the last segment completion:
- Emit "SEGMENT COMPLETE" as normal
- No "SEGMENT STARTED" after (test is finishing)

### REQ-8: Log Type Constants

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/types/shared.ts`

Add log type constants for filtering/styling:

```typescript
// Add to types/shared.ts after existing LogEntry type
export const LOG_TYPES = {
  SEGMENT_ENDING: 'segment_ending',
  SEGMENT_COMPLETE: 'segment_complete',
  SEGMENT_STARTED: 'segment_started',
  METRICS: 'metrics',
  WARNING: 'warning',
  ERROR: 'error',
} as const;

export type LogType = typeof LOG_TYPES[keyof typeof LOG_TYPES];
```

Export from index: `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/types/index.ts`

---

## Plot Marker Requirements

### REQ-9: Event Data Structure Update

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/types.ts`

Add `actualStartTime` to the existing TimelineEvent type (lines 24-37) to track when traffic actually begins:

```typescript
// Modify existing TimelineEvent interface in LoadTest/types.ts
export interface TimelineEvent {
  time: number;           // Scheduled time (seconds from test start)
  name: string;           // Event name (e.g., "CH1 @ 75%")
  channelConfigs: ChannelConfig[];
  actualStartTime?: number;  // NEW: When traffic actually started (seconds)
  requiresAnalysis?: boolean;
  estimatedAnalysisTime?: number;
  isAutoSplitPart?: boolean;
  autoSplitInfo?: { partNumber: number; totalParts: number; originalEventName: string };
}
```

**Note:** The TimelineEvent type is defined in `LoadTest/types.ts`, NOT in `types/index.ts`.

### REQ-10: Backend Emits Actual Start Time

When the backend starts traffic for a new segment, it must emit the actual start time:

```python
# In session_manager.py when segment traffic starts
event_update = {
    "type": "segment_started",
    "event_name": event.name,
    "scheduled_time": event.time,
    "actual_start_time": elapsed_seconds,  # Wall-clock elapsed time
}
await self.emit_event(event_update)
```

### REQ-11: Two Markers Per Transition

For each event (except the first), draw TWO vertical marker lines:

| Marker | Position | Style | Color | Label |
|--------|----------|-------|-------|-------|
| ENDING | `event.time` (scheduled) | Dashed, 1px | Amber (#f59e0b) | Previous segment name |
| STARTED | `event.actualStartTime` | Solid, 2px | Blue (#3b82f6) | New segment name |

```typescript
// Marker drawing logic
events.forEach((event, index) => {
  // Skip t=0 (test start)
  if (event.time <= 0) return;

  // ENDING marker at scheduled time (amber dashed)
  if (index > 0) {
    const previousEvent = events[index - 1];
    drawMarker({
      x: calculateX(event.time),
      color: '#f59e0b',
      dashed: true,
      lineWidth: 1,
      label: `ENDING: ${previousEvent.name}`,
    });
  }

  // STARTED marker at actual start time (blue solid)
  if (event.actualStartTime !== undefined) {
    drawMarker({
      x: calculateX(event.actualStartTime),
      color: '#3b82f6',
      dashed: false,
      lineWidth: 2,
      label: `STARTED: ${event.name}`,
    });
  }
});
```

### REQ-12: First Segment Handling (Plot)

For the first segment (index 0):
- No ENDING marker (nothing to end)
- Show only STARTED marker at `actualStartTime` (if available) or `time` (fallback)

### REQ-13: Transition Zone Shading (Optional)

Optionally shade the area between ENDING and STARTED markers to highlight the transition period:

```typescript
// Draw semi-transparent overlay between markers
if (event.actualStartTime && event.actualStartTime > event.time) {
  const startX = calculateX(event.time);
  const endX = calculateX(event.actualStartTime);

  ctx.fillStyle = 'rgba(251, 191, 36, 0.1)';  // Amber @ 10%
  ctx.fillRect(startX, plotTop, endX - startX, plotHeight);
}
```

### REQ-14: Marker Labels

Labels should be positioned to avoid overlap:

- **ENDING marker label**: Positioned at TOP of marker line, rotated -90°, reads downward
- **STARTED marker label**: Positioned at TOP of marker line, offset right by 3px to avoid overlap

```typescript
// ENDING label (amber)
ctx.fillStyle = 'rgba(245, 158, 11, 0.9)';  // Amber
ctx.fillText(`END: ${previousEvent.name}`, ...);

// STARTED label (blue)
ctx.fillStyle = 'rgba(59, 130, 246, 0.9)';  // Blue
ctx.fillText(`START: ${event.name}`, ...);
```

### REQ-15: Split Plot Marker Consistency

Both ThroughputPlot and SplitThroughputPlot must implement the same two-marker behavior:
- Markers span the full plot height (both TX and RX sections in split plot)
- Same colors, styles, and label positioning

### REQ-16: Fallback When actualStartTime Missing

If `actualStartTime` is not available (legacy data, first render before traffic starts):
- Show only the scheduled time marker
- Use existing status-based coloring (pending/active/completed)
- When `actualStartTime` becomes available, switch to two-marker display

## UI Mockup - Timeline Log

**Before (confusing):**
```
20:57:57 ▶ ▶ EVENT: CH1 @ 75%
20:57:58 i 📊 CH 1: 46.1 Mbps
20:58:01 i 📊 CH 1: 50.3 Mbps
20:58:05 i ⏳ Cooldown: 4s remaining
20:58:09 ✓ ✓ SEGMENT COMPLETE: "CH1 @ 50%" - 48 Mbps
```

**After (clear):**
```
20:57:57 ▶ ▶ SEGMENT ENDING: "CH1 @ 50%"
20:57:58 i 📊 CH 1: 50.3 Mbps (final)
20:58:05 i ⏳ Cooldown: 4s remaining
20:58:09 ✓ ✓ SEGMENT COMPLETE: "CH1 @ 50%" - 48 Mbps
20:58:09 ▶ ▶ SEGMENT STARTED: "CH1 @ 75%"
20:58:10 i 📊 CH 1: 72.5 Mbps
```

## UI Mockup - Plot Markers

**Before (single marker, misaligned):**
```
Throughput (Mbps)
    │
100 ┤
    │
 75 ┤                     ┌─────────────────
    │                     │
 50 ┤─────────────────────┘
    │         │
 25 ┤         │ ← Single marker at scheduled time
    │         │   but data continues for 12 more seconds
  0 ┼─────────┼───────────────────────────────────►
           "75%"                              Time
```

**After (two markers, clear transition):**
```
Throughput (Mbps)
    │
100 ┤
    │
 75 ┤                              ┌─────────────────
    │         ░░░░░░░░░░░░░░░░░░░░│
 50 ┤─────────░░░ Transition Zone ░│
    │         │                   │
 25 ┤         │                   │
    │   [amber dashed]      [blue solid]
  0 ┼─────────┼───────────────────┼─────────────────►
         "END: 50%"          "START: 75%"       Time
```

The amber zone shows the cooldown/transition period where old data is still being processed.

## Sequence Diagram

```
Timer hits next event time
         │
         ▼
┌─────────────────────────┐
│ SEGMENT ENDING: "50%"   │ ← Log transition initiated
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│ Stop current iperf      │
│ (buffered data arrives) │
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│ Cooldown period         │
│ (fetch RX metrics)      │
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│ SEGMENT COMPLETE: "50%" │ ← Log segment finished
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│ Start new iperf         │
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│ SEGMENT STARTED: "75%"  │ ← Log new segment active
└─────────────────────────┘
```

## Acceptance Criteria

### Logging
1. [ ] "EVENT: {name}" log no longer appears prematurely
2. [ ] "SEGMENT ENDING" appears when transition begins
3. [ ] "SEGMENT COMPLETE" appears after cooldown/RX fetch (existing behavior)
4. [ ] "SEGMENT STARTED" appears when new traffic actually begins
5. [ ] First segment shows only "SEGMENT STARTED" (no ending)
6. [ ] Last segment shows only "SEGMENT COMPLETE" (no started after)
7. [ ] Log colors match specification (amber/green/blue)
8. [ ] No data from new segment appears before "SEGMENT STARTED"
9. [ ] No "SEGMENT COMPLETE" appears before "SEGMENT ENDING"

### Plot Markers
10. [ ] TimelineEvent type includes optional `actualStartTime` field
11. [ ] Backend emits `segment_started` event with actual start time
12. [ ] Frontend updates events with `actualStartTime` when received
13. [ ] ENDING marker (amber dashed) appears at scheduled time
14. [ ] STARTED marker (blue solid) appears at actual start time
15. [ ] First segment shows only STARTED marker (no ENDING)
16. [ ] Transition zone shaded between ENDING and STARTED (optional)
17. [ ] Both ThroughputPlot and SplitThroughputPlot implement two-marker behavior
18. [ ] Fallback to single marker when `actualStartTime` not available
19. [ ] Labels clearly distinguish "END: {name}" vs "START: {name}"

## Files to Modify

| File | Changes |
|------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts` | Update event logging logic, handle `segment_started` events |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/services/session_manager.py` | Emit correct log messages and `segment_started` events with actual time |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/types/shared.ts` | Add LOG_TYPES constants |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/types/index.ts` | Export LOG_TYPES, LogType |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/ThroughputPlot.tsx` | Update `drawEventMarkers` for two-marker behavior |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/SplitThroughputPlot.tsx` | Update event marker drawing for two-marker behavior (depends on SOW-072) |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/types.ts` | Add `actualStartTime` to TimelineEvent interface |

## Dependencies

- **SOW-072: Split Plot Integration** - SplitThroughputPlot.tsx is created in SOW-072. This SOW depends on SOW-072 being completed first, or the SplitThroughputPlot changes can be deferred until after SOW-072 is implemented.

## Priority

Medium - UX polish that improves test monitoring clarity.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW - logging clarity |
| 1.1 | 2026-01-15 | Claude | Added plot marker requirements (REQ-9 to REQ-16) for two-marker transitions |
| 1.2 | 2026-01-15 | Claude | Audit fixes: Full absolute file paths, TimelineEvent location clarified (LoadTest/types.ts:24-37), LOG_TYPES location specified (types/shared.ts), SplitThroughputPlot dependency on SOW-072 noted |
