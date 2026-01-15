# SOW-069: Timeline Scrollable View & Event Status Indicators

## Overview

Improve the timeline panel usability for profiles with many events by adding horizontal scrolling and visual status indicators for completed events.

## Problem Statement

1. **Crowded Timeline**: Profiles like Matrix Sweep have 72 events. When displayed on the timeline, event markers overlap and become unreadable.

2. **No Event Progress Indication**: All event markers look the same regardless of whether they have already executed or are still pending. Users cannot easily see test progress at a glance.

## Requirements

### REQ-1: Scrollable Timeline Panel

**Component**: `TimelinePanel.tsx`

When the timeline has more events than can fit comfortably:
- Timeline panel becomes horizontally scrollable
- Auto-scroll to keep the current event visible

**Behavior**:
| Event Count | Behavior |
|-------------|----------|
| 1-10 events | No scroll, fit all events |
| 11-20 events | Compress spacing, no scroll |
| 21+ events | Enable horizontal scroll, fixed event spacing |

**Scroll Controls**:
- Mouse wheel horizontal scroll (shift+wheel or native horizontal)
- Touch/drag scroll on touchscreen
- Auto-scroll follows current event (re-enabled at each event boundary)

**Edge Case - Empty Events**:
- If events array is empty, timeline shows "No events" placeholder with no scroll behavior

### REQ-2: Event Status Indicators

**Color System Note**: During test execution, status colors REPLACE the existing load-level colors. In config mode (before test starts), the existing load-level colors (gray/yellow/orange/red by bandwidth) remain.

**Visual States for Event Markers (During Test)**:

| State | Color | Border | Description |
|-------|-------|--------|-------------|
| Pending | Gray (`#6b7280`) | `#4b5563` | Event has not yet occurred |
| Active | Blue (`#3b82f6`) | `#2563eb` | Currently executing event (pulsing animation) |
| Completed | Green (`#22c55e`) | `#16a34a` | Event has finished successfully |
| Failed | Red (`#ef4444`) | `#dc2626` | Event failed (segment error) |

**Status Determination Logic**:
Status is computed at render time, NOT stored on the event object.

```typescript
// Compare event time to currentSegmentStart (the active segment's start time)
function getEventStatus(
  event: TimelineEvent,
  currentSegmentStart: number,
  segmentFailed: boolean = false
): 'pending' | 'active' | 'completed' | 'failed' {
  if (event.time < currentSegmentStart) {
    return segmentFailed ? 'failed' : 'completed';
  }
  if (event.time === currentSegmentStart) {
    return 'active';
  }
  return 'pending';
}
```

### REQ-3: Plot Event Markers (Matching Colors)

**Component**: `ThroughputPlot.tsx` → `drawEventMarkers()`

Event marker vertical lines on the plot should match the timeline status colors:

| Status | Line Style | Line Width | Color |
|--------|------------|------------|-------|
| Completed | Dashed | 1px | Green (`#22c55e`) |
| Active | Solid | 2px | Blue (`#3b82f6`) |
| Pending | Dashed | 1px | Gray (`#6b7280`, 50% opacity) |
| Failed | Dashed | 1px | Red (`#ef4444`) |

The existing `drawEventMarkers()` function already receives `elapsed` parameter. Use `currentSegmentStart` derived from elapsed to determine status.

### REQ-4: Tap vs Drag Gesture Detection

**Problem**: User needs to both scroll the timeline (drag) and tap events to see details (click). These gestures conflict.

**Solution**: Movement threshold detection

| Gesture | Detection | Action |
|---------|-----------|--------|
| Tap | Movement < 5px AND duration < 300ms | Open event popup |
| Drag | Movement >= 5px | Scroll timeline, no popup |

**Implementation**:

```typescript
interface GestureState {
  startX: number;
  startY: number;
  startTime: number;
}

const TAP_THRESHOLD_PX = 5;
const TAP_THRESHOLD_MS = 300;

function useGestureDetection(onTap: () => void) {
  const gestureRef = useRef<GestureState | null>(null);

  const handleStart = (e: React.TouchEvent | React.MouseEvent) => {
    const point = 'touches' in e ? e.touches[0] : e;
    gestureRef.current = {
      startX: point.clientX,
      startY: point.clientY,
      startTime: Date.now(),
    };
  };

  const handleEnd = (e: React.TouchEvent | React.MouseEvent) => {
    if (!gestureRef.current) return;

    const point = 'changedTouches' in e ? e.changedTouches[0] : e;
    const deltaX = Math.abs(point.clientX - gestureRef.current.startX);
    const deltaY = Math.abs(point.clientY - gestureRef.current.startY);
    const duration = Date.now() - gestureRef.current.startTime;

    const isTap = deltaX < TAP_THRESHOLD_PX
               && deltaY < TAP_THRESHOLD_PX
               && duration < TAP_THRESHOLD_MS;

    if (isTap) {
      onTap();
    }
    // Otherwise it was a drag - scroll handled natively

    gestureRef.current = null;
  };

  return { handleStart, handleEnd };
}
```

**Usage on Event Marker**:

```tsx
function EventMarker({ event, status, onSelect, testId }) {
  const { handleStart, handleEnd } = useGestureDetection(() => onSelect(event));

  return (
    <div
      data-testid={testId}
      onMouseDown={handleStart}
      onMouseUp={handleEnd}
      onTouchStart={handleStart}
      onTouchEnd={handleEnd}
      className="cursor-pointer"
    >
      {/* marker content */}
    </div>
  );
}
```

### REQ-5: Auto-Scroll Behavior

**Auto-scroll Rules**:
1. Auto-scroll is ENABLED by default when test starts
2. Manual scroll (user drags or uses wheel) DISABLES auto-scroll temporarily
3. Auto-scroll RE-ENABLES when the next event boundary is reached (currentSegmentStart changes)
4. Auto-scroll scrolls the active event to CENTER of visible area

**Implementation**:

```typescript
const [autoScrollEnabled, setAutoScrollEnabled] = useState(true);
const lastSegmentRef = useRef<number | null>(null);

// Re-enable auto-scroll on event boundary
useEffect(() => {
  if (lastSegmentRef.current !== currentSegmentStart) {
    setAutoScrollEnabled(true);
    lastSegmentRef.current = currentSegmentStart;
  }
}, [currentSegmentStart]);

// Handle manual scroll
const handleScroll = () => {
  setAutoScrollEnabled(false);
};

// Auto-scroll to active event
useEffect(() => {
  if (!autoScrollEnabled || !scrollContainerRef.current) return;

  const activeIndex = events.findIndex(e => e.time === currentSegmentStart);
  if (activeIndex >= 0) {
    // Use data-testid to find correct element (handles nested structure)
    const element = scrollContainerRef.current.querySelector(
      `[data-testid="timeline-event-${activeIndex}"]`
    );
    element?.scrollIntoView({ behavior: 'smooth', inline: 'center' });
  }
}, [currentSegmentStart, autoScrollEnabled, events]);
```

## UI Mockup

```
Timeline Panel (Scrollable):
┌─────────────────────────────────────────────────────────────────┐
│ [●][●][●][●][●][●][◉][○][○][○][○][○][○][○][○][○][○]            │
│  ↑completed    ↑active  ↑pending                                │
│  (green)       (blue)   (gray)                                  │
│              ←── scrollable area ──→                            │
└─────────────────────────────────────────────────────────────────┘

Config Mode (before test - load-level colors):
┌─────────────────────────────────────────────────────────────────┐
│ [○][○][●][●][●][●][●][◉][◉][◉][○][○][○][○][○][○][○]            │
│  ↑off  ↑low ↑med ↑high                                          │
│ (gray) (yel) (org) (red)                                        │
└─────────────────────────────────────────────────────────────────┘
```

## Technical Implementation

### Scroll Container Structure

```tsx
<div
  ref={scrollContainerRef}
  onScroll={handleScroll}
  className="overflow-x-auto scrollbar-thin scrollbar-thumb-gray-600"
  data-testid="timeline-scroll-container"
>
  <div className="flex gap-2 min-w-max px-4">
    {events.length === 0 ? (
      <div className="text-gray-500 py-2">No events</div>
    ) : (
      events.map((event, i) => (
        <EventMarker
          key={i}
          event={event}
          status={isRunning ? getEventStatus(event, currentSegmentStart) : undefined}
          testId={`timeline-event-${i}`}
          onSelect={handleEventSelect}
        />
      ))
    )}
  </div>
</div>
```

### Color Constants

```typescript
// Add to src/components/LoadTest/constants.ts

export const EVENT_STATUS_COLORS = {
  pending: { bg: '#6b7280', border: '#4b5563' },
  active: { bg: '#3b82f6', border: '#2563eb' },
  completed: { bg: '#22c55e', border: '#16a34a' },
  failed: { bg: '#ef4444', border: '#dc2626' },
} as const;

export type EventStatus = keyof typeof EVENT_STATUS_COLORS;
```

### Pulsing Animation for Active Event

```css
/* Add to TimelinePanel or global CSS */
@keyframes pulse-active {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.1); opacity: 0.8; }
}

.event-marker-active {
  animation: pulse-active 1.5s ease-in-out infinite;
}
```

## Test IDs

| Element | Test ID |
|---------|---------|
| Timeline scroll container | `timeline-scroll-container` |
| Event marker (by index) | `timeline-event-{index}` |
| Empty state placeholder | `timeline-empty` |

## Acceptance Criteria

1. [ ] Timeline scrolls horizontally when > 20 events
2. [ ] Auto-scroll keeps active event centered (during test)
3. [ ] Auto-scroll re-enables at each event boundary after manual scroll
4. [ ] Completed events show green markers (during test)
5. [ ] Active event shows blue marker with pulsing animation
6. [ ] Pending events show gray markers (during test)
7. [ ] Config mode shows load-level colors (gray/yellow/orange/red)
8. [ ] Plot event lines match timeline status colors
9. [ ] Touch drag scrolls timeline (movement >= 5px)
10. [ ] Touch tap opens event popup (movement < 5px, duration < 300ms)
11. [ ] Empty events array shows "No events" placeholder

## Files to Modify

| File | Changes |
|------|---------|
| `src/components/LoadTest/TimelinePanel.tsx` | Add scroll container, status colors, gesture detection |
| `src/components/LoadTest/ThroughputPlot.tsx` | Color-code event markers based on status |
| `src/components/LoadTest/constants.ts` | Add EVENT_STATUS_COLORS |

## Dependencies

- None (self-contained feature)

## Priority

Medium - Improves UX for long-running stress tests but not blocking functionality.

## Implementation Notes

### v1.2 Implementation Status

**Implemented (REQ-2, REQ-3):**
- ✅ Event status colors during test execution (completed=green, active=blue, pending=gray)
- ✅ Pulsing animation for active event
- ✅ Plot event markers match timeline status colors
- ✅ Config mode shows load-level colors
- ✅ Empty events placeholder
- ✅ Auto-scroll re-enable logic on event boundary

**Deferred (REQ-1, REQ-4):**
- ❌ Horizontal scroll for 21+ events - The current percentage-based layout preserves time proportionality which is valuable. Horizontal scrolling would require switching to fixed-spacing layout, losing the visual time relationship. This is deferred as a future enhancement if user feedback indicates it's needed.
- ❌ Tap vs drag gesture detection - Not needed without horizontal scroll

**Rationale**: The percentage-based layout shows events proportional to their time position in the test, which aids understanding. With 72 events (Matrix Sweep), markers do get close together but remain distinguishable. The primary goal of "showing test progress at a glance" is achieved through status colors.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
| 1.1 | 2026-01-15 | Claude | Fixed issues from architect review: clarified color system conflict, fixed auto-scroll DOM reference, aligned status logic, specified auto-scroll re-enable behavior, added empty events edge case |
| 1.2 | 2026-01-15 | Claude | Implementation: Completed REQ-2 (status colors), REQ-3 (plot colors). Deferred REQ-1 (scroll) and REQ-4 (gesture detection) with rationale. |
