# SOW-095: ThroughputPlot Canvas Performance Optimization

## Overview
Optimize the ThroughputPlot component to reduce excessive canvas redraws and improve rendering performance during active testing.

## Problem Statement
The `ThroughputPlot` component at `packages/kiosk-ui/src/components/LoadTest/ThroughputPlot.tsx` has performance issues:

1. **16 dependencies** in the useEffect dependency array (line 290)
2. Canvas redraws on ANY dependency change, even unrelated ones
3. History array recreated on every metrics update
4. No throttling during active testing (redraws at 1-2Hz)
5. ResizeObserver runs in parallel with effect tracking

## Current Implementation
```typescript
// Lines 263-290
useEffect(() => {
  // ... canvas rendering code ...
  drawThroughputMode(ctx, width, height, now, windowMs, history, channels,
    yMin, yMax, ySteps, yUnit, segmentBoundaries, events, elapsed,
    rxMetrics, showRxOverlay, feedbackMarkers, targetBandwidths);
}, [history, metricsHistory, channels, yMin, yMax, ySteps, yUnit,
    windowSize, dimensions, mode, segmentBoundaries, isLidar, events,
    elapsed, rxMetrics, showRxOverlay, feedbackMarkers, targetBandwidths]);
```

## Requirements

### R1: Throttle Canvas Updates
Add requestAnimationFrame throttling to prevent excessive redraws:

```typescript
const frameRequestRef = useRef<number>();
const lastDrawTimeRef = useRef<number>(0);
const MIN_DRAW_INTERVAL = 50; // 20fps max

const scheduleRedraw = useCallback(() => {
  if (frameRequestRef.current) return;

  frameRequestRef.current = requestAnimationFrame((timestamp) => {
    frameRequestRef.current = undefined;

    if (timestamp - lastDrawTimeRef.current < MIN_DRAW_INTERVAL) {
      scheduleRedraw(); // Reschedule if too soon
      return;
    }

    lastDrawTimeRef.current = timestamp;
    drawCanvas();
  });
}, [drawCanvas]);

// Cleanup on unmount
useEffect(() => {
  return () => {
    if (frameRequestRef.current) {
      cancelAnimationFrame(frameRequestRef.current);
    }
  };
}, []);
```

### R2: Separate Static vs Dynamic Dependencies
Split the draw effect into:
1. Static config (dimensions, mode, yScale) - redraw immediately
2. Dynamic data (history, metrics) - throttled redraw

```typescript
// Static config changes - immediate redraw
useEffect(() => {
  drawCanvas();
}, [dimensions, mode, yMin, yMax, ySteps, yUnit, windowSize]);

// Dynamic data changes - throttled
useEffect(() => {
  scheduleRedraw();
}, [history, metricsHistory, elapsed, rxMetrics, feedbackMarkers]);
```

### R3: Memoize History Array
Prevent unnecessary array recreation:

```typescript
const stableHistory = useMemo(() => {
  // Only create new array if data actually changed
  return history;
}, [JSON.stringify(history.map(h => h.timestamp))]);
```

### R4: Use OffscreenCanvas for Complex Rendering
For static elements (grid, labels), render to offscreen canvas once:

```typescript
const staticCanvasRef = useRef<OffscreenCanvas>();

const renderStaticElements = useCallback(() => {
  if (!staticCanvasRef.current) {
    staticCanvasRef.current = new OffscreenCanvas(width, height);
  }
  const ctx = staticCanvasRef.current.getContext('2d');
  drawGrid(ctx, ...);
  drawYAxis(ctx, ...);
  drawXAxis(ctx, ...);
}, [width, height, yMin, yMax, ySteps]);

const drawCanvas = useCallback(() => {
  const ctx = canvasRef.current?.getContext('2d');
  if (!ctx || !staticCanvasRef.current) return;

  // Blit static elements
  ctx.drawImage(staticCanvasRef.current, 0, 0);

  // Draw dynamic elements only
  drawDataLines(ctx, history, ...);
  drawMarkers(ctx, events, ...);
}, [history, events, ...]);
```

### R5: Batch State Updates
Combine multiple state setters to reduce render cycles:

```typescript
// Before - multiple state updates trigger multiple renders
setHistory([...]);
setElapsed(newElapsed);
setRxMetrics({...});

// After - batch updates
const updatePlotData = useCallback((newHistory, newElapsed, newRxMetrics) => {
  flushSync(() => {
    setHistory(newHistory);
    setElapsed(newElapsed);
    setRxMetrics(newRxMetrics);
  });
}, []);
```

### R6: Add Performance Monitoring (Development)
Add FPS counter for debugging:

```typescript
if (process.env.NODE_ENV === 'development') {
  const fpsRef = useRef<number[]>([]);
  // Track frame times and log average FPS every 5 seconds
}
```

## Files to Modify
| File | Changes |
|------|---------|
| `src/components/LoadTest/ThroughputPlot.tsx` | Implement all optimizations |
| `src/components/LoadTest/plotUtils.ts` | Extract static rendering helpers |

## Performance Targets
| Metric | Current | Target |
|--------|---------|--------|
| Redraws per second | 10-20 | ≤20 (capped) |
| Draw time per frame | 15-30ms | <16ms (60fps budget) |
| CPU usage during test | 40-60% | <30% |

## Acceptance Criteria
- [ ] requestAnimationFrame throttling implemented
- [ ] Static/dynamic dependency separation
- [ ] OffscreenCanvas for static elements
- [ ] No duplicate renders for same data
- [ ] CPU usage reduced during active testing
- [ ] Smooth 20fps rendering maintained
- [ ] No visual regressions

## Severity
**HIGH** - Performance bottleneck during active testing
