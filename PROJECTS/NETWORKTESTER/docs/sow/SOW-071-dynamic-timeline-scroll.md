# SOW-071: Dynamic Timeline Scroll with Minimum Spacing

## Overview

Implement horizontal scrolling for the timeline panel that preserves time-proportional event positioning while ensuring minimum spacing between markers for readability.

## Problem Statement

1. **Dense Events Overlap**: Profiles like Matrix Sweep have 72 events. With percentage-based positioning in a fixed-width container, events that are close in time (e.g., 10 seconds apart) appear only ~3px apart - unreadable and untappable.

2. **Previous Approach Rejected**: Fixed-spacing layout (SOW-069 original design) loses time proportionality - events would appear evenly spaced regardless of when they actually occur.

## Solution

Dynamic container width that scales based on event density while preserving percentage-based positioning:

- Calculate minimum time gap between consecutive events
- If the natural pixel gap is below a threshold, expand the container
- Events remain at their proportional positions within the wider container
- Horizontal scroll enabled only when container exceeds viewport

## Requirements

### REQ-1: Dynamic Width Calculation

**Algorithm:**

```typescript
const MIN_SPACING_PX = 24;  // Minimum readable/tappable spacing

function calculateTimelineWidth(
  events: TimelineEvent[],
  viewportWidth: number,
  duration: number
): { innerWidth: number; scaleFactor: number } {
  if (events.length < 2 || duration <= 0) {
    return { innerWidth: viewportWidth, scaleFactor: 1 };
  }

  // Sort events by time
  const sortedTimes = events.map(e => e.time).sort((a, b) => a - b);

  // Find minimum gap between consecutive events
  let minGapSeconds = Infinity;
  for (let i = 1; i < sortedTimes.length; i++) {
    const gap = sortedTimes[i] - sortedTimes[i - 1];
    if (gap > 0 && gap < minGapSeconds) {
      minGapSeconds = gap;
    }
  }

  // If no valid gap found (all events at same time), use default
  if (minGapSeconds === Infinity || minGapSeconds === 0) {
    return { innerWidth: viewportWidth, scaleFactor: 1 };
  }

  // Calculate natural pixel gap at 100% width
  const naturalGapPx = (minGapSeconds / duration) * viewportWidth;

  // Calculate scale factor if gap is too small
  const scaleFactor = naturalGapPx < MIN_SPACING_PX
    ? MIN_SPACING_PX / naturalGapPx
    : 1;

  // Cap scale factor to prevent excessive width (max 10x)
  const cappedScale = Math.min(scaleFactor, 10);

  return {
    innerWidth: viewportWidth * cappedScale,
    scaleFactor: cappedScale,
  };
}
```

**Examples:**

| Scenario | Events | Duration | Min Gap | Natural Px | Scale | Inner Width | Scrolls? |
|----------|--------|----------|---------|------------|-------|-------------|----------|
| Sparse | 5 | 30 min | 5 min | 100px | 1.0 | 600px | No |
| Medium | 20 | 10 min | 30s | 30px | 1.0 | 600px | No |
| Dense | 72 | 30 min | 10s | 3.3px | 7.3 | 4380px | Yes |
| Very Dense | 100 | 5 min | 3s | 6px | 4.0 | 2400px | Yes |

### REQ-2: Scroll Container Structure

**Component Changes:**

```tsx
// TimelinePanel.tsx

// Calculate dynamic width
const { innerWidth, scaleFactor } = useMemo(() =>
  calculateTimelineWidth(events, containerWidth, duration),
  [events, containerWidth, duration]
);

const needsScroll = scaleFactor > 1;

// Scroll container wrapping the timeline bar
<div
  ref={scrollContainerRef}
  className={`relative ${needsScroll ? 'overflow-x-auto' : 'overflow-x-hidden'}`}
  onScroll={handleManualScroll}
  data-testid="timeline-scroll-container"
>
  <div
    className="relative h-[28px]"
    style={{ width: needsScroll ? `${innerWidth}px` : '100%' }}
  >
    {/* Background track - full width */}
    <div className="absolute top-1/2 left-0 right-0 h-1 bg-gray-700 rounded -translate-y-1/2" />

    {/* Events positioned by percentage within this container */}
    {eventPositions.map((event, idx) => (
      <div
        style={{ left: `${event.position}%` }}
        // ... marker content
      />
    ))}
  </div>
</div>
```

### REQ-3: Auto-Scroll Behavior

When test is running and timeline is scrollable:

1. **Auto-scroll enabled by default** when test starts
2. **Auto-scroll to active event** - centers active event in viewport
3. **Manual scroll disables auto-scroll** temporarily
4. **Auto-scroll re-enables** when currentSegmentStart changes (new event becomes active)

```typescript
const [autoScrollEnabled, setAutoScrollEnabled] = useState(true);
const lastSegmentRef = useRef<number | null>(null);

// Re-enable on event boundary
useEffect(() => {
  if (lastSegmentRef.current !== currentSegmentStart) {
    setAutoScrollEnabled(true);
    lastSegmentRef.current = currentSegmentStart;
  }
}, [currentSegmentStart]);

// Auto-scroll to active event
useEffect(() => {
  if (!autoScrollEnabled || !scrollContainerRef.current || !isRunning || !needsScroll) return;

  const activeIndex = events.findIndex(e => e.time === currentSegmentStart);
  if (activeIndex >= 0) {
    const element = scrollContainerRef.current.querySelector(
      `[data-testid="timeline-event-${activeIndex}"]`
    );
    element?.scrollIntoView({ behavior: 'smooth', inline: 'center' });
  }
}, [currentSegmentStart, autoScrollEnabled, events, isRunning, needsScroll]);

// Manual scroll handler
const handleManualScroll = useCallback(() => {
  if (needsScroll) {
    setAutoScrollEnabled(false);
  }
}, [needsScroll]);
```

### REQ-4: Visual Scroll Indicators

When scrollable, show subtle indicators that more content exists:

```
┌──────────────────────────────────────────────────────────┐
│ ◀ [●][●][●][●][●][●][●][●][●][●][●][●][●][●][●][●] ▶    │
│   ← fade                                    fade →       │
└──────────────────────────────────────────────────────────┘
```

**Implementation:**
- Left/right gradient overlays (pointer-events: none)
- Only visible when content is scrolled away in that direction
- Subtle white-to-transparent gradient

```tsx
{needsScroll && (
  <>
    {/* Left fade indicator */}
    <div
      className={`absolute left-0 top-0 bottom-0 w-8 pointer-events-none
        bg-gradient-to-r from-card to-transparent
        transition-opacity ${scrollLeft > 10 ? 'opacity-100' : 'opacity-0'}`}
    />
    {/* Right fade indicator */}
    <div
      className={`absolute right-0 top-0 bottom-0 w-8 pointer-events-none
        bg-gradient-to-l from-card to-transparent
        transition-opacity ${scrollLeft < maxScroll - 10 ? 'opacity-100' : 'opacity-0'}`}
    />
  </>
)}
```

### REQ-5: Touch/Mouse Scroll Support

**Scroll Methods:**
- Native horizontal scroll (touch drag, trackpad)
- Shift + mouse wheel for horizontal scroll
- Touch momentum scrolling enabled

```css
.timeline-scroll-container {
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;  /* Smooth momentum on iOS */
  scrollbar-width: thin;
  scrollbar-color: #4b5563 transparent;
}
```

### REQ-6: Playhead Behavior

The playhead must remain visible and track correctly:

**Option A (Recommended):** Playhead stays within scroll container
- Moves with the content as user scrolls
- Auto-scroll keeps it centered when enabled

**Option B (Alternative):** Fixed playhead overlay
- Playhead fixed at current viewport position
- Shows time position relative to visible window
- More complex implementation

Recommend **Option A** for simplicity.

### REQ-7: Start/Finish Flags

Start (🏁) and finish (🏆) flags behavior:

- Start flag: Always at left edge of inner container (0%)
- Finish flag: Always at right edge of inner container (100%)
- When scrolled, flags may be off-screen - this is expected
- Flags scroll with content (not fixed)

## UI Mockup

**No Scroll (sparse events):**
```
┌──────────────────────────────────────────────────────────┐
│ 🏁────[●]──────────[●]──────────[●]──────────[●]────🏆  │
│      Event A      Event B      Event C      Event D      │
└──────────────────────────────────────────────────────────┘
```

**With Scroll (dense events - viewport shows middle portion):**
```
┌──────────────────────────────────────────────────────────┐
│ ◀ ──[●]──[●]──[●]──[●]──[●]──[●]──[●]──[●]──[●]──[●]── ▶│
│    ← more                                    more →      │
└──────────────────────────────────────────────────────────┘
```

## Constants

```typescript
// Add to src/components/LoadTest/constants.ts

// SOW-071: Dynamic timeline scroll constants
export const TIMELINE_MIN_SPACING_PX = 24;  // Minimum px between event markers
export const TIMELINE_MAX_SCALE = 10;        // Maximum expansion factor (10x)
export const TIMELINE_SCROLL_INDICATOR_WIDTH = 32;  // Width of fade indicators
```

## Test IDs

| Element | Test ID |
|---------|---------|
| Scroll container | `timeline-scroll-container` |
| Inner content | `timeline-inner-content` |
| Left scroll indicator | `timeline-scroll-indicator-left` |
| Right scroll indicator | `timeline-scroll-indicator-right` |

## Acceptance Criteria

1. [ ] Sparse events (natural gap >= 24px) fit on single page without scroll
2. [ ] Dense events expand container and enable horizontal scroll
3. [ ] Events remain time-proportional (percentage-based positioning preserved)
4. [ ] Auto-scroll centers active event during test execution
5. [ ] Manual scroll temporarily disables auto-scroll
6. [ ] Auto-scroll re-enables at each event boundary
7. [ ] Touch drag scrolls timeline smoothly
8. [ ] Shift+wheel enables horizontal scroll on desktop
9. [ ] Scroll indicators show when content extends beyond viewport
10. [ ] Scale factor capped at 10x to prevent excessive width
11. [ ] Start/finish flags position correctly at container edges

## Files to Modify

| File | Changes |
|------|---------|
| `src/components/LoadTest/TimelinePanel.tsx` | Add scroll container, dynamic width calculation, auto-scroll logic |
| `src/components/LoadTest/constants.ts` | Add MIN_SPACING_PX, MAX_SCALE constants |

## Dependencies

- SOW-069: Timeline Event Status (status colors already implemented)

## Priority

High - Required for usability with dense profiles like Matrix Sweep.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
