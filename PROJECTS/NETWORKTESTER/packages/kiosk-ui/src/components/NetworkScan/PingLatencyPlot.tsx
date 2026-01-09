// SOW-022: Ping Latency Plot - Time-series chart

import { memo, useMemo, useRef, useEffect } from 'react';
import type { WatchedDevice } from './types';

export interface PingLatencyPlotProps {
  devices: WatchedDevice[];
  windowSeconds: number;
}

const PLOT_HEIGHT = 350;
const PLOT_PADDING = { top: 30, right: 60, bottom: 40, left: 60 };
const MIN_Y_MAX = 25;

export const PingLatencyPlot = memo(function PingLatencyPlot({
  devices,
  windowSeconds = 60,
}: PingLatencyPlotProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // Calculate Y-axis max
  const yMax = useMemo(() => {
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

      // Draw data point circles
      device.pingHistory.forEach((point) => {
        if (point.timestamp < now - windowMs || point.latencyMs === null) return;

        const x =
          PLOT_PADDING.left +
          ((point.timestamp - (now - windowMs)) / windowMs) * plotWidth;
        const y =
          PLOT_PADDING.top + plotHeight - (point.latencyMs / yMax) * plotHeight;

        ctx.fillStyle = device.color;
        ctx.beginPath();
        ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fill();
      });
    });

    // Draw legend
    const legendY = 12;
    let legendX = PLOT_PADDING.left;
    devices.forEach((device) => {
      // Line sample
      ctx.strokeStyle = device.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(legendX, legendY);
      ctx.lineTo(legendX + 20, legendY);
      ctx.stroke();

      // Device name
      ctx.fillStyle = '#e5e7eb';
      ctx.font = '12px sans-serif';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(device.name, legendX + 26, legendY);

      legendX += ctx.measureText(device.name).width + 50;
    });
  }, [devices, yMax, windowSeconds]);

  return (
    <div className="relative" data-testid="ping-latency-plot">
      <canvas
        ref={canvasRef}
        className="w-full"
        style={{ height: PLOT_HEIGHT }}
        data-testid="plot-legend"
      />
      {devices.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-500">
          No devices being watched
        </div>
      )}
    </div>
  );
});
