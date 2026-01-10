// SOW-031: Throughput Plot for Load Test
// Updated: Removed Y-axis controls, fixed at 1000 Mbps, X-axis control in top-right

import { memo, useMemo, useRef, useEffect, useState, useCallback } from 'react';
import type { ChannelMetrics } from './types';
import {
  CHANNEL_COLORS,
  THROUGHPUT_WINDOW_SIZE,
  THROUGHPUT_PLOT_HEIGHT,
  THROUGHPUT_PLOT_PADDING,
} from './constants';

// Fixed Y-axis max at 1000 Mbps
const FIXED_Y_MAX = 1000;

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
  history: ThroughputDataPoint[];         // Historical data for plotting
  windowSize?: number;                    // seconds, default 60
  channelCount?: number;                  // How many channels are enabled (filters plot)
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
  return { mode: 'fixed', fixedMax: FIXED_Y_MAX };
}

export const ThroughputPlot = memo(function ThroughputPlot({
  channelMetrics,
  history,
  channelCount = 4,
}: ThroughputPlotProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
  const [windowSize, setWindowSize] = useState(() => loadWindowSize());
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  // Fixed Y-axis at 1000 Mbps
  const yMax = FIXED_Y_MAX;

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

  // Draw the plot
  useEffect(() => {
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
    const plotWidth = width - THROUGHPUT_PLOT_PADDING.left - THROUGHPUT_PLOT_PADDING.right;
    const plotHeight = height - THROUGHPUT_PLOT_PADDING.top - THROUGHPUT_PLOT_PADDING.bottom;

    // Clear
    ctx.clearRect(0, 0, width, height);

    // Background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, THROUGHPUT_PLOT_PADDING.top, plotWidth, plotHeight);

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 1;

    // Horizontal grid lines (Y-axis)
    const ySteps = 5;
    for (let i = 0; i <= ySteps; i++) {
      const y = THROUGHPUT_PLOT_PADDING.top + (plotHeight * i) / ySteps;
      ctx.beginPath();
      ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
      ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
      ctx.stroke();

      // Y-axis label
      const value = yMax - (yMax * i) / ySteps;
      ctx.fillStyle = '#9ca3af';
      ctx.font = '12px monospace';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(`${value}`, THROUGHPUT_PLOT_PADDING.left - 8, y);
    }

    // Y-axis unit label
    ctx.fillStyle = '#9ca3af';
    ctx.font = '11px monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'top';
    ctx.fillText('Mbps', THROUGHPUT_PLOT_PADDING.left - 8, THROUGHPUT_PLOT_PADDING.top - 20);

    // Vertical grid lines (X-axis - time)
    const xSteps = 6;
    const now = Date.now();
    const windowMs = windowSize * 1000;
    for (let i = 0; i <= xSteps; i++) {
      const x = THROUGHPUT_PLOT_PADDING.left + (plotWidth * i) / xSteps;
      ctx.beginPath();
      ctx.strokeStyle = '#374151';
      ctx.moveTo(x, THROUGHPUT_PLOT_PADDING.top);
      ctx.lineTo(x, THROUGHPUT_PLOT_PADDING.top + plotHeight);
      ctx.stroke();

      // X-axis label
      const secondsAgo = windowSize - (windowSize * i) / xSteps;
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

    // Draw each channel line
    channels.forEach((channel) => {
      const color = CHANNEL_COLORS[channel] || '#888888';

      // Filter points within window
      const validPoints = history.filter(
        (p) => p.timestamp >= now - windowMs && p.values[channel] !== undefined
      );

      if (validPoints.length < 1) return;

      // Draw line
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();

      let firstPoint = true;

      validPoints.forEach((point) => {
        const value = point.values[channel];
        if (value === undefined) return;

        const x =
          THROUGHPUT_PLOT_PADDING.left +
          ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
        const y =
          THROUGHPUT_PLOT_PADDING.top + plotHeight - (value / yMax) * plotHeight;

        // Clamp y to plot area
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
      validPoints.forEach((point) => {
        const value = point.values[channel];
        if (value === undefined) return;

        const x =
          THROUGHPUT_PLOT_PADDING.left +
          ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
        const y =
          THROUGHPUT_PLOT_PADDING.top + plotHeight - (value / yMax) * plotHeight;

        // Clamp y to plot area
        const clampedY = Math.max(THROUGHPUT_PLOT_PADDING.top, Math.min(y, THROUGHPUT_PLOT_PADDING.top + plotHeight));

        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(x, clampedY, 3, 0, Math.PI * 2);
        ctx.fill();
      });
    });
  }, [history, channels, yMax, windowSize, dimensions]);

  // Format window size for display
  const formatWindowSize = (seconds: number): string => {
    if (seconds >= 60) {
      return `${Math.floor(seconds / 60)}m`;
    }
    return `${seconds}s`;
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 h-full flex flex-col"
      data-testid="throughput-plot"
      aria-label="Channel throughput time-series chart"
    >
      {/* Header row with legend and time window selector */}
      <div className="flex items-center justify-between mb-2">
        {/* Legend (DOM element for accessibility) */}
        <div
          className="flex flex-wrap gap-4 text-sm"
          data-testid="throughput-legend"
          aria-label="Channel legend"
        >
          {channels.length > 0 ? (
            channels.map((channel) => (
              <div key={channel} className="flex items-center gap-2">
                <span
                  className="inline-block w-5 h-0.5"
                  style={{ backgroundColor: CHANNEL_COLORS[channel] || '#888888' }}
                />
                <span className="text-gray-300">{channel}</span>
              </div>
            ))
          ) : (
            <span className="text-gray-500">No channels</span>
          )}
        </div>

        {/* Time window dropdown - top-right corner */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="px-3 h-8 rounded-lg text-sm font-medium bg-gray-700 hover:bg-gray-600 text-white transition-all focus-ring flex items-center gap-2"
            aria-label="Select time window"
            aria-expanded={isDropdownOpen}
            data-testid="throughput-window-button"
          >
            <span>⏱</span>
            <span>{formatWindowSize(windowSize)}</span>
            <span className="text-xs">{isDropdownOpen ? '▲' : '▼'}</span>
          </button>

          {/* Dropdown menu */}
          {isDropdownOpen && (
            <div
              className="absolute top-[36px] right-0 bg-gray-800 border border-gray-600 rounded-lg shadow-2xl overflow-hidden z-50"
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
        </div>
      </div>

      {/* Canvas container - fills remaining space */}
      <div className="relative flex-1 min-h-0">
        <canvas
          ref={canvasRef}
          className="w-full h-full"
          aria-hidden="true"
        />

        {/* Empty state overlay */}
        {history.length === 0 && (
          <div className="absolute inset-0 flex items-center justify-center text-gray-500">
            No throughput data
          </div>
        )}
      </div>
    </div>
  );
});

// Export loadYAxisState for parent component to initialize state
export { loadYAxisState };
