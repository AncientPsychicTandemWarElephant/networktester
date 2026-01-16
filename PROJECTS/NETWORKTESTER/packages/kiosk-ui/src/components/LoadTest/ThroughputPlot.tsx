// SOW-031: Throughput Plot for Load Test
// SOW-035: Added adaptive plot mode (throughput, quality, latency)
// SOW-035 Fix: Added full rendering for quality/latency modes and segment visualization
// SOW-054: Added event markers with vertical dashed lines and rotated labels
// SOW-055: Added RX data overlay with dashed lines for TX/RX comparison
// SOW-075: Added feedback markers for interference test correlation
// SOW-095: Canvas performance optimization with requestAnimationFrame throttling

import { memo, useMemo, useRef, useEffect, useState, useCallback } from 'react';
import type { ChannelMetrics, TimelineEvent } from './types';
import type { PlotMode, MetricsDataPoint, SegmentBoundary } from '../../types/plotMetrics';
import type { FeedbackSeverity } from '../InterferenceTest/types';

// SOW-075: Feedback marker for interference test
export interface FeedbackMarker {
  id: string;
  elapsedSeconds: number;
  icon: string;
  severity: FeedbackSeverity;
}

// SOW-055: RX metrics interval type
export interface RxInterval {
  start: number;
  end: number;
  throughput_mbps: number;
  bytes?: number;
}

// SOW-055: RX metrics per channel
export interface RxChannelMetrics {
  throughputMbps: number;
  totalBytes: number;
  durationSeconds: number;
  intervals: RxInterval[];
  mismatchPercent: number;
}
import {
  CHANNEL_COLORS,
  THROUGHPUT_WINDOW_SIZE,
  THROUGHPUT_PLOT_HEIGHT,
  THROUGHPUT_PLOT_PADDING,
} from './constants';
import { getPlotModeLabel, drawStaticElements, StaticElementsConfig } from './plotUtils';

// SOW-095: Performance optimization constants
const MIN_DRAW_INTERVAL_MS = 50; // 20fps max (50ms between frames)

// SOW-035: Mode-specific Y-axis configurations
const MODE_Y_CONFIG = {
  throughput: { max: 1000, unit: 'Mbps', steps: 5 },
  quality: { max: 10, unit: '%', steps: 5 },     // Loss % (0-10%)
  latency: { max: 100, unit: 'ms', steps: 5 },   // RTT ms (0-100ms)
} as const;

// Time window options in seconds
const TIME_WINDOW_OPTIONS = [5, 10, 30, 60, 120, 300] as const;

export interface ThroughputDataPoint {
  timestamp: number;
  values: Record<string, number>; // channel name -> Mbps
}

// Keep interface for compatibility but no longer used for Y-axis control
export interface ThroughputYAxisState {
  mode: 'auto' | 'fixed';
  fixedMax: number;
}

export interface ThroughputPlotProps {
  channelMetrics: ChannelMetrics[];      // Current metrics (for legend active state)
  history: ThroughputDataPoint[];         // Historical data for plotting (throughput only)
  metricsHistory?: MetricsDataPoint[];    // SOW-035: Full metrics history for quality/latency modes
  segmentBoundaries?: SegmentBoundary[];  // SOW-035: Segment boundaries for visualization
  events?: TimelineEvent[];               // SOW-054: Events for marker rendering
  elapsed?: number;                       // SOW-054: Elapsed test time in seconds (for event marker positioning)
  rxMetrics?: Record<string, RxChannelMetrics>;  // SOW-055: RX metrics per channel for overlay
  showRxOverlay?: boolean;                // SOW-055: Whether to show RX overlay (during cooldown)
  feedbackMarkers?: FeedbackMarker[];     // SOW-075: Feedback markers for interference test
  targetBandwidths?: Record<string, number>;  // SOW-088: Target bandwidth per channel (Mbps), 0 = MAX/no target
  windowSize?: number;                    // seconds, default 60
  channelCount?: number;                  // How many channels are enabled (filters plot)
  mode?: PlotMode;                        // SOW-035: Plot mode (throughput, quality, latency)
  yAxisState?: ThroughputYAxisState;      // Optional, no longer used
  onYAxisChange?: (state: ThroughputYAxisState) => void; // Optional, no longer used
}

const LOCALSTORAGE_KEY = 'networktester:throughput-window';

// Load window size from localStorage
function loadWindowSize(): number {
  try {
    const stored = localStorage.getItem(LOCALSTORAGE_KEY);
    if (stored) {
      const value = parseInt(stored, 10);
      if (TIME_WINDOW_OPTIONS.includes(value as typeof TIME_WINDOW_OPTIONS[number])) {
        return value;
      }
    }
  } catch {
    // Ignore parse errors
  }
  return THROUGHPUT_WINDOW_SIZE;
}

// Save window size to localStorage
function saveWindowSize(value: number): void {
  try {
    localStorage.setItem(LOCALSTORAGE_KEY, String(value));
  } catch {
    // Ignore storage errors
  }
}

// Keep for backwards compatibility
function loadYAxisState(): ThroughputYAxisState {
  return { mode: 'fixed', fixedMax: MODE_Y_CONFIG.throughput.max };
}

export const ThroughputPlot = memo(function ThroughputPlot({
  channelMetrics,
  history,
  metricsHistory = [],
  segmentBoundaries = [],
  events = [],  // SOW-054: Event markers
  elapsed = 0,  // SOW-054: Elapsed test time for event positioning
  rxMetrics,    // SOW-055: RX metrics for overlay
  showRxOverlay = false,  // SOW-055: Whether to show RX overlay
  feedbackMarkers = [],  // SOW-075: Feedback markers for interference test
  targetBandwidths = {},  // SOW-088: Target bandwidth per channel
  channelCount = 4,
  mode = 'throughput',
}: ThroughputPlotProps) {
  // SOW-035: Get mode label for display
  const modeLabel = getPlotModeLabel(mode);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
  const [windowSize, setWindowSize] = useState(() => loadWindowSize());
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  // SOW-095: Performance optimization refs
  const frameRequestRef = useRef<number>();
  const lastDrawTimeRef = useRef<number>(0);
  const staticCanvasRef = useRef<OffscreenCanvas | null>(null);
  const staticConfigRef = useRef<StaticElementsConfig | null>(null);

  // SOW-035: Mode-specific Y-axis configuration with adaptive scaling
  const yConfig = MODE_Y_CONFIG[mode];
  const yUnit = yConfig.unit;
  const ySteps = yConfig.steps;

  // Calculate adaptive yMax for throughput mode to show variance
  const yMax = useMemo(() => {
    if (mode !== 'throughput' || history.length === 0) {
      return yConfig.max;
    }

    // Get all throughput values from history
    const allValues: number[] = [];
    history.forEach(point => {
      Object.values(point.values).forEach(v => {
        if (v > 0) allValues.push(v);
      });
    });

    if (allValues.length === 0) {
      return yConfig.max;
    }

    const dataMin = Math.min(...allValues);
    const dataMax = Math.max(...allValues);
    const range = dataMax - dataMin;

    // If data is tightly clustered (variance < 20% of max), zoom in
    // to show the variance more clearly
    if (range < dataMax * 0.2 && dataMin > 0) {
      // Calculate a nice y-axis range centered on the data
      // Add 20% padding above and below the data range
      const padding = Math.max(range * 0.5, dataMax * 0.05); // At least 5% padding
      const adaptiveMin = Math.max(0, Math.floor((dataMin - padding) / 50) * 50);
      const adaptiveMax = Math.ceil((dataMax + padding) / 50) * 50;

      // Ensure we have at least 100 Mbps range for readability
      const adaptiveRange = adaptiveMax - adaptiveMin;
      if (adaptiveRange < 100) {
        return adaptiveMin + 100;
      }
      return adaptiveMax;
    }

    // Otherwise use the default fixed max
    return yConfig.max;
  }, [mode, history, yConfig.max]);

  // Calculate yMin for adaptive scaling (only used in throughput mode)
  const yMin = useMemo(() => {
    if (mode !== 'throughput' || history.length === 0) {
      return 0;
    }

    const allValues: number[] = [];
    history.forEach(point => {
      Object.values(point.values).forEach(v => {
        if (v > 0) allValues.push(v);
      });
    });

    if (allValues.length === 0) return 0;

    const dataMin = Math.min(...allValues);
    const dataMax = Math.max(...allValues);
    const range = dataMax - dataMin;

    // If data is tightly clustered, use adaptive min
    if (range < dataMax * 0.2 && dataMin > 0) {
      const padding = Math.max(range * 0.5, dataMax * 0.05);
      return Math.max(0, Math.floor((dataMin - padding) / 50) * 50);
    }

    return 0;
  }, [mode, history]);

  // SOW-035: Detect if lidar traffic (for quality mode label)
  // Check metricsHistory for traffic type info since ChannelMetrics doesn't have it
  const isLidar = useMemo(() => {
    if (metricsHistory.length === 0) return false;
    const latest = metricsHistory[metricsHistory.length - 1];
    return Object.values(latest.channels).some(ch => ch.trafficType?.startsWith('lidar-'));
  }, [metricsHistory]);

  // Get unique channels - prioritize current metrics, fall back to history
  // Filter to only show enabled channels based on channelCount
  const channels = useMemo(() => {
    // Get all channel names sorted (CH 1, CH 2, etc.)
    let allChannels: string[];
    if (channelMetrics.length > 0) {
      allChannels = channelMetrics.map(m => m.channel).sort();
    } else {
      const channelSet = new Set<string>();
      history.forEach(h => {
        Object.keys(h.values).forEach(ch => channelSet.add(ch));
      });
      allChannels = Array.from(channelSet).sort();
    }
    // Only include channels up to channelCount
    return allChannels.slice(0, channelCount);
  }, [channelMetrics, history, channelCount]);

  // Handle window size change
  const handleWindowSizeChange = useCallback((newSize: number) => {
    setWindowSize(newSize);
    saveWindowSize(newSize);
    setIsDropdownOpen(false);
  }, []);

  // Handle resize
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        setDimensions({ width, height: height || THROUGHPUT_PLOT_HEIGHT });
      }
    });

    resizeObserver.observe(canvas.parentElement!);
    return () => resizeObserver.disconnect();
  }, []);

  // SOW-095: Memoized static config for OffscreenCanvas invalidation
  const staticConfig = useMemo((): StaticElementsConfig => ({
    width: dimensions.width,
    height: dimensions.height,
    mode,
    yMin,
    yMax,
    ySteps,
    yUnit,
    windowSeconds: windowSize,
  }), [dimensions.width, dimensions.height, mode, yMin, yMax, ySteps, yUnit, windowSize]);

  // SOW-095: Core drawing function
  const drawCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || dimensions.width === 0 || dimensions.height === 0) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = dimensions.width * dpr;
    canvas.height = dimensions.height * dpr;
    ctx.scale(dpr, dpr);

    const width = dimensions.width;
    const height = dimensions.height;
    const now = Date.now();
    const windowMs = windowSize * 1000;

    // SOW-095: Use OffscreenCanvas for static elements (grid, axes) if config unchanged
    const configChanged = !staticConfigRef.current ||
      staticConfigRef.current.width !== staticConfig.width ||
      staticConfigRef.current.height !== staticConfig.height ||
      staticConfigRef.current.mode !== staticConfig.mode ||
      staticConfigRef.current.yMin !== staticConfig.yMin ||
      staticConfigRef.current.yMax !== staticConfig.yMax;

    if (configChanged || !staticCanvasRef.current) {
      // Re-render static elements to offscreen canvas
      try {
        staticCanvasRef.current = new OffscreenCanvas(width, height);
        const staticCtx = staticCanvasRef.current.getContext('2d');
        if (staticCtx) {
          drawStaticElements(staticCtx, staticConfig);
        }
        staticConfigRef.current = staticConfig;
      } catch {
        // OffscreenCanvas not supported, skip caching
        staticCanvasRef.current = null;
      }
    }

    // SOW-095: Blit static elements from offscreen canvas
    if (staticCanvasRef.current) {
      ctx.drawImage(staticCanvasRef.current, 0, 0);
    }

    // SOW-035: Quality mode uses split layout (two mini-plots)
    if (mode === 'quality') {
      drawQualityMode(ctx, width, height, now, windowMs, metricsHistory, channels, isLidar, segmentBoundaries, events, elapsed, feedbackMarkers, !staticCanvasRef.current);
    } else if (mode === 'latency') {
      drawLatencyMode(ctx, width, height, now, windowMs, metricsHistory, channels, segmentBoundaries, events, elapsed, feedbackMarkers, !staticCanvasRef.current);
    } else {
      // SOW-055: Pass rxMetrics and showRxOverlay to throughput mode
      // SOW-088: Pass targetBandwidths for target lines
      // SOW-095: Pass skipStatic flag if static canvas was blitted
      drawThroughputMode(ctx, width, height, now, windowMs, history, channels, yMin, yMax, ySteps, yUnit, segmentBoundaries, events, elapsed, rxMetrics, showRxOverlay, feedbackMarkers, targetBandwidths, !staticCanvasRef.current);
    }
  }, [dimensions, windowSize, mode, history, metricsHistory, channels, yMin, yMax, ySteps, yUnit, segmentBoundaries, isLidar, events, elapsed, rxMetrics, showRxOverlay, feedbackMarkers, targetBandwidths, staticConfig]);

  // SOW-095: Throttled redraw scheduler using requestAnimationFrame
  const scheduleRedraw = useCallback(() => {
    if (frameRequestRef.current) return; // Already scheduled

    frameRequestRef.current = requestAnimationFrame((timestamp) => {
      frameRequestRef.current = undefined;

      // Check if enough time has passed since last draw
      if (timestamp - lastDrawTimeRef.current < MIN_DRAW_INTERVAL_MS) {
        // Reschedule if too soon
        scheduleRedraw();
        return;
      }

      lastDrawTimeRef.current = timestamp;
      drawCanvas();
    });
  }, [drawCanvas]);

  // SOW-095: Cleanup animation frame on unmount
  useEffect(() => {
    return () => {
      if (frameRequestRef.current) {
        cancelAnimationFrame(frameRequestRef.current);
      }
    };
  }, []);

  // SOW-095: Static config changes trigger immediate redraw
  useEffect(() => {
    drawCanvas();
  }, [dimensions, mode, yMin, yMax, ySteps, yUnit, windowSize]); // eslint-disable-line react-hooks/exhaustive-deps

  // SOW-095: Dynamic data changes trigger throttled redraw
  useEffect(() => {
    scheduleRedraw();
  }, [history, metricsHistory, elapsed, rxMetrics, feedbackMarkers, events, segmentBoundaries, scheduleRedraw]);

  // Format window size for display
  const formatWindowSize = (seconds: number): string => {
    if (seconds >= 60) {
      return `${Math.floor(seconds / 60)}m`;
    }
    return `${seconds}s`;
  };

  // Determine empty state based on mode and available data
  const isEmpty = useMemo(() => {
    if (mode === 'throughput') return history.length === 0;
    return metricsHistory.length === 0;
  }, [mode, history, metricsHistory]);

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-1 h-full flex flex-col"
      data-testid="throughput-plot"
      aria-label="Channel throughput time-series chart"
    >
      {/* Canvas container - fills entire card, dropdown overlaid on top-right */}
      <div className="relative flex-1 min-h-0">
        <canvas
          ref={canvasRef}
          className="w-full h-full"
          aria-hidden="true"
        />

        {/* Time window dropdown - overlaid in top-right of plot area, moved left to be fully inside */}
        <div className="absolute top-1 right-3 z-10">
          <button
            type="button"
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="px-2 h-6 rounded text-xs font-medium bg-gray-800/80 hover:bg-gray-700 text-white transition-all focus-ring flex items-center gap-1 border border-gray-600"
            aria-label="Select time window"
            aria-expanded={isDropdownOpen}
            data-testid="throughput-window-button"
          >
            <span>{formatWindowSize(windowSize)}</span>
            <span className="text-xs">{isDropdownOpen ? '▲' : '▼'}</span>
          </button>

          {/* Dropdown menu */}
          {isDropdownOpen && (
            <div
              className="absolute top-[28px] right-0 bg-gray-800 border border-gray-600 rounded-lg shadow-2xl overflow-hidden z-50"
              data-testid="throughput-window-dropdown"
            >
              {TIME_WINDOW_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => handleWindowSizeChange(option)}
                  className={`w-full px-4 py-2 text-sm text-left transition-colors hover:bg-gray-700
                    ${windowSize === option ? 'bg-blue-600/20 text-blue-400' : 'text-white'}
                  `}
                  data-testid={`throughput-window-option-${option}`}
                >
                  {formatWindowSize(option)}
                </button>
              ))}
            </div>
          )}

          {/* Mode label - below the time dropdown */}
          <div className="mt-1 text-right">
            <span
              className="px-2 py-0.5 rounded text-xs font-bold bg-gray-800/80 text-gray-300 border border-gray-600"
              data-testid="throughput-mode-label"
            >
              {modeLabel}
            </span>
          </div>
        </div>

        {/* Empty state overlay - SOW-035: mode-specific message */}
        {isEmpty && (
          <div className="absolute inset-0 flex items-center justify-center text-gray-500 text-center px-4">
            {mode === 'throughput' && 'No throughput data'}
            {mode === 'quality' && 'Waiting for quality metrics...'}
            {mode === 'latency' && 'Waiting for latency metrics...'}
          </div>
        )}
      </div>
    </div>
  );
});

// ============================================================================
// Drawing Functions for Each Mode
// ============================================================================

function drawThroughputMode(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  now: number,
  windowMs: number,
  history: ThroughputDataPoint[],
  channels: string[],
  yMin: number,
  yMax: number,
  ySteps: number,
  yUnit: string,
  segmentBoundaries: SegmentBoundary[],
  events: TimelineEvent[],
  elapsed: number,
  rxMetrics?: Record<string, RxChannelMetrics>,  // SOW-055
  showRxOverlay?: boolean,  // SOW-055
  feedbackMarkers?: FeedbackMarker[],  // SOW-075
  targetBandwidths?: Record<string, number>,  // SOW-088
  drawStatic: boolean = true  // SOW-095: Skip static elements if already blitted
) {
  const plotWidth = width - THROUGHPUT_PLOT_PADDING.left - THROUGHPUT_PLOT_PADDING.right;
  const plotHeight = height - THROUGHPUT_PLOT_PADDING.top - THROUGHPUT_PLOT_PADDING.bottom;
  const yRange = yMax - yMin;

  // Clear
  ctx.clearRect(0, 0, width, height);

  // SOW-095: Only draw static elements if not already blitted from OffscreenCanvas
  if (drawStatic) {
    // Background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, THROUGHPUT_PLOT_PADDING.top, plotWidth, plotHeight);

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 1;

    // Horizontal grid lines (Y-axis) - now using yMin to yMax range
    for (let i = 0; i <= ySteps; i++) {
      const y = THROUGHPUT_PLOT_PADDING.top + (plotHeight * i) / ySteps;
      ctx.beginPath();
      ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
      ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
      ctx.stroke();

      // Y-axis label - calculate value from yMax down to yMin
      const value = yMax - (yRange * i) / ySteps;
      ctx.fillStyle = '#9ca3af';
      ctx.font = '12px monospace';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(`${Math.round(value)}`, THROUGHPUT_PLOT_PADDING.left - 8, y);
    }

    // Y-axis unit label
    ctx.fillStyle = '#9ca3af';
    ctx.font = '11px monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'top';
    ctx.fillText(yUnit, THROUGHPUT_PLOT_PADDING.left - 8, 2);

    // X-axis time labels
    drawXAxisLabels(ctx, plotWidth, plotHeight, windowMs / 1000);
  }

  // Draw segment boundaries (dynamic - depends on current time)
  drawSegmentBoundaries(ctx, segmentBoundaries, now, windowMs, plotWidth, plotHeight);

  // SOW-088: Draw target bandwidth lines for each channel
  if (targetBandwidths) {
    drawTargetLines(ctx, channels, targetBandwidths, plotWidth, plotHeight, yMin, yMax);
  }

  // Draw each channel line - pass yMin for proper scaling
  channels.forEach((channel) => {
    const color = CHANNEL_COLORS[channel] || '#888888';
    const validPoints = history.filter(
      (p) => p.timestamp >= now - windowMs && p.values[channel] !== undefined
    );

    if (validPoints.length < 1) return;

    drawLineWithRange(ctx, validPoints, channel, color, now, windowMs, plotWidth, plotHeight, yMin, yMax, (p) => p.values[channel]);
  });

  // SOW-055: Draw RX overlay if available
  if (showRxOverlay && rxMetrics) {
    drawRxOverlay(ctx, rxMetrics, channels, plotWidth, plotHeight, yMin, yMax, elapsed, windowMs / 1000);
  }

  // SOW-054: Draw event markers (SOW-066: now uses wall-clock time)
  drawEventMarkers(ctx, events, plotWidth, plotHeight, windowMs, elapsed, now);

  // SOW-075: Draw feedback markers
  if (feedbackMarkers && feedbackMarkers.length > 0) {
    drawFeedbackMarkers(ctx, feedbackMarkers, plotWidth, plotHeight, windowMs, elapsed, now);
  }
}

// SOW-055: Draw RX overlay with dashed lines
// Shows received throughput per channel during cooldown phase
function drawRxOverlay(
  ctx: CanvasRenderingContext2D,
  rxMetrics: Record<string, RxChannelMetrics>,
  channels: string[],
  plotWidth: number,
  plotHeight: number,
  yMin: number,
  yMax: number,
  _elapsed: number,  // Reserved for future RX interval time alignment
  windowSeconds: number
) {
  const yRange = yMax - yMin;
  if (yRange <= 0) return;

  channels.forEach((channel) => {
    // Map channel name to port name format used in rxMetrics
    // "CH 1" -> "port1"
    const portName = `port${channel.replace(/\D/g, '')}`;
    const metrics = rxMetrics[portName];

    if (!metrics || !metrics.intervals || metrics.intervals.length === 0) return;

    const color = CHANNEL_COLORS[channel] || '#888888';

    // Draw dashed line for RX data
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 3]);  // SOW-055: Dashed pattern per spec
    ctx.beginPath();

    let firstPoint = true;

    metrics.intervals.forEach((interval) => {
      // Calculate position in window
      // RX interval times are relative to segment start, need to offset
      // For now, draw from segment start position
      const intervalMidpoint = (interval.start + interval.end) / 2;

      // Check if interval is within visible window
      // Note: RX intervals are relative to segment start, which we approximate
      // as being within the current window since cooldown happens right after traffic
      if (intervalMidpoint > windowSeconds) return;

      // Position from right edge of plot (most recent = right)
      const positionInWindow = windowSeconds - intervalMidpoint;
      const x = THROUGHPUT_PLOT_PADDING.left + plotWidth - (positionInWindow / windowSeconds) * plotWidth;

      // Scale throughput to Y axis
      const throughput = interval.throughput_mbps;
      const normalizedValue = (throughput - yMin) / yRange;
      // Offset by -2px vertically per spec to avoid exact overlap with TX line
      const y = THROUGHPUT_PLOT_PADDING.top + plotHeight - normalizedValue * plotHeight - 2;
      const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + plotHeight));

      if (firstPoint) {
        ctx.moveTo(x, clampedY);
        firstPoint = false;
      } else {
        ctx.lineTo(x, clampedY);
      }
    });

    ctx.stroke();
    ctx.setLineDash([]);  // Reset dash pattern

    // Draw RX average indicator if significant mismatch
    if (metrics.mismatchPercent > 1.0) {
      // Draw a small warning indicator
      const avgY = THROUGHPUT_PLOT_PADDING.top + plotHeight - ((metrics.throughputMbps - yMin) / yRange) * plotHeight;
      const clampedAvgY = Math.max(THROUGHPUT_PLOT_PADDING.top + 10, Math.min(avgY, THROUGHPUT_PLOT_PADDING.top + plotHeight - 10));

      // Red highlight for mismatch > 1%
      ctx.fillStyle = '#ef4444';
      ctx.font = '10px monospace';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(`RX: ${metrics.throughputMbps.toFixed(0)} (-${metrics.mismatchPercent.toFixed(1)}%)`, THROUGHPUT_PLOT_PADDING.left + plotWidth - 5, clampedAvgY);
    }
  });
}

function drawQualityMode(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  now: number,
  windowMs: number,
  metricsHistory: MetricsDataPoint[],
  channels: string[],
  isLidar: boolean,
  segmentBoundaries: SegmentBoundary[],
  events: TimelineEvent[],
  elapsed: number,
  feedbackMarkers?: FeedbackMarker[],  // SOW-075
  drawStatic: boolean = true  // SOW-095: Skip static elements if already blitted
) {
  const plotWidth = width - THROUGHPUT_PLOT_PADDING.left - THROUGHPUT_PLOT_PADDING.right;
  const fullPlotHeight = height - THROUGHPUT_PLOT_PADDING.top - THROUGHPUT_PLOT_PADDING.bottom;

  // Split into two mini-plots with a small gap
  const gap = 10;
  const miniPlotHeight = (fullPlotHeight - gap) / 2;

  const topPlotTop = THROUGHPUT_PLOT_PADDING.top;
  const bottomPlotTop = THROUGHPUT_PLOT_PADDING.top + miniPlotHeight + gap;

  // Clear
  ctx.clearRect(0, 0, width, height);

  // SOW-095: Only draw static elements if not already blitted from OffscreenCanvas
  if (drawStatic) {
    // ---- TOP PLOT: Loss % ----
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, topPlotTop, plotWidth, miniPlotHeight);

    // Top plot grid and labels
    const lossMax = 10; // 0-10%
    const lossSteps = 5;
    drawMiniPlotGrid(ctx, topPlotTop, miniPlotHeight, plotWidth, lossMax, lossSteps, '%', 'Loss %');

    // ---- BOTTOM PLOT background and grid ----
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, bottomPlotTop, plotWidth, miniPlotHeight);

    // Bottom plot grid and labels
    const secondaryMax = isLidar ? 5 : 20; // OoO 0-5% or Jitter 0-20ms
    const secondaryUnit = isLidar ? 'OoO %' : 'Jitter ms';
    drawMiniPlotGrid(ctx, bottomPlotTop, miniPlotHeight, plotWidth, secondaryMax, 5, isLidar ? '%' : 'ms', secondaryUnit);

    // X-axis time labels at bottom
    drawXAxisLabels(ctx, plotWidth, fullPlotHeight, windowMs / 1000);
  }

  // Draw segment boundaries for top plot (dynamic)
  drawSegmentBoundariesInRegion(ctx, segmentBoundaries, now, windowMs, plotWidth, miniPlotHeight, topPlotTop);

  // Top plot loss data
  const lossMax = 10;

  // Draw loss lines for each channel
  channels.forEach((channel) => {
    const color = CHANNEL_COLORS[channel] || '#888888';
    const validPoints = metricsHistory.filter(
      (p) => p.timestamp >= now - windowMs && p.channels[channel] !== undefined
    );

    if (validPoints.length < 1) return;

    // Use frameLossPercent for video, lossPercent for lidar
    drawLineInRegion(ctx, validPoints, channel, color, now, windowMs, plotWidth, miniPlotHeight, topPlotTop, lossMax, (p) => {
      const ch = p.channels[channel];
      return ch?.frameLossPercent ?? ch?.lossPercent ?? 0;
    });
  });

  // Draw segment boundaries for bottom plot (dynamic)
  drawSegmentBoundariesInRegion(ctx, segmentBoundaries, now, windowMs, plotWidth, miniPlotHeight, bottomPlotTop);

  // Draw secondary metric lines (bottom plot data)
  const secondaryMax = isLidar ? 5 : 20; // OoO 0-5% or Jitter 0-20ms
  channels.forEach((channel) => {
    const color = CHANNEL_COLORS[channel] || '#888888';
    const validPoints = metricsHistory.filter(
      (p) => p.timestamp >= now - windowMs && p.channels[channel] !== undefined
    );

    if (validPoints.length < 1) return;

    drawLineInRegion(ctx, validPoints, channel, color, now, windowMs, plotWidth, miniPlotHeight, bottomPlotTop, secondaryMax, (p) => {
      const ch = p.channels[channel];
      return isLidar ? (ch?.outOfOrderPercent ?? 0) : (ch?.jitterMs ?? 0);
    });
  });

  // SOW-054: Draw event markers (SOW-066: now uses wall-clock time)
  drawEventMarkers(ctx, events, plotWidth, fullPlotHeight, windowMs, elapsed, now);

  // SOW-075: Draw feedback markers
  if (feedbackMarkers && feedbackMarkers.length > 0) {
    drawFeedbackMarkers(ctx, feedbackMarkers, plotWidth, fullPlotHeight, windowMs, elapsed, now);
  }
}

function drawLatencyMode(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  now: number,
  windowMs: number,
  metricsHistory: MetricsDataPoint[],
  channels: string[],
  segmentBoundaries: SegmentBoundary[],
  events: TimelineEvent[],
  elapsed: number,
  feedbackMarkers?: FeedbackMarker[],  // SOW-075
  _drawStatic: boolean = true  // SOW-095: Not used for latency mode (Y-axis auto-scales)
) {
  const plotWidth = width - THROUGHPUT_PLOT_PADDING.left - THROUGHPUT_PLOT_PADDING.right;
  const mainPlotHeight = height - THROUGHPUT_PLOT_PADDING.top - THROUGHPUT_PLOT_PADDING.bottom - 25; // Reserve space for success rate bar
  const successBarTop = THROUGHPUT_PLOT_PADDING.top + mainPlotHeight + 5;
  const successBarHeight = 15;

  // Clear
  ctx.clearRect(0, 0, width, height);

  // Background for main plot
  ctx.fillStyle = '#1f2937';
  ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, THROUGHPUT_PLOT_PADDING.top, plotWidth, mainPlotHeight);

  // Draw segment boundaries
  drawSegmentBoundariesInRegion(ctx, segmentBoundaries, now, windowMs, plotWidth, mainPlotHeight, THROUGHPUT_PLOT_PADDING.top);

  // RTT Y-axis (auto-scale based on data)
  let rttMax = 100;
  metricsHistory.forEach(p => {
    channels.forEach(ch => {
      const metrics = p.channels[ch];
      if (metrics?.rttMaxMs) {
        rttMax = Math.max(rttMax, metrics.rttMaxMs * 1.2);
      }
    });
  });
  rttMax = Math.ceil(rttMax / 10) * 10; // Round up to nearest 10

  // Grid and labels
  const rttSteps = 5;
  ctx.strokeStyle = '#374151';
  ctx.lineWidth = 1;

  for (let i = 0; i <= rttSteps; i++) {
    const y = THROUGHPUT_PLOT_PADDING.top + (mainPlotHeight * i) / rttSteps;
    ctx.beginPath();
    ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
    ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
    ctx.stroke();

    const value = rttMax - (rttMax * i) / rttSteps;
    ctx.fillStyle = '#9ca3af';
    ctx.font = '12px monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${Math.round(value)}`, THROUGHPUT_PLOT_PADDING.left - 8, y);
  }

  // Y-axis unit label
  ctx.fillStyle = '#9ca3af';
  ctx.font = '11px monospace';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'top';
  ctx.fillText('RTT ms', THROUGHPUT_PLOT_PADDING.left - 8, 2);

  // Draw RTT band (min-max shaded area) and average line for each channel
  channels.forEach((channel) => {
    const color = CHANNEL_COLORS[channel] || '#888888';
    const validPoints = metricsHistory.filter(
      (p) => p.timestamp >= now - windowMs && p.channels[channel] !== undefined
    );

    if (validPoints.length < 1) return;

    // Draw min-max band (shaded area)
    ctx.fillStyle = color + '30'; // 30% opacity
    ctx.beginPath();
    let firstPoint = true;

    // Draw upper edge (max values)
    validPoints.forEach((point) => {
      const ch = point.channels[channel];
      const maxVal = ch?.rttMaxMs ?? ch?.rttAvgMs ?? 0;
      const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
      const y = THROUGHPUT_PLOT_PADDING.top + mainPlotHeight - (maxVal / rttMax) * mainPlotHeight;
      const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + mainPlotHeight));

      if (firstPoint) {
        ctx.moveTo(x, clampedY);
        firstPoint = false;
      } else {
        ctx.lineTo(x, clampedY);
      }
    });

    // Draw lower edge (min values) in reverse
    for (let i = validPoints.length - 1; i >= 0; i--) {
      const point = validPoints[i];
      const ch = point.channels[channel];
      const minVal = ch?.rttMinMs ?? ch?.rttAvgMs ?? 0;
      const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
      const y = THROUGHPUT_PLOT_PADDING.top + mainPlotHeight - (minVal / rttMax) * mainPlotHeight;
      const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + mainPlotHeight));
      ctx.lineTo(x, clampedY);
    }

    ctx.closePath();
    ctx.fill();

    // Draw average RTT line
    drawLineInRegion(ctx, validPoints, channel, color, now, windowMs, plotWidth, mainPlotHeight, THROUGHPUT_PLOT_PADDING.top, rttMax, (p) => {
      return p.channels[channel]?.rttAvgMs ?? 0;
    });
  });

  // X-axis time labels
  const xSteps = 6;
  for (let i = 0; i <= xSteps; i++) {
    const x = THROUGHPUT_PLOT_PADDING.left + (plotWidth * i) / xSteps;
    const secondsAgo = (windowMs / 1000) - ((windowMs / 1000) * i) / xSteps;
    ctx.fillStyle = '#9ca3af';
    ctx.font = '12px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillText(
      secondsAgo === 0 ? 'now' : `-${Math.round(secondsAgo)}s`,
      x,
      THROUGHPUT_PLOT_PADDING.top + mainPlotHeight + 3
    );
  }

  // ---- SUCCESS RATE BAR ----
  // Get latest success rate (average across channels)
  let avgSuccessRate = 100;
  const latestPoint = metricsHistory[metricsHistory.length - 1];
  if (latestPoint) {
    let total = 0;
    let count = 0;
    channels.forEach(ch => {
      const rate = latestPoint.channels[ch]?.successRatePercent;
      if (rate !== undefined) {
        total += rate;
        count++;
      }
    });
    if (count > 0) avgSuccessRate = total / count;
  }

  // Background bar
  ctx.fillStyle = '#374151';
  ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, successBarTop, plotWidth, successBarHeight);

  // Filled portion
  const fillWidth = (avgSuccessRate / 100) * plotWidth;
  ctx.fillStyle = avgSuccessRate >= 98 ? '#22c55e' : avgSuccessRate >= 95 ? '#eab308' : '#ef4444';
  ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, successBarTop, fillWidth, successBarHeight);

  // Success rate text
  ctx.fillStyle = '#ffffff';
  ctx.font = '11px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(`Success: ${avgSuccessRate.toFixed(1)}%`, THROUGHPUT_PLOT_PADDING.left + plotWidth / 2, successBarTop + successBarHeight / 2);

  // SOW-054: Draw event markers (SOW-066: now uses wall-clock time)
  drawEventMarkers(ctx, events, plotWidth, mainPlotHeight, windowMs, elapsed, now);

  // SOW-075: Draw feedback markers
  if (feedbackMarkers && feedbackMarkers.length > 0) {
    drawFeedbackMarkers(ctx, feedbackMarkers, plotWidth, mainPlotHeight, windowMs, elapsed, now);
  }
}

// ============================================================================
// Helper Drawing Functions
// ============================================================================

// SOW-088: Draw horizontal target bandwidth lines for each channel
function drawTargetLines(
  ctx: CanvasRenderingContext2D,
  channels: string[],
  targetBandwidths: Record<string, number>,
  plotWidth: number,
  plotHeight: number,
  yMin: number,
  yMax: number
) {
  const yRange = yMax - yMin;
  if (yRange <= 0) return;

  channels.forEach((channel) => {
    const target = targetBandwidths[channel];
    // Skip if no target or target is 0 (MAX mode) or target is outside visible range
    if (!target || target <= 0 || target < yMin || target > yMax) return;

    const color = CHANNEL_COLORS[channel] || '#888888';

    // Calculate Y position
    const normalizedValue = (target - yMin) / yRange;
    const y = THROUGHPUT_PLOT_PADDING.top + plotHeight - normalizedValue * plotHeight;

    // Draw horizontal dashed line
    ctx.strokeStyle = color + '80';  // 50% opacity
    ctx.lineWidth = 1.5;
    ctx.setLineDash([8, 4]);
    ctx.beginPath();
    ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
    ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
    ctx.stroke();
    ctx.setLineDash([]);

    // Draw target label on right side
    ctx.fillStyle = color;
    ctx.font = 'bold 10px monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${target} Mbps`, THROUGHPUT_PLOT_PADDING.left + plotWidth - 5, y - 8);
  });
}

function drawSegmentBoundaries(
  ctx: CanvasRenderingContext2D,
  boundaries: SegmentBoundary[],
  now: number,
  windowMs: number,
  plotWidth: number,
  plotHeight: number
) {
  drawSegmentBoundariesInRegion(ctx, boundaries, now, windowMs, plotWidth, plotHeight, THROUGHPUT_PLOT_PADDING.top);
}

function drawSegmentBoundariesInRegion(
  ctx: CanvasRenderingContext2D,
  boundaries: SegmentBoundary[],
  now: number,
  windowMs: number,
  plotWidth: number,
  plotHeight: number,
  plotTop: number
) {
  boundaries.forEach(boundary => {
    if (boundary.time < now - windowMs || boundary.time > now) return;

    const x = THROUGHPUT_PLOT_PADDING.left + ((boundary.time - (now - windowMs)) / windowMs) * plotWidth;

    // Vertical dashed line
    ctx.strokeStyle = '#6b7280';
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(x, plotTop);
    ctx.lineTo(x, plotTop + plotHeight);
    ctx.stroke();
    ctx.setLineDash([]);

    // Segment name label
    ctx.fillStyle = '#9ca3af';
    ctx.font = '10px monospace';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'bottom';
    ctx.fillText(boundary.name, x + 3, plotTop - 2);

    // State indicator
    if (boundary.state === 'testing') {
      // Pulsing overlay for testing state
      ctx.fillStyle = '#3b82f620';
      ctx.fillRect(x, plotTop, plotWidth - (x - THROUGHPUT_PLOT_PADDING.left), plotHeight);
    } else if (boundary.state === 'pending') {
      // Gray background for pending
      ctx.fillStyle = '#37415120';
      ctx.fillRect(x, plotTop, plotWidth - (x - THROUGHPUT_PLOT_PADDING.left), plotHeight);
    }
  });
}

// SOW-054: Draw event markers on the plot
// Vertical dashed lines with -90° rotated labels
// SOW-066: Fixed to use wall-clock timestamps for consistent alignment with data points
// SOW-073: Two markers per event - scheduled (gray) and actual start (blue) if different
function drawEventMarkers(
  ctx: CanvasRenderingContext2D,
  events: TimelineEvent[],
  plotWidth: number,
  plotHeight: number,
  windowMs: number,
  elapsed: number,
  now: number
) {
  if (events.length === 0 || elapsed <= 0) return;

  // SOW-066: Calculate test start time from wall clock and elapsed seconds
  // This allows us to convert event.time (elapsed seconds) to wall-clock timestamps
  const testStartTime = now - elapsed * 1000;
  const windowStartTime = now - windowMs;

  // Calculate elapsed time bounds for filtering
  const windowSeconds = windowMs / 1000;
  const windowStartElapsed = Math.max(0, elapsed - windowSeconds);
  const windowEndElapsed = elapsed;

  // Filter events to those within visible window and skip t=0 (test start)
  const visibleEvents = events.filter(e =>
    e.time > 0 &&
    e.time >= windowStartElapsed &&
    e.time <= windowEndElapsed
  );
  if (visibleEvents.length === 0) return;

  // Determine if we should show labels (hide if > 8 events visible)
  const showLabels = visibleEvents.length <= 8;

  // SOW-073: Build list of all markers to draw (scheduled + actual)
  interface MarkerInfo {
    event: TimelineEvent;
    x: number;
    type: 'scheduled' | 'actual';
    offsetLabel: boolean;
  }

  const markers: MarkerInfo[] = [];

  visibleEvents.forEach((event, idx) => {
    // SOW-066: Convert event time to wall-clock timestamp
    const scheduledTimestamp = testStartTime + event.time * 1000;
    const scheduledX = THROUGHPUT_PLOT_PADDING.left + ((scheduledTimestamp - windowStartTime) / windowMs) * plotWidth;

    // Check if this event is close to the previous one (< 5% of window)
    const closeToPrevious = idx > 0 &&
      (event.time - visibleEvents[idx - 1].time) < (windowSeconds * 0.05);

    // Add scheduled marker (gray dashed)
    markers.push({
      event,
      x: scheduledX,
      type: 'scheduled',
      offsetLabel: closeToPrevious && (idx % 2 === 1),
    });

    // SOW-073: Add actual start marker if different from scheduled
    const actualStartTime = event.actualStartTime;
    if (actualStartTime !== undefined && Math.abs(actualStartTime - event.time) > 0.5) {
      // Only show if within visible window
      if (actualStartTime >= windowStartElapsed && actualStartTime <= windowEndElapsed) {
        const actualTimestamp = testStartTime + actualStartTime * 1000;
        const actualX = THROUGHPUT_PLOT_PADDING.left + ((actualTimestamp - windowStartTime) / windowMs) * plotWidth;
        markers.push({
          event,
          x: actualX,
          type: 'actual',
          offsetLabel: true, // Always offset to avoid overlap with scheduled
        });
      }
    }
  });

  // SOW-069: Calculate currentSegmentStart to determine event status
  const sortedEventTimes = events.map(e => e.time).sort((a, b) => a - b);
  const currentSegmentStart = sortedEventTimes.filter(t => t <= elapsed).pop() ?? 0;

  // SOW-069: Get event status based on current test progress
  function getEventStatus(eventTime: number): 'pending' | 'active' | 'completed' {
    if (eventTime < currentSegmentStart) return 'completed';
    if (eventTime === currentSegmentStart) return 'active';
    return 'pending';
  }

  // SOW-073: Marker styles - scheduled vs actual
  const MARKER_STYLES = {
    scheduled: {
      pending: { color: 'rgba(107, 114, 128, 0.5)', width: 1 },   // Gray 50%
      active: { color: '#6b7280', width: 1.5 },                   // Gray (scheduled time passed)
      completed: { color: '#6b7280', width: 1 },                  // Gray
    },
    actual: {
      pending: { color: 'rgba(59, 130, 246, 0.5)', width: 1 },    // Blue 50%
      active: { color: '#3b82f6', width: 2 },                     // Blue (traffic running)
      completed: { color: '#22c55e', width: 2 },                  // Green (segment done)
    },
  } as const;

  // Draw each marker
  markers.forEach(({ event, x, type, offsetLabel }) => {
    // Skip if outside plot bounds
    if (x < THROUGHPUT_PLOT_PADDING.left || x > THROUGHPUT_PLOT_PADDING.left + plotWidth) return;

    const status = getEventStatus(event.time);
    const style = MARKER_STYLES[type][status];

    // Vertical dashed line
    ctx.strokeStyle = style.color;
    ctx.lineWidth = style.width;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(x, THROUGHPUT_PLOT_PADDING.top);
    ctx.lineTo(x, THROUGHPUT_PLOT_PADDING.top + plotHeight);
    ctx.stroke();
    ctx.setLineDash([]);

    // Event label - only on scheduled marker to avoid clutter
    if (showLabels && type === 'scheduled') {
      ctx.save();
      ctx.fillStyle = status === 'pending' ? 'rgba(255, 255, 255, 0.5)' : 'rgba(255, 255, 255, 0.9)';
      ctx.font = 'bold 14px monospace';

      const labelX = x + 4 + (offsetLabel ? 18 : 0);
      const labelY = THROUGHPUT_PLOT_PADDING.top + 8;

      ctx.translate(labelX, labelY);
      ctx.rotate(-Math.PI / 2);

      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(event.name, 0, 0);

      ctx.restore();
    }

    // SOW-073 REQ-13: For actual markers, show small "▶" indicator
    if (type === 'actual' && status !== 'pending') {
      ctx.fillStyle = style.color;
      ctx.font = '10px monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'bottom';
      ctx.fillText('▶', x, THROUGHPUT_PLOT_PADDING.top - 2);
    }
  });
}

function drawMiniPlotGrid(
  ctx: CanvasRenderingContext2D,
  plotTop: number,
  plotHeight: number,
  plotWidth: number,
  yMax: number,
  ySteps: number,
  _unit: string,  // Used for future threshold line labels
  label: string
) {
  ctx.strokeStyle = '#374151';
  ctx.lineWidth = 1;

  for (let i = 0; i <= ySteps; i++) {
    const y = plotTop + (plotHeight * i) / ySteps;
    ctx.beginPath();
    ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
    ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
    ctx.stroke();

    const value = yMax - (yMax * i) / ySteps;
    ctx.fillStyle = '#9ca3af';
    ctx.font = '10px monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${value}`, THROUGHPUT_PLOT_PADDING.left - 5, y);
  }

  // Label
  ctx.fillStyle = '#9ca3af';
  ctx.font = '10px monospace';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'top';
  ctx.fillText(label, THROUGHPUT_PLOT_PADDING.left + 5, plotTop + 3);
}

function drawXAxisLabels(
  ctx: CanvasRenderingContext2D,
  plotWidth: number,
  plotHeight: number,
  windowSeconds: number
) {
  const xSteps = 6;
  for (let i = 0; i <= xSteps; i++) {
    const x = THROUGHPUT_PLOT_PADDING.left + (plotWidth * i) / xSteps;
    ctx.beginPath();
    ctx.strokeStyle = '#374151';
    ctx.moveTo(x, THROUGHPUT_PLOT_PADDING.top);
    ctx.lineTo(x, THROUGHPUT_PLOT_PADDING.top + plotHeight);
    ctx.stroke();

    const secondsAgo = windowSeconds - (windowSeconds * i) / xSteps;
    ctx.fillStyle = '#9ca3af';
    ctx.font = '12px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillText(
      secondsAgo === 0 ? 'now' : `-${Math.round(secondsAgo)}s`,
      x,
      THROUGHPUT_PLOT_PADDING.top + plotHeight + 8
    );
  }
}

// Draw line with yMin/yMax range for adaptive scaling
function drawLineWithRange(
  ctx: CanvasRenderingContext2D,
  points: ThroughputDataPoint[],
  _channel: string,
  color: string,
  now: number,
  windowMs: number,
  plotWidth: number,
  plotHeight: number,
  yMin: number,
  yMax: number,
  getValue: (p: ThroughputDataPoint) => number | undefined
) {
  const yRange = yMax - yMin;
  if (yRange <= 0) return;

  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.beginPath();

  let firstPoint = true;

  points.forEach((point) => {
    const value = getValue(point);
    if (value === undefined) return;

    const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
    // Scale value within yMin-yMax range
    const normalizedValue = (value - yMin) / yRange;
    const y = THROUGHPUT_PLOT_PADDING.top + plotHeight - normalizedValue * plotHeight;
    const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + plotHeight));

    if (firstPoint) {
      ctx.moveTo(x, clampedY);
      firstPoint = false;
    } else {
      ctx.lineTo(x, clampedY);
    }
  });

  ctx.stroke();

  // Draw data point circles
  points.forEach((point) => {
    const value = getValue(point);
    if (value === undefined) return;

    const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
    const normalizedValue = (value - yMin) / yRange;
    const y = THROUGHPUT_PLOT_PADDING.top + plotHeight - normalizedValue * plotHeight;
    const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + plotHeight));

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, clampedY, 3, 0, Math.PI * 2);
    ctx.fill();
  });
}

function drawLineInRegion(
  ctx: CanvasRenderingContext2D,
  points: MetricsDataPoint[],
  _channel: string,  // Reserved for future per-channel styling
  color: string,
  now: number,
  windowMs: number,
  plotWidth: number,
  plotHeight: number,
  plotTop: number,
  yMax: number,
  getValue: (p: MetricsDataPoint) => number
) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.beginPath();

  let firstPoint = true;

  points.forEach((point) => {
    const value = getValue(point);

    const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
    const y = plotTop + plotHeight - (value / yMax) * plotHeight;
    const clampedY = Math.max(plotTop, Math.min(y, plotTop + plotHeight));

    if (firstPoint) {
      ctx.moveTo(x, clampedY);
      firstPoint = false;
    } else {
      ctx.lineTo(x, clampedY);
    }
  });

  ctx.stroke();

  // Draw data point circles
  points.forEach((point) => {
    const value = getValue(point);

    const x = THROUGHPUT_PLOT_PADDING.left + ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
    const y = plotTop + plotHeight - (value / yMax) * plotHeight;
    const clampedY = Math.max(plotTop, Math.min(y, plotTop + plotHeight));

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, clampedY, 2, 0, Math.PI * 2);
    ctx.fill();
  });
}

// SOW-075 REQ-8: Draw feedback markers on the plot
// Icons appear at top of plot with subtle vertical lines
function drawFeedbackMarkers(
  ctx: CanvasRenderingContext2D,
  markers: FeedbackMarker[],
  plotWidth: number,
  plotHeight: number,
  windowMs: number,
  elapsed: number,
  now: number
) {
  if (markers.length === 0 || elapsed <= 0) return;

  // Calculate test start time from wall clock and elapsed seconds
  const testStartTime = now - elapsed * 1000;
  const windowStartTime = now - windowMs;

  // Severity color map
  const severityColors: Record<string, string> = {
    info: '#22c55e',      // green
    warning: '#eab308',   // yellow
    critical: '#ef4444',  // red
  };

  // Filter markers to visible window
  const visibleMarkers = markers.filter(m => {
    const markerTime = testStartTime + m.elapsedSeconds * 1000;
    return markerTime >= windowStartTime && markerTime <= now;
  });

  visibleMarkers.forEach(marker => {
    const markerTime = testStartTime + marker.elapsedSeconds * 1000;
    const x = THROUGHPUT_PLOT_PADDING.left + ((markerTime - windowStartTime) / windowMs) * plotWidth;

    // Skip if outside plot bounds
    if (x < THROUGHPUT_PLOT_PADDING.left || x > THROUGHPUT_PLOT_PADDING.left + plotWidth) return;

    const color = severityColors[marker.severity] || '#6b7280';

    // Draw marker icon at top of plot
    ctx.fillStyle = color;
    ctx.font = '14px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillText(marker.icon, x, THROUGHPUT_PLOT_PADDING.top + 5);

    // Vertical dashed line (subtle)
    ctx.strokeStyle = color + '60';  // 60% opacity
    ctx.lineWidth = 1;
    ctx.setLineDash([2, 4]);
    ctx.beginPath();
    ctx.moveTo(x, THROUGHPUT_PLOT_PADDING.top + 20);
    ctx.lineTo(x, THROUGHPUT_PLOT_PADDING.top + plotHeight);
    ctx.stroke();
    ctx.setLineDash([]);
  });
}

// Export loadYAxisState for parent component to initialize state
export { loadYAxisState };
