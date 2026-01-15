// SOW-070: Split TX/RX Throughput Plot
// Displays transmit data on top, receive data on bottom with aggregate delta

import { memo, useRef, useEffect, useMemo, useCallback, useState } from 'react';
import type { TimelineEvent } from './types';
import {
  SplitPlotDataPoint,
  RxDataState,
  DeltaPoint,
  calculateAggregateDelta,
  lttbDownsample,
  drawDataStateOverlay,
  drawPingInactiveState,
  drawErrorOverlay,
  getTrafficTypeYAxisLabel,
  SPLIT_PLOT_CHANNEL_COLORS,
  DELTA_LINE_COLOR,
  SPLIT_PLOT_CONFIG,
} from './plotUtils';
// EVENT_STATUS_COLORS imported but status colors are defined inline for canvas rendering

// ============================================================================
// Types
// ============================================================================

export interface SplitPlotProps {
  txData: SplitPlotDataPoint[];
  rxData: SplitPlotDataPoint[];
  rxStates?: RxDataState[];  // Per-segment RX state
  events: TimelineEvent[];
  channels: string[];
  trafficType: string;  // Primary traffic type for Y-axis label
  elapsed: number;  // Elapsed test time in seconds
  // windowMs prop removed - using windowSeconds state with dropdown
  height?: number;  // Total height (default 280)
  isConnected?: boolean;  // For connection lost detection
  isPingOnly?: boolean;  // If true, show inactive state
}

// Plot padding
const PADDING = {
  top: 15,
  right: 50,  // Extra space for delta Y-axis
  bottom: 25,
  left: 50,
};

// Time window options
const TIME_WINDOW_OPTIONS = [5, 10, 30, 60, 120, 300] as const;

// ============================================================================
// Component
// ============================================================================

export const SplitThroughputPlot = memo(function SplitThroughputPlot({
  txData,
  rxData,
  rxStates = [],
  events,
  channels,
  trafficType,
  elapsed,
  height = 280,
  isConnected = true,
  isPingOnly = false,
}: SplitPlotProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const animationRef = useRef<number>(0);
  const [windowSeconds, setWindowSeconds] = useState(60);
  const [showWindowDropdown, setShowWindowDropdown] = useState(false);

  const gap = SPLIT_PLOT_CONFIG.gap;
  const txHeight = (height - gap - PADDING.top - PADDING.bottom) * SPLIT_PLOT_CONFIG.txHeightRatio;
  const rxHeight = (height - gap - PADDING.top - PADDING.bottom) * SPLIT_PLOT_CONFIG.rxHeightRatio;

  // Calculate Y-axis scales independently
  const txYMax = useMemo(() => {
    if (txData.length === 0) return SPLIT_PLOT_CONFIG.minYRange;
    const max = Math.max(...txData.map(d => d.value));
    return Math.max(SPLIT_PLOT_CONFIG.minYRange, max * SPLIT_PLOT_CONFIG.yHeadroom);
  }, [txData]);

  const rxYMax = useMemo(() => {
    if (rxData.length === 0) return SPLIT_PLOT_CONFIG.minYRange;
    const max = Math.max(...rxData.map(d => d.value));
    return Math.max(SPLIT_PLOT_CONFIG.minYRange, max * SPLIT_PLOT_CONFIG.yHeadroom);
  }, [rxData]);

  // Delta Y-axis is 10% of TX max
  const deltaYMax = txYMax * SPLIT_PLOT_CONFIG.deltaYAxisRatio;

  // Calculate delta data
  const deltaData = useMemo(() => {
    return calculateAggregateDelta(txData, rxData, channels);
  }, [txData, rxData, channels]);

  // Calculate current segment start (for event status)
  const currentSegmentStart = useMemo(() => {
    if (events.length === 0) return 0;
    const startedEvents = events.filter(e => e.time <= elapsed);
    if (startedEvents.length === 0) return events[0]?.time ?? 0;
    return startedEvents[startedEvents.length - 1].time;
  }, [events, elapsed]);

  // Get event status
  const getEventStatus = useCallback((eventTime: number): 'pending' | 'active' | 'completed' => {
    if (eventTime < currentSegmentStart) return 'completed';
    if (eventTime === currentSegmentStart) return 'active';
    return 'pending';
  }, [currentSegmentStart]);

  // Y-axis label based on traffic type
  const yAxisLabel = getTrafficTypeYAxisLabel(trafficType);

  // Handle window change
  const handleWindowChange = useCallback((seconds: number) => {
    setWindowSeconds(seconds);
    setShowWindowDropdown(false);
  }, []);

  // Main render function
  const render = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const now = Date.now();
    const windowStartTime = now - windowSeconds * 1000;
    const actualWindowMs = windowSeconds * 1000;
    const canvasWidth = canvas.width;
    const canvasHeight = canvas.height;
    const plotAreaWidth = canvasWidth - PADDING.left - PADDING.right;

    // Clear canvas
    ctx.fillStyle = '#1f2937';  // gray-800
    ctx.fillRect(0, 0, canvasWidth, canvasHeight);

    // If ping only, show inactive state on both plots
    if (isPingOnly) {
      drawPingInactiveState(ctx, PADDING.left, PADDING.top, plotAreaWidth, txHeight);
      drawPingInactiveState(ctx, PADDING.left, PADDING.top + txHeight + gap, plotAreaWidth, rxHeight);
      return;
    }

    // If disconnected, show connection lost overlay
    if (!isConnected) {
      drawErrorOverlay(ctx, 0, 0, canvasWidth, canvasHeight, 'Connection Lost');
      return;
    }

    // --- TX Plot (top) ---
    const txPlotTop = PADDING.top;
    const txPlotBottom = PADDING.top + txHeight;

    // Draw TX grid
    drawGrid(ctx, PADDING.left, txPlotTop, plotAreaWidth, txHeight, txYMax, 5);

    // Draw TX Y-axis label
    ctx.save();
    ctx.fillStyle = 'rgba(255, 255, 255, 0.7)';
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'center';
    ctx.translate(12, txPlotTop + txHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yAxisLabel, 0, 0);
    ctx.restore();

    // Draw TX title
    ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
    ctx.font = 'bold 11px sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText('TX (Transmit)', PADDING.left, txPlotTop - 3);

    // Draw Delta Y-axis label (right side)
    ctx.save();
    ctx.fillStyle = DELTA_LINE_COLOR;
    ctx.font = '10px sans-serif';
    ctx.textAlign = 'center';
    ctx.translate(canvasWidth - 8, txPlotTop + txHeight / 2);
    ctx.rotate(Math.PI / 2);
    ctx.fillText('Delta', 0, 0);
    ctx.restore();

    // Draw TX data lines
    drawDataLines(ctx, txData, channels, PADDING.left, txPlotTop, plotAreaWidth, txHeight, txYMax, windowStartTime, actualWindowMs);

    // Draw delta line on TX plot (dashed purple)
    if (deltaData.length > 0) {
      drawDeltaLine(ctx, deltaData, PADDING.left, txPlotTop, plotAreaWidth, txHeight, deltaYMax, windowStartTime, actualWindowMs);
    }

    // --- Separator ---
    ctx.strokeStyle = '#4b5563';  // gray-600
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PADDING.left, txPlotBottom + gap / 2);
    ctx.lineTo(PADDING.left + plotAreaWidth, txPlotBottom + gap / 2);
    ctx.stroke();

    // --- RX Plot (bottom) ---
    const rxPlotTop = txPlotBottom + gap;
    const rxPlotBottom = rxPlotTop + rxHeight;

    // Draw RX grid
    drawGrid(ctx, PADDING.left, rxPlotTop, plotAreaWidth, rxHeight, rxYMax, 5);

    // Draw RX Y-axis label
    ctx.save();
    ctx.fillStyle = 'rgba(255, 255, 255, 0.7)';
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'center';
    ctx.translate(12, rxPlotTop + rxHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yAxisLabel, 0, 0);
    ctx.restore();

    // Draw RX title
    ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
    ctx.font = 'bold 11px sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText('RX (Receive)', PADDING.left, rxPlotTop - 3);

    // Draw RX data state overlays
    rxStates.forEach((state) => {
      if (state.state !== 'available') {
        const startX = PADDING.left + ((state.startTime * 1000 - windowStartTime) / actualWindowMs) * plotAreaWidth;
        const endX = PADDING.left + ((state.endTime * 1000 - windowStartTime) / actualWindowMs) * plotAreaWidth;

        if (endX > PADDING.left && startX < PADDING.left + plotAreaWidth) {
          const clampedStartX = Math.max(startX, PADDING.left);
          const clampedEndX = Math.min(endX, PADDING.left + plotAreaWidth);

          // Add test ID via canvas data attributes (for testing)
          ctx.save();
          drawDataStateOverlay(
            ctx,
            clampedStartX,
            clampedEndX,
            rxHeight,
            state.state === 'timeout' ? 'timeout' : state.state,
            rxPlotTop
          );
          ctx.restore();
        }
      }
    });

    // Draw RX data lines
    drawDataLines(ctx, rxData, channels, PADDING.left, rxPlotTop, plotAreaWidth, rxHeight, rxYMax, windowStartTime, actualWindowMs);

    // --- Event markers (span both plots) ---
    if (events.length > 0 && elapsed > 0) {
      const testStartTime = now - elapsed * 1000;

      events.forEach((event) => {
        if (event.time <= 0) return;  // Skip t=0

        const eventTimestamp = testStartTime + event.time * 1000;
        if (eventTimestamp < windowStartTime || eventTimestamp > now) return;

        const x = PADDING.left + ((eventTimestamp - windowStartTime) / actualWindowMs) * plotAreaWidth;

        // Get status and color
        const status = getEventStatus(event.time);
        const statusColors = {
          completed: '#22c55e',
          active: '#3b82f6',
          pending: 'rgba(107, 114, 128, 0.5)',
        };
        const color = statusColors[status];
        const lineWidth = status === 'active' ? 2 : 1;
        const dashed = status !== 'active';

        // Draw line spanning both plots
        ctx.strokeStyle = color;
        ctx.lineWidth = lineWidth;
        ctx.setLineDash(dashed ? [4, 4] : []);
        ctx.beginPath();
        ctx.moveTo(x, txPlotTop);
        ctx.lineTo(x, rxPlotBottom);
        ctx.stroke();
        ctx.setLineDash([]);

        // Draw event label at top (rotated -90°)
        ctx.save();
        ctx.fillStyle = status === 'pending' ? 'rgba(255, 255, 255, 0.5)' : 'rgba(255, 255, 255, 0.9)';
        ctx.font = 'bold 11px monospace';
        ctx.translate(x + 3, txPlotTop + 5);
        ctx.rotate(-Math.PI / 2);
        ctx.textAlign = 'right';
        ctx.fillText(event.name, 0, 0);
        ctx.restore();
      });
    }

    // --- Shared X-axis (bottom) ---
    ctx.strokeStyle = '#4b5563';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PADDING.left, rxPlotBottom);
    ctx.lineTo(PADDING.left + plotAreaWidth, rxPlotBottom);
    ctx.stroke();

    // X-axis time labels
    ctx.fillStyle = 'rgba(255, 255, 255, 0.6)';
    ctx.font = '10px sans-serif';
    ctx.textAlign = 'center';

    const xLabelCount = 5;
    for (let i = 0; i <= xLabelCount; i++) {
      const ratio = i / xLabelCount;
      const x = PADDING.left + ratio * plotAreaWidth;
      const secondsAgo = Math.round((1 - ratio) * windowSeconds);
      ctx.fillText(`-${secondsAgo}s`, x, rxPlotBottom + 15);
    }
  }, [txData, rxData, deltaData, rxStates, events, channels, elapsed, windowSeconds, txYMax, rxYMax, deltaYMax, yAxisLabel, isPingOnly, isConnected, getEventStatus, txHeight, rxHeight, gap]);

  // Animation loop (30 FPS)
  useEffect(() => {
    let lastFrame = 0;
    const frameInterval = 1000 / 30;  // 30 FPS

    const animate = (timestamp: number) => {
      if (timestamp - lastFrame >= frameInterval) {
        render();
        lastFrame = timestamp;
      }
      animationRef.current = requestAnimationFrame(animate);
    };

    animationRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [render]);

  // Resize handler
  useEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    const resizeObserver = new ResizeObserver(() => {
      const dpr = window.devicePixelRatio || 1;
      const rect = container.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = height * dpr;
      const ctx = canvas.getContext('2d');
      if (ctx) ctx.scale(dpr, dpr);
      render();
    });

    resizeObserver.observe(container);
    return () => resizeObserver.disconnect();
  }, [height, render]);

  return (
    <div
      ref={containerRef}
      className="relative w-full bg-gray-900 rounded-lg overflow-hidden"
      style={{ height }}
      data-testid="split-plot-container"
    >
      <canvas
        ref={canvasRef}
        className="w-full h-full"
        style={{ width: '100%', height: '100%' }}
      />

      {/* Time window selector */}
      <div className="absolute top-1 right-1">
        <button
          type="button"
          onClick={() => setShowWindowDropdown(!showWindowDropdown)}
          className="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded text-white"
          data-testid="split-plot-window-button"
        >
          {windowSeconds}s ▼
        </button>

        {showWindowDropdown && (
          <div
            className="absolute right-0 top-full mt-1 bg-gray-800 border border-gray-600 rounded shadow-lg z-10"
            data-testid="split-plot-window-dropdown"
          >
            {TIME_WINDOW_OPTIONS.map(opt => (
              <button
                key={opt}
                type="button"
                onClick={() => handleWindowChange(opt)}
                className={`block w-full px-3 py-1 text-xs text-left hover:bg-gray-700 ${
                  windowSeconds === opt ? 'text-blue-400' : 'text-white'
                }`}
              >
                {opt}s
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
});

// ============================================================================
// Helper Drawing Functions
// ============================================================================

function drawGrid(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number,
  yMax: number,
  steps: number
) {
  ctx.strokeStyle = 'rgba(75, 85, 99, 0.3)';  // gray-600 @ 30%
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 2]);

  // Horizontal lines
  for (let i = 0; i <= steps; i++) {
    const yPos = y + (i / steps) * height;
    ctx.beginPath();
    ctx.moveTo(x, yPos);
    ctx.lineTo(x + width, yPos);
    ctx.stroke();

    // Y-axis label
    const value = yMax * (1 - i / steps);
    ctx.fillStyle = 'rgba(255, 255, 255, 0.5)';
    ctx.font = '9px sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(value.toFixed(0), x - 5, yPos + 3);
  }

  ctx.setLineDash([]);
}

function drawDataLines(
  ctx: CanvasRenderingContext2D,
  data: SplitPlotDataPoint[],
  channels: string[],
  x: number,
  y: number,
  width: number,
  height: number,
  yMax: number,
  windowStart: number,
  windowMs: number
) {
  if (data.length === 0) return;

  // Group data by channel
  const byChannel = new Map<string, SplitPlotDataPoint[]>();
  data.forEach(point => {
    const existing = byChannel.get(point.channel) || [];
    existing.push(point);
    byChannel.set(point.channel, existing);
  });

  // Draw each channel
  channels.forEach(channel => {
    const channelData = byChannel.get(channel);
    if (!channelData || channelData.length < 2) return;

    const color = SPLIT_PLOT_CHANNEL_COLORS[channel] || '#ffffff';

    // Filter to visible range and sort
    const visible = channelData
      .filter(p => p.timestamp >= windowStart && p.timestamp <= windowStart + windowMs)
      .sort((a, b) => a.timestamp - b.timestamp);

    if (visible.length < 2) return;

    // Downsample if needed
    const points = visible.length > 1000
      ? lttbDownsample(
          visible.map(p => ({ x: p.timestamp, y: p.value })),
          1000
        )
      : visible.map(p => ({ x: p.timestamp, y: p.value }));

    // Draw line
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();

    points.forEach((point, i) => {
      const px = x + ((point.x - windowStart) / windowMs) * width;
      const py = y + height - (point.y / yMax) * height;

      if (i === 0) {
        ctx.moveTo(px, py);
      } else {
        ctx.lineTo(px, py);
      }
    });

    ctx.stroke();
  });
}

function drawDeltaLine(
  ctx: CanvasRenderingContext2D,
  data: DeltaPoint[],
  x: number,
  y: number,
  width: number,
  height: number,
  yMax: number,
  windowStart: number,
  windowMs: number
) {
  if (data.length < 2) return;

  // Filter to visible range
  const visible = data
    .filter(p => p.timestamp >= windowStart && p.timestamp <= windowStart + windowMs)
    .sort((a, b) => a.timestamp - b.timestamp);

  if (visible.length < 2) return;

  // Draw dashed purple line
  ctx.strokeStyle = DELTA_LINE_COLOR;
  ctx.lineWidth = 2;
  ctx.setLineDash([4, 4]);
  ctx.beginPath();

  visible.forEach((point, i) => {
    const px = x + ((point.timestamp - windowStart) / windowMs) * width;
    // Clamp to top if exceeds scale
    const clampedValue = Math.min(point.value, yMax);
    const py = y + height - (clampedValue / yMax) * height;

    if (i === 0) {
      ctx.moveTo(px, py);
    } else {
      ctx.lineTo(px, py);
    }
  });

  ctx.stroke();
  ctx.setLineDash([]);
}

export default SplitThroughputPlot;
