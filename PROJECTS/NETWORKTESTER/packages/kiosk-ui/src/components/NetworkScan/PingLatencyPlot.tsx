// SOW-022 + SOW-030: Ping Latency Plot with Y-axis controls

import { memo, useMemo, useRef, useEffect, useCallback } from 'react';
import type { WatchedDevice, WindowSize, YAxisState } from './types';
import { WARNING_LATENCY_MS, SPIKE_MULTIPLIER, Y_SCALE_STEPS } from './types';

export interface PingLatencyPlotProps {
  devices: WatchedDevice[];
  windowSize: WindowSize;
  yAxisState: YAxisState;
  onYAxisChange: (state: YAxisState) => void;
}

const PLOT_HEIGHT = 350;
const PLOT_PADDING = { top: 30, right: 60, bottom: 40, left: 60 };
const MIN_Y_MAX = 25;

export const PingLatencyPlot = memo(function PingLatencyPlot({
  devices,
  windowSize,
  yAxisState,
  onYAxisChange,
}: PingLatencyPlotProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const windowSeconds = windowSize;

  // Calculate auto Y-axis max
  const autoYMax = useMemo(() => {
    const allValues = devices
      .flatMap((d) => d.pingHistory)
      .map((p) => p.latencyMs)
      .filter((v): v is number => v !== null);

    if (allValues.length === 0) return MIN_Y_MAX;

    const maxValue = Math.max(...allValues, MIN_Y_MAX);

    // Round up to nice number
    if (maxValue <= 25) return 25;
    if (maxValue <= 50) return 50;
    if (maxValue <= 100) return 100;
    return Math.ceil(maxValue / 50) * 50;
  }, [devices]);

  // Use auto or fixed Y-max based on mode
  const yMax = yAxisState.mode === 'auto' ? autoYMax : yAxisState.fixedMax;

  // Y-axis control handlers
  const handleYIncrease = useCallback(() => {
    const currentIndex = Y_SCALE_STEPS.indexOf(yAxisState.fixedMax as typeof Y_SCALE_STEPS[number]);
    const nextIndex = currentIndex < Y_SCALE_STEPS.length - 1 ? currentIndex + 1 : currentIndex;
    const newMax = currentIndex === -1 ? 100 : Y_SCALE_STEPS[nextIndex];
    onYAxisChange({ mode: 'fixed', fixedMax: newMax });
  }, [yAxisState.fixedMax, onYAxisChange]);

  const handleYDecrease = useCallback(() => {
    const currentIndex = Y_SCALE_STEPS.indexOf(yAxisState.fixedMax as typeof Y_SCALE_STEPS[number]);
    const nextIndex = currentIndex > 0 ? currentIndex - 1 : 0;
    const newMax = currentIndex === -1 ? 50 : Y_SCALE_STEPS[nextIndex];
    onYAxisChange({ mode: 'fixed', fixedMax: newMax });
  }, [yAxisState.fixedMax, onYAxisChange]);

  const handleAutoScale = useCallback(() => {
    onYAxisChange({ ...yAxisState, mode: 'auto' });
  }, [yAxisState, onYAxisChange]);

  // Draw the plot
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const width = rect.width;
    const height = rect.height;
    const plotWidth = width - PLOT_PADDING.left - PLOT_PADDING.right;
    const plotHeight = height - PLOT_PADDING.top - PLOT_PADDING.bottom;

    // Clear
    ctx.clearRect(0, 0, width, height);

    // Background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(PLOT_PADDING.left, PLOT_PADDING.top, plotWidth, plotHeight);

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 1;

    // Horizontal grid lines (Y-axis)
    const ySteps = 5;
    for (let i = 0; i <= ySteps; i++) {
      const y = PLOT_PADDING.top + (plotHeight * i) / ySteps;
      ctx.beginPath();
      ctx.moveTo(PLOT_PADDING.left, y);
      ctx.lineTo(PLOT_PADDING.left + plotWidth, y);
      ctx.stroke();

      // Y-axis label
      const value = yMax - (yMax * i) / ySteps;
      ctx.fillStyle = '#9ca3af';
      ctx.font = '12px monospace';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(`${value}ms`, PLOT_PADDING.left - 8, y);
    }

    // Vertical grid lines (X-axis - time)
    const xSteps = 6;
    const now = Date.now();
    const windowMs = windowSeconds * 1000;
    for (let i = 0; i <= xSteps; i++) {
      const x = PLOT_PADDING.left + (plotWidth * i) / xSteps;
      ctx.beginPath();
      ctx.strokeStyle = '#374151';
      ctx.moveTo(x, PLOT_PADDING.top);
      ctx.lineTo(x, PLOT_PADDING.top + plotHeight);
      ctx.stroke();

      // X-axis label
      const secondsAgo = windowSeconds - (windowSeconds * i) / xSteps;
      ctx.fillStyle = '#9ca3af';
      ctx.font = '12px monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.fillText(
        secondsAgo === 0 ? 'now' : `-${Math.round(secondsAgo)}s`,
        x,
        PLOT_PADDING.top + plotHeight + 8
      );
    }

    // Draw each device line
    devices.forEach((device) => {
      const validPoints = device.pingHistory.filter(
        (p) => p.timestamp >= now - windowMs && p.latencyMs !== null
      );

      if (validPoints.length < 2) return;

      ctx.strokeStyle = device.color;
      ctx.lineWidth = 2;
      ctx.beginPath();

      let firstPoint = true;
      let prevLatency: number | null = null;

      device.pingHistory.forEach((point) => {
        if (point.timestamp < now - windowMs) return;

        const x =
          PLOT_PADDING.left +
          ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;

        if (point.latencyMs === null) {
          // Packet loss - break the line
          prevLatency = null;
          return;
        }

        const y =
          PLOT_PADDING.top + plotHeight - (point.latencyMs / yMax) * plotHeight;

        if (firstPoint || prevLatency === null) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
        prevLatency = point.latencyMs;
      });

      ctx.stroke();

      // Calculate average for spike detection
      const validLatencies = device.pingHistory
        .filter((p) => p.timestamp >= now - windowMs && p.latencyMs !== null)
        .map((p) => p.latencyMs!);
      const avgLatency =
        validLatencies.length > 0
          ? validLatencies.reduce((a, b) => a + b, 0) / validLatencies.length
          : 0;

      // Draw data point circles
      device.pingHistory.forEach((point) => {
        if (point.timestamp < now - windowMs || point.latencyMs === null) return;

        const x =
          PLOT_PADDING.left +
          ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
        const y =
          PLOT_PADDING.top + plotHeight - (point.latencyMs / yMax) * plotHeight;

        // Check if this is a spike point
        const isSpike =
          point.latencyMs > WARNING_LATENCY_MS ||
          (avgLatency > 0 && point.latencyMs > avgLatency * SPIKE_MULTIPLIER);

        // Draw spike highlight ring
        if (isSpike) {
          ctx.strokeStyle = '#EF4444'; // red-500
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(x, y, 6, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Draw normal data point
        ctx.fillStyle = device.color;
        ctx.beginPath();
        ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fill();
      });
    });

    // Legend is now rendered as a DOM element for accessibility
  }, [devices, yMax, windowSeconds]);

  const isAtMin = yAxisState.fixedMax === Y_SCALE_STEPS[0];
  const isAtMax = yAxisState.fixedMax === Y_SCALE_STEPS[Y_SCALE_STEPS.length - 1];

  return (
    <div className="relative" data-testid="ping-latency-plot">
      {/* Legend (DOM element for test ID) */}
      <div
        className="flex gap-4 mb-2 text-sm"
        data-testid="plot-legend"
        aria-label="Device legend"
      >
        {devices.map((device) => (
          <div key={device.id} className="flex items-center gap-2">
            <span
              className="inline-block w-5 h-0.5"
              style={{ backgroundColor: device.color }}
            />
            <span className="text-gray-300">{device.name}</span>
          </div>
        ))}
      </div>

      {/* Y-axis increase button (above chart) */}
      <div className="flex justify-start mb-2">
        <button
          type="button"
          onClick={handleYIncrease}
          disabled={yAxisState.mode === 'fixed' && isAtMax}
          className={`
            w-10 h-10 rounded-lg text-lg font-bold
            transition-all focus-ring
            ${yAxisState.mode === 'fixed' && isAtMax
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-700 hover:bg-gray-600 text-white'
            }
          `}
          aria-label="Increase Y-axis maximum"
          data-testid="y-axis-increase"
        >
          +
        </button>
      </div>

      <canvas
        ref={canvasRef}
        className="w-full"
        style={{ height: PLOT_HEIGHT }}
        aria-label="Ping latency time-series chart"
      />

      {/* Y-axis decrease and AUTO buttons (below chart) */}
      <div className="flex gap-2 mt-2">
        <button
          type="button"
          onClick={handleYDecrease}
          disabled={yAxisState.mode === 'fixed' && isAtMin}
          className={`
            w-10 h-10 rounded-lg text-lg font-bold
            transition-all focus-ring
            ${yAxisState.mode === 'fixed' && isAtMin
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-700 hover:bg-gray-600 text-white'
            }
          `}
          aria-label="Decrease Y-axis maximum"
          data-testid="y-axis-decrease"
        >
          −
        </button>
        <button
          type="button"
          onClick={handleAutoScale}
          aria-label="Enable auto-scale"
          aria-pressed={yAxisState.mode === 'auto'}
          className={`
            px-3 h-10 rounded-lg text-sm font-bold
            transition-all focus-ring
            ${yAxisState.mode === 'auto'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }
          `}
          data-testid="y-axis-auto"
        >
          AUTO
        </button>
      </div>

      {devices.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-500">
          No devices being watched
        </div>
      )}
    </div>
  );
});
