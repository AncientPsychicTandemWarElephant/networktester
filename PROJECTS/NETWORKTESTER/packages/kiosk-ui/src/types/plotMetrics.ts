// SOW-035: Adaptive Plot Visualization - Metrics Data Types
// SOW-052: Added VideoPerSecondMetric for time-series video quality data

import type { TrafficType } from './profiles';

/**
 * SOW-052: Per-second video metrics from Agent vstats parsing.
 * Used to backfill quality data for video tests after segment completion.
 */
export interface VideoPerSecondMetric {
  elapsed_seconds: number;
  frames_received: number;
  expected_frames: number;
  frame_loss_percent: number;
  pts_gaps: number;
}

/**
 * Plot visualization modes
 * - throughput: For bulk tests (Mbps on Y-axis)
 * - quality: For video/lidar tests (Loss % and Jitter/OoO on split Y-axes)
 * - latency: For RS485 tests (RTT ms on Y-axis with min-max band)
 */
export type PlotMode = 'throughput' | 'quality' | 'latency';

/**
 * Snapshot of a single channel's metrics at a point in time.
 * Extended from basic ChannelMetrics to include quality/latency data.
 */
export interface ChannelMetricsSnapshot {
  // Base metrics (always present)
  channel: string;
  throughputMbps: number;
  status: 'idle' | 'active' | 'testing' | 'error' | 'disconnected';
  trafficType?: TrafficType;

  // Quality metrics (video/lidar) - present when backend provides them
  lossPercent?: number;
  jitterMs?: number;
  frameLossPercent?: number;
  outOfOrderPercent?: number;

  // Latency metrics (RS485) - present when backend provides them
  rttAvgMs?: number;
  rttMinMs?: number;
  rttMaxMs?: number;
  rttP95Ms?: number;
  successRatePercent?: number;
}

/**
 * A data point in the metrics history, containing all channel metrics at a timestamp.
 */
export interface MetricsDataPoint {
  timestamp: number;
  // Per-channel metrics keyed by channel name (e.g., "CH 1")
  channels: Record<string, ChannelMetricsSnapshot>;
  // Current segment info (for event-chunked tests)
  segment?: {
    index: number;
    name: string;
    state: 'pending' | 'testing' | 'populated';
  };
}

/**
 * Segment boundary information for visualization
 */
export interface SegmentBoundary {
  time: number;  // Absolute time in ms
  elapsedSeconds: number;  // Relative time from test start
  name: string;
  state: 'pending' | 'testing' | 'populated';
}

/**
 * Backward-compatible ThroughputDataPoint (for existing ThroughputPlot)
 */
export interface ThroughputDataPoint {
  timestamp: number;
  values: Record<string, number>; // channel name -> Mbps
}

/**
 * Convert MetricsDataPoint to ThroughputDataPoint for backward compatibility
 */
export function toThroughputDataPoint(point: MetricsDataPoint): ThroughputDataPoint {
  const values: Record<string, number> = {};
  Object.entries(point.channels).forEach(([channel, metrics]) => {
    values[channel] = metrics.throughputMbps;
  });
  return { timestamp: point.timestamp, values };
}

/**
 * Extract quality metrics from a MetricsDataPoint for quality mode plot
 */
export function extractQualityMetrics(point: MetricsDataPoint): {
  timestamp: number;
  loss: Record<string, number>;
  jitterOrOoO: Record<string, number>;
} {
  const loss: Record<string, number> = {};
  const jitterOrOoO: Record<string, number> = {};

  Object.entries(point.channels).forEach(([channel, metrics]) => {
    // Use frameLossPercent for video, lossPercent for lidar
    loss[channel] = metrics.frameLossPercent ?? metrics.lossPercent ?? 0;
    // Use jitterMs for video, outOfOrderPercent for lidar
    jitterOrOoO[channel] = metrics.jitterMs ?? metrics.outOfOrderPercent ?? 0;
  });

  return { timestamp: point.timestamp, loss, jitterOrOoO };
}

/**
 * Extract latency metrics from a MetricsDataPoint for latency mode plot
 */
export function extractLatencyMetrics(point: MetricsDataPoint): {
  timestamp: number;
  rttAvg: Record<string, number>;
  rttMin: Record<string, number>;
  rttMax: Record<string, number>;
  successRate: Record<string, number>;
} {
  const rttAvg: Record<string, number> = {};
  const rttMin: Record<string, number> = {};
  const rttMax: Record<string, number> = {};
  const successRate: Record<string, number> = {};

  Object.entries(point.channels).forEach(([channel, metrics]) => {
    rttAvg[channel] = metrics.rttAvgMs ?? 0;
    rttMin[channel] = metrics.rttMinMs ?? 0;
    rttMax[channel] = metrics.rttMaxMs ?? 0;
    successRate[channel] = metrics.successRatePercent ?? 100;
  });

  return { timestamp: point.timestamp, rttAvg, rttMin, rttMax, successRate };
}
