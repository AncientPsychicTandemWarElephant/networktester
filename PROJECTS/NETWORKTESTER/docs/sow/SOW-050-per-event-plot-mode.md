# SOW-050: Per-Event Plot Mode Switching

## Overview

**Status**: IMPLEMENTED
**Priority**: HIGH
**Estimated Complexity**: Low
**Affected Components**: Frontend (useTestEngine, TestPageLayout, ThroughputPlot)
**Dependencies**: SOW-035 (Adaptive Plot Visualization)

## Problem Statement

Currently, the plot mode (throughput/quality/latency) is determined by analyzing the **entire profile's channel configs** at the start. This means if a profile has:
- Event 1: VIDEO-1080P60
- Event 2: VIDEO-4K30
- Event 3: BULK-TCP (TCP MAX)

The plot will show **THROUGHPUT** mode for the entire test because the profile contains bulk traffic. The user expects the plot to show:
- QUALITY mode during Event 1 and Event 2 (video tests)
- THROUGHPUT mode during Event 3 (bulk test)

## Current Behavior

```
TestPageLayout.tsx:
const plotMode = useMemo(() => {
  const activeConfigs = channelConfigs.slice(0, channelCount);
  return detectPlotMode(activeConfigs);  // Uses STATIC profile config
}, [channelConfigs, channelCount]);
```

The `channelConfigs` is the profile's default configuration, not the currently executing event's configuration.

## Proposed Solution

### Approach

1. Track the **current segment's channel configs** in `useTestEngine`
2. Expose `currentEventConfigs` in the hook's return value
3. In `TestPageLayout`, use `currentEventConfigs` for mode detection when test is running
4. Fall back to profile's `channelConfigs` when idle

### Data Flow

```
Backend (poll response)
    └─> currentSegment.channel_configs
        └─> useTestEngine state: currentEventConfigs
            └─> TestPageLayout: plotMode = detectPlotMode(currentEventConfigs || channelConfigs)
                └─> ThroughputPlot: mode={plotMode}
```

## Requirements

### REQ-1: Track Current Event Configs in useTestEngine

Add state to track the current segment's channel configurations:

```typescript
// In useTestEngine
const [currentEventConfigs, setCurrentEventConfigs] = useState<ChannelConfig[] | null>(null);

// When polling and processing segment data:
if (currentSegment && currentSegment.channel_configs) {
  // Convert backend format to ChannelConfig format
  const configs = currentSegment.channel_configs.map(cc => ({
    channel: fromBackendPort(cc.port), // port1 -> CH 1
    trafficType: cc.traffic_type,
  }));
  setCurrentEventConfigs(configs);
}

// When test completes or resets:
setCurrentEventConfigs(null);
```

### REQ-2: Expose currentEventConfigs in Hook Return

```typescript
export interface UseTestEngineReturn {
  // ... existing fields
  currentEventConfigs: ChannelConfig[] | null;  // NEW
}

return {
  // ... existing returns
  currentEventConfigs,
};
```

### REQ-3: Use currentEventConfigs for Mode Detection

In `TestPageLayout.tsx`:

```typescript
// SOW-050: Use current event configs for mode detection when test is running
const plotMode = useMemo(() => {
  // During test, use current event's configs if available
  if (testState === 'running' && currentEventConfigs && currentEventConfigs.length > 0) {
    return detectPlotMode(currentEventConfigs);
  }
  // Otherwise, use profile's default configs
  const activeConfigs = channelConfigs.slice(0, channelCount);
  return detectPlotMode(activeConfigs);
}, [testState, currentEventConfigs, channelConfigs, channelCount]);
```

### REQ-4: Reset on Test Completion

When the test completes or is stopped, `currentEventConfigs` should be set to `null` so the mode returns to the profile's default.

## Implementation Plan

### Phase 1: Add State to useTestEngine

| Step | Task | Files |
|------|------|-------|
| 1.1 | Add `currentEventConfigs` state | `hooks/useTestEngine.ts` |
| 1.2 | Update poll handler to set configs from segment | `hooks/useTestEngine.ts` |
| 1.3 | Reset configs on test completion/stop/reset | `hooks/useTestEngine.ts` |
| 1.4 | Add to return interface and return statement | `hooks/useTestEngine.ts` |

### Phase 2: Update TestPageLayout

| Step | Task | Files |
|------|------|-------|
| 2.1 | Destructure `currentEventConfigs` from hook | `TestPageLayout.tsx` |
| 2.2 | Update `plotMode` useMemo to use current event configs | `TestPageLayout.tsx` |

## Acceptance Criteria

- [ ] When running Event 1 (VIDEO), plot shows "QUALITY" mode
- [ ] When running Event 2 (VIDEO), plot shows "QUALITY" mode
- [ ] When running Event 3 (BULK-TCP), plot shows "THROUGHPUT" mode
- [ ] When test is idle, plot shows mode based on profile's default config
- [ ] Mode switches immediately when segment changes (within 1 poll cycle)
- [ ] Mode resets to profile default when test completes

## Test Scenarios

| Scenario | Event Traffic | Expected Mode |
|----------|---------------|---------------|
| MiniTest Event 1 | VIDEO-1080P60 | QUALITY |
| MiniTest Event 2 | VIDEO-1080P60 | QUALITY |
| MiniTest Event 3 | BULK-TCP | THROUGHPUT |
| RS485 only profile | RS485-STANDARD | LATENCY |
| Mixed video+bulk event | VIDEO + BULK-TCP | THROUGHPUT |
| Test idle | (profile default) | Based on profile |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Mode flickers during segment transition | Low | Mode only updates when segment has configs |
| Backend doesn't provide channel_configs | Medium | Fall back to profile configs |

## Dependencies

| SOW | Relationship |
|-----|--------------|
| SOW-035 | Provides `detectPlotMode()` function and mode types |
| SOW-034 | Event-chunked test method provides segment data |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-13 | Claude | Initial SOW |
