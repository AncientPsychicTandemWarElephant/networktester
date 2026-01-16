// SOW-035: Plot Utilities for Adaptive Visualization
// SOW-095: Added static elements rendering for OffscreenCanvas optimization

import type { PlotMode } from '../../types/plotMetrics';
import { THROUGHPUT_PLOT_PADDING } from './constants';

// SOW-095: Configuration for static canvas elements
export interface StaticElementsConfig {
  width: number;
  height: number;
  mode: PlotMode;
  yMin: number;
  yMax: number;
  ySteps: number;
  yUnit: string;
  windowSeconds: number;
}

/**
 * SOW-095: Draw static plot elements (background, grid, axes) to a canvas context.
 * Used for OffscreenCanvas caching to avoid redrawing on every frame.
 */
export function drawStaticElements(
  ctx: OffscreenCanvasRenderingContext2D | CanvasRenderingContext2D,
  config: StaticElementsConfig
): void {
  const { width, height, mode, yMin, yMax, ySteps, yUnit, windowSeconds } = config;
  const plotWidth = width - THROUGHPUT_PLOT_PADDING.left - THROUGHPUT_PLOT_PADDING.right;
  const plotHeight = height - THROUGHPUT_PLOT_PADDING.top - THROUGHPUT_PLOT_PADDING.bottom;
  const yRange = yMax - yMin;

  // Clear canvas
  ctx.clearRect(0, 0, width, height);

  if (mode === 'quality') {
    // Quality mode: split into two mini-plots
    const gap = 10;
    const miniPlotHeight = (plotHeight - gap) / 2;
    const topPlotTop = THROUGHPUT_PLOT_PADDING.top;
    const bottomPlotTop = THROUGHPUT_PLOT_PADDING.top + miniPlotHeight + gap;

    // Top plot background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, topPlotTop, plotWidth, miniPlotHeight);

    // Top plot grid (Loss %)
    drawMiniGrid(ctx, topPlotTop, miniPlotHeight, plotWidth, 10, 5, '%', 'Loss %');

    // Bottom plot background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, bottomPlotTop, plotWidth, miniPlotHeight);

    // Bottom plot grid (Jitter ms or OoO %)
    drawMiniGrid(ctx, bottomPlotTop, miniPlotHeight, plotWidth, 20, 5, 'ms', 'Jitter ms');

    // X-axis labels
    drawStaticXAxisLabels(ctx, plotWidth, plotHeight, windowSeconds);

  } else if (mode === 'latency') {
    // Latency mode: Y-axis auto-scales, so static elements are minimal
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, THROUGHPUT_PLOT_PADDING.top, plotWidth, plotHeight);

    // X-axis labels only (Y-axis is dynamic)
    drawStaticXAxisLabels(ctx, plotWidth, plotHeight, windowSeconds);

  } else {
    // Throughput mode: standard grid
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(THROUGHPUT_PLOT_PADDING.left, THROUGHPUT_PLOT_PADDING.top, plotWidth, plotHeight);

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 1;

    for (let i = 0; i <= ySteps; i++) {
      const y = THROUGHPUT_PLOT_PADDING.top + (plotHeight * i) / ySteps;
      ctx.beginPath();
      ctx.moveTo(THROUGHPUT_PLOT_PADDING.left, y);
      ctx.lineTo(THROUGHPUT_PLOT_PADDING.left + plotWidth, y);
      ctx.stroke();

      // Y-axis labels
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

    // X-axis labels
    drawStaticXAxisLabels(ctx, plotWidth, plotHeight, windowSeconds);
  }
}

/**
 * SOW-095: Draw mini-plot grid for quality mode
 */
function drawMiniGrid(
  ctx: OffscreenCanvasRenderingContext2D | CanvasRenderingContext2D,
  plotTop: number,
  plotHeight: number,
  plotWidth: number,
  yMax: number,
  ySteps: number,
  _unit: string,  // Reserved for future use in axis label
  label: string
): void {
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

  // Plot label
  ctx.fillStyle = '#9ca3af';
  ctx.font = '10px monospace';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'top';
  ctx.fillText(label, THROUGHPUT_PLOT_PADDING.left + 5, plotTop + 3);
}

/**
 * SOW-095: Draw X-axis time labels (static)
 */
function drawStaticXAxisLabels(
  ctx: OffscreenCanvasRenderingContext2D | CanvasRenderingContext2D,
  plotWidth: number,
  plotHeight: number,
  windowSeconds: number
): void {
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

// Generic channel config type that works with both ProductionTest and profiles types
interface GenericChannelConfig {
  channel: string;
  trafficType: string;
}

/**
 * Detect the best plot mode based on active traffic types.
 *
 * Mode selection logic:
 * - Pure RS485 → latency mode (RTT is the only meaningful metric)
 * - Pure video/lidar → quality mode (jitter/loss matters more than throughput)
 * - Has bulk traffic → throughput mode (even if mixed with video/lidar)
 * - No active channels → throughput mode (default)
 *
 * @param channelConfigs Array of channel configurations
 * @returns The appropriate plot mode
 */
export function detectPlotMode(channelConfigs: GenericChannelConfig[]): PlotMode {
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.trafficType);

  if (activeTypes.length === 0) return 'throughput';

  // Categorize traffic types
  const hasRS485 = activeTypes.some(t => t.startsWith('rs485-'));
  const hasBulk = activeTypes.some(t => t.startsWith('bulk-'));
  const hasVideo = activeTypes.some(t => t.startsWith('video-'));
  const hasLidar = activeTypes.some(t => t.startsWith('lidar-'));

  // Pure RS485 → Latency mode (RTT is the only meaningful metric)
  if (hasRS485 && !hasBulk && !hasVideo && !hasLidar) {
    return 'latency';
  }

  // Pure video/lidar → Quality mode (jitter/loss matters more than throughput)
  if ((hasVideo || hasLidar) && !hasBulk) {
    return 'quality';
  }

  // Has bulk traffic → Throughput mode (even if mixed with video/lidar)
  return 'throughput';
}

/**
 * Get the display label for a plot mode.
 */
export function getPlotModeLabel(mode: PlotMode): string {
  switch (mode) {
    case 'throughput':
      return 'THROUGHPUT';
    case 'quality':
      return 'QUALITY';
    case 'latency':
      return 'LATENCY';
    default:
      return 'THROUGHPUT';
  }
}

/**
 * Get the Y-axis label(s) for a plot mode.
 */
export function getPlotModeYAxisLabel(mode: PlotMode): string[] {
  switch (mode) {
    case 'throughput':
      return ['Mbps'];
    case 'quality':
      return ['Loss %', 'Jitter ms'];
    case 'latency':
      return ['RTT ms'];
    default:
      return ['Mbps'];
  }
}

/**
 * Determine if the traffic types include lidar (affects quality mode display).
 * Lidar shows Out-of-Order % instead of Jitter.
 */
export function hasLidarTraffic(channelConfigs: GenericChannelConfig[]): boolean {
  return channelConfigs.some(c =>
    c.trafficType !== 'off' && c.trafficType.startsWith('lidar-')
  );
}

/**
 * Determine if the traffic types include video.
 */
export function hasVideoTraffic(channelConfigs: GenericChannelConfig[]): boolean {
  return channelConfigs.some(c =>
    c.trafficType !== 'off' && c.trafficType.startsWith('video-')
  );
}

// ============================================================================
// SOW-070: Split TX/RX Plot Utilities
// ============================================================================

/**
 * SOW-070: Data point for TX/RX plot data
 */
export interface SplitPlotDataPoint {
  timestamp: number;
  channel: string;
  value: number;
}

/**
 * SOW-070: Delta point (aggregate TX - RX)
 */
export interface DeltaPoint {
  timestamp: number;
  value: number;  // Positive = loss, negative = buffer arrival
}

/**
 * SOW-070: RX data state per segment
 */
export interface RxDataState {
  segmentIndex: number;
  startTime: number;
  endTime: number;
  state: 'waiting' | 'fetching' | 'available' | 'timeout';
  data?: SplitPlotDataPoint[];
}

/**
 * SOW-070: Traffic type to units mapping
 */
export const TRAFFIC_TYPE_UNITS: Record<string, { label: string; yAxisLabel: string }> = {
  'bulk-tcp': { label: 'Mbps', yAxisLabel: 'Throughput (Mbps)' },
  'bulk-udp': { label: 'Mbps', yAxisLabel: 'Throughput (Mbps)' },
  'video-720p30': { label: 'fps', yAxisLabel: 'Frame Rate (fps)' },
  'video-1080p30': { label: 'fps', yAxisLabel: 'Frame Rate (fps)' },
  'video-1080p60': { label: 'fps', yAxisLabel: 'Frame Rate (fps)' },
  'video-4k30': { label: 'fps', yAxisLabel: 'Frame Rate (fps)' },
  'video-4k60': { label: 'fps', yAxisLabel: 'Frame Rate (fps)' },
  'lidar-vlp16': { label: 'pkt/s', yAxisLabel: 'Packet Rate (pkt/s)' },
  'lidar-vlp32': { label: 'pkt/s', yAxisLabel: 'Packet Rate (pkt/s)' },
  'lidar-os1-64': { label: 'pkt/s', yAxisLabel: 'Packet Rate (pkt/s)' },
  'lidar-mid360': { label: 'pkt/s', yAxisLabel: 'Packet Rate (pkt/s)' },
  'rs485-polling': { label: 'cmd/s', yAxisLabel: 'Command Rate (cmd/s)' },
  'rs485-continuous': { label: 'cmd/s', yAxisLabel: 'Command Rate (cmd/s)' },
  'ping': { label: 'N/A', yAxisLabel: 'N/A - Ping' },
};

/**
 * SOW-070: Get Y-axis label for a traffic type
 */
export function getTrafficTypeYAxisLabel(trafficType: string): string {
  // Handle prefixed traffic types
  for (const [prefix, units] of Object.entries(TRAFFIC_TYPE_UNITS)) {
    if (trafficType.startsWith(prefix)) {
      return units.yAxisLabel;
    }
  }
  return 'Throughput (Mbps)';  // Default
}

/**
 * SOW-070: Calculate aggregate delta (SUM(TX) - SUM(RX))
 * Only calculates when ALL channels have RX data at that timestamp
 */
export function calculateAggregateDelta(
  txData: SplitPlotDataPoint[],
  rxData: SplitPlotDataPoint[],
  channels: string[]
): DeltaPoint[] {
  const delta: DeltaPoint[] = [];

  // Group TX data by timestamp
  const txByTime = new Map<number, SplitPlotDataPoint[]>();
  txData.forEach(point => {
    const existing = txByTime.get(point.timestamp) || [];
    existing.push(point);
    txByTime.set(point.timestamp, existing);
  });

  // Group RX data by timestamp
  const rxByTime = new Map<number, SplitPlotDataPoint[]>();
  rxData.forEach(point => {
    const existing = rxByTime.get(point.timestamp) || [];
    existing.push(point);
    rxByTime.set(point.timestamp, existing);
  });

  // Calculate delta for each timestamp where ALL channels have RX data
  for (const [timestamp, txPoints] of txByTime) {
    const rxPoints = rxByTime.get(timestamp);

    // Only calculate if ALL channels have RX data
    if (!rxPoints || !channels.every(ch =>
      rxPoints.some(p => p.channel === ch)
    )) {
      continue;
    }

    const txSum = txPoints.reduce((sum, p) => sum + p.value, 0);
    const rxSum = rxPoints.reduce((sum, p) => sum + p.value, 0);

    delta.push({
      timestamp,
      value: txSum - rxSum,  // Positive = loss
    });
  }

  return delta.sort((a, b) => a.timestamp - b.timestamp);
}

/**
 * SOW-070: LTTB (Largest Triangle Three Buckets) downsampling algorithm
 * Preserves visual fidelity while reducing point count
 */
export function lttbDownsample(
  data: { x: number; y: number }[],
  targetCount: number
): { x: number; y: number }[] {
  if (data.length <= targetCount) return data;

  const sampled: { x: number; y: number }[] = [];
  const bucketSize = (data.length - 2) / (targetCount - 2);

  // Always keep first point
  sampled.push(data[0]);

  // Process middle buckets
  for (let i = 0; i < targetCount - 2; i++) {
    const bucketStart = Math.floor((i + 0) * bucketSize) + 1;
    const bucketEnd = Math.floor((i + 1) * bucketSize) + 1;

    // Calculate next bucket average for triangle calculation
    const avgX = data
      .slice(bucketEnd, Math.min(bucketEnd + Math.floor(bucketSize), data.length - 1))
      .reduce((sum, p) => sum + p.x, 0) / bucketSize;
    const avgY = data
      .slice(bucketEnd, Math.min(bucketEnd + Math.floor(bucketSize), data.length - 1))
      .reduce((sum, p) => sum + p.y, 0) / bucketSize;

    // Find point in bucket with largest triangle area
    let maxArea = -1;
    let maxIndex = bucketStart;
    const prevPoint = sampled[sampled.length - 1];

    for (let j = bucketStart; j < bucketEnd && j < data.length; j++) {
      const area = Math.abs(
        (prevPoint.x - avgX) * (data[j].y - prevPoint.y) -
        (prevPoint.x - data[j].x) * (avgY - prevPoint.y)
      ) * 0.5;

      if (area > maxArea) {
        maxArea = area;
        maxIndex = j;
      }
    }

    sampled.push(data[maxIndex]);
  }

  // Always keep last point
  sampled.push(data[data.length - 1]);

  return sampled;
}

/**
 * SOW-070: Draw fetching/waiting overlay on canvas
 */
export function drawDataStateOverlay(
  ctx: CanvasRenderingContext2D,
  startX: number,
  endX: number,
  height: number,
  state: 'waiting' | 'fetching' | 'timeout',
  paddingTop: number = 0
): void {
  const colors = {
    waiting: 'rgba(107, 114, 128, 0.2)',
    fetching: 'rgba(107, 114, 128, 0.3)',
    timeout: 'rgba(239, 68, 68, 0.3)',
  };

  const labels = {
    waiting: 'Waiting for data...',
    fetching: 'Fetching data',
    timeout: 'Fetch Timeout',
  };

  // Semi-transparent overlay
  ctx.fillStyle = colors[state];
  ctx.fillRect(startX, paddingTop, endX - startX, height);

  // Label text
  ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
  ctx.font = '14px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(labels[state], (startX + endX) / 2, paddingTop + height / 2);
}

/**
 * SOW-070: Draw inactive state for ping traffic
 */
export function drawPingInactiveState(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number
): void {
  // Darker semi-transparent background
  ctx.fillStyle = 'rgba(55, 65, 81, 0.5)';
  ctx.fillRect(x, y, width, height);

  // Centered text
  ctx.fillStyle = '#9ca3af';
  ctx.font = '14px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('N/A - Ping', x + width / 2, y + height / 2);
}

/**
 * SOW-070: Draw error overlay (TX error, connection lost)
 */
export function drawErrorOverlay(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number,
  message: string
): void {
  // Red tinted overlay
  ctx.fillStyle = 'rgba(239, 68, 68, 0.4)';
  ctx.fillRect(x, y, width, height);

  // Error text
  ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
  ctx.font = 'bold 16px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(message, x + width / 2, y + height / 2);
}

/**
 * SOW-070: Channel colors (consistent across TX and RX)
 */
export const SPLIT_PLOT_CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3b82f6',  // Blue
  'CH 2': '#22c55e',  // Green
  'CH 3': '#f59e0b',  // Amber
  'CH 4': '#ef4444',  // Red
  'CH 5': '#8b5cf6',  // Violet
};

/**
 * SOW-070: Delta line color (distinct purple)
 */
export const DELTA_LINE_COLOR = '#a855f7';

/**
 * SOW-070: Split plot dimensions
 */
export const SPLIT_PLOT_CONFIG = {
  gap: 8,  // Gap between TX and RX plots
  txHeightRatio: 0.5,
  rxHeightRatio: 0.5,
  deltaYAxisRatio: 0.1,  // Delta Y-axis is 10% of TX max
  minYRange: 10,
  yHeadroom: 1.2,  // 120% of max for Y-axis headroom
};
