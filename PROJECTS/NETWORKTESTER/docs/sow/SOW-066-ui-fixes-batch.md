# SOW-066: UI Fixes Batch - Rescan, Event Lines, Banner, Plot Mode

## Overview

**Status**: IMPLEMENTED
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Frontend (Settings, MainMenu, ThroughputPlot)

## Problem Statement

Four UI issues identified:

1. **Adapter Status Missing Rescan**: No button to refresh interface status without re-learning channels
2. **Plot Event Lines Mispositioned**: Vertical event markers don't align with data; appear static at 5m zoom
3. **Warning Banner Overlaps Buttons**: Banner at top of MainMenu overlaps navigation buttons
4. **Plot Mode Not Switching**: Plot stays on throughput mode even when video/lidar events are active

## Root Cause Analysis

### Event Line Positioning Bug

The throughput data and event markers use **different time references**:

**Data Points** (lines 1032, ThroughputPlot.tsx):
```javascript
const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
// point.timestamp = Unix epoch ms (e.g., 1705232456789)
// now = current Unix epoch ms
```

**Event Markers** (line 889, ThroughputPlot.tsx):
```javascript
const positionInWindow = event.time - windowStartElapsed;
const x = THROUGHPUT_PLOT_PADDING.left + (positionInWindow / windowSeconds) * plotWidth;
// event.time = elapsed seconds from test start (e.g., 30)
// windowStartElapsed = max(0, elapsed - windowSeconds)
```

**The Problem**: Data uses wall-clock `now`, events use `elapsed`. These aren't synchronized:
- Data slides left as `now` increases
- Events should slide too, but require `elapsed` to update in sync with `now`
- If `elapsed` lags or test start time isn't accounted for, events appear mispositioned

**Solution**: Convert event times to wall-clock timestamps using test start time, then use same positioning formula as data points.

### Plot Mode Not Switching

The `plotMode` is computed using `currentEventConfigs`:
```javascript
if (testState === 'running' && currentEventConfigs && currentEventConfigs.length > 0) {
  return detectPlotMode(currentEventConfigs);
}
```

If `currentEventConfigs` is empty or not updated when events change, mode stays on throughput.

## Requirements

### REQ-1: Add Rescan Button to Adapter Status

Add a secondary "RESCAN" button alongside RE-LEARN:
- RESCAN: Refreshes interface status display (calls `fetchInterfaceStatus()`)
- RE-LEARN: Reassigns channels (existing behavior)

```
┌─────────────────────────────────────────────────────────────┐
│ ADAPTER STATUS                                              │
├─────────────────────────────────────────────────────────────┤
│   CH1 (Tether)    ✓  eth1    10.42.0.50                    │
│   CH2             ✓  eth3    10.42.0.52                    │
│   ...                                                       │
├─────────────────────────────────────────────────────────────┤
│   [🔄 RESCAN]              [📷 RE-LEARN ADAPTERS]          │
│                                                             │
│   RESCAN: Refresh status   RE-LEARN: Reassign channels     │
└─────────────────────────────────────────────────────────────┘
```

### REQ-2: Fix Event Line Positioning

Convert event times to wall-clock timestamps for consistent positioning:

```javascript
// In drawEventMarkers, calculate event x-position using wall clock
// testStartTime = now - elapsed * 1000
const testStartTime = Date.now() - elapsed * 1000;

events.forEach(event => {
  const eventTimestamp = testStartTime + event.time * 1000;
  const x = THROUGHPUT_PLOT_PADDING.left +
    ((eventTimestamp - (now - windowMs)) / windowMs) * plotWidth;
  // Draw marker at x...
});
```

This ensures events scroll with the data as the window slides.

### REQ-3: Move Warning Banner to Footer

Move the "Agent not connected" warning from below header to inside footer:

**Current (broken)**:
```
┌─────────────────────────────────┐
│ Status Bar                      │
├─────────────────────────────────┤
│ ⚠ Agent not connected          │  ← Overlaps buttons below
├─────────────────────────────────┤
│   [LOAD]    [SCAN]              │
│   [INTERF]  [RESULTS]           │
├─────────────────────────────────┤
│ Footer                          │
└─────────────────────────────────┘
```

**Fixed**:
```
┌─────────────────────────────────┐
│ Status Bar                      │
├─────────────────────────────────┤
│   [LOAD]    [SCAN]              │
│   [INTERF]  [RESULTS]           │
├─────────────────────────────────┤
│ ⚠ Agent not connected          │  ← Inside footer area
│ v1.7.0 | 10.42.0.50 | Settings │
└─────────────────────────────────┘
```

### REQ-4: Fix Plot Mode Switching

Ensure `currentEventConfigs` is populated correctly during test execution:

1. When an event starts, update `currentEventConfigs` with that event's channel configurations
2. Verify `detectPlotMode()` receives configs with correct `trafficType` values
3. For video traffic (`video-hd`, `video-4k`), mode should switch to `'quality'`

Debug logging to add:
```javascript
console.log('[PlotMode] currentEventConfigs:', currentEventConfigs);
console.log('[PlotMode] detected mode:', plotMode);
```

## Implementation Plan

### Phase 1: Adapter Status Rescan Button

| Step | Task | File |
|------|------|------|
| 1.1 | Add RESCAN button to AdapterStatus | `components/Settings/AdapterStatus.tsx` |
| 1.2 | Style buttons in row layout | Same file |

### Phase 2: Event Line Fix

| Step | Task | File |
|------|------|------|
| 2.1 | Pass `now` to drawEventMarkers | `components/LoadTest/ThroughputPlot.tsx` |
| 2.2 | Calculate testStartTime from elapsed | Same file |
| 2.3 | Use wall-clock positioning for events | Same file |

### Phase 3: Warning Banner to Footer

| Step | Task | File |
|------|------|------|
| 3.1 | Add warning prop to Footer component | `components/common/Footer.tsx` |
| 3.2 | Update MainMenu to pass warning to Footer | `pages/MainMenu.tsx` |
| 3.3 | Remove WarningBanner from above main content | Same file |

### Phase 4: Plot Mode Debug & Fix

| Step | Task | File |
|------|------|------|
| 4.1 | Add debug logging for currentEventConfigs | `components/TestPage/TestPageLayout.tsx` |
| 4.2 | Verify event config structure in useTestEngine | `hooks/useTestEngine.ts` |
| 4.3 | Fix config population if needed | Same file |

## Acceptance Criteria

- [ ] RESCAN button refreshes adapter status without reassigning channels
- [ ] RE-LEARN button continues to work (reassigns channels)
- [ ] Event lines appear at correct positions relative to data
- [ ] Event lines scroll with data as time progresses
- [ ] At 5m zoom, events don't appear static while data moves
- [ ] Warning banner displays inside footer area, not above buttons
- [ ] Warning banner doesn't overlap any interactive elements
- [ ] Plot mode switches to 'quality' when video event is active
- [ ] Plot mode switches to 'latency' when RS485 event is active
- [ ] Plot mode returns to 'throughput' when bulk event is active

## Test IDs

| Element | Test ID |
|---------|---------|
| Rescan button | `rescan-button` |
| Footer warning | `footer-warning-banner` |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Event line math incorrect | Medium | Test with various window sizes |
| Mode detection breaks | Medium | Add logging, test each traffic type |
| Footer warning hidden | Low | Style clearly, test on target display |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
