// SOW-031: Throughput History Hook for Load Test Plot
// SOW-035: Updated to use useMetricsHistory internally for richer data

import { useCallback } from 'react';
import { useMetricsHistory } from './useMetricsHistory';
import type { ChannelMetricsSnapshot, ThroughputDataPoint } from '../types/plotMetrics';

// Legacy interface for backward compatibility
export interface LegacyChannelMetrics {
  channel: string;
  throughputMbps: number;
  status?: 'idle' | 'active' | 'error' | 'testing';
}

export interface UseThroughputHistoryOptions {
  windowSize?: number;  // default 60 seconds
  maxPoints?: number;   // default 120 (2 per second buffer)
}

export interface UseThroughputHistoryReturn {
  history: ThroughputDataPoint[];
  addDataPoint: (metrics: LegacyChannelMetrics[]) => void;
  clearHistory: () => void;
}

/**
 * Backward-compatible wrapper around useMetricsHistory.
 * Returns throughput-only data for existing ThroughputPlot component.
 */
export function useThroughputHistory(
  options: UseThroughputHistoryOptions = {}
): UseThroughputHistoryReturn {
  const { windowSize = 60, maxPoints = 120 } = options;

  const {
    throughputHistory,
    addDataPoint: addMetricsDataPoint,
    clearHistory,
  } = useMetricsHistory({ windowSize, maxPoints });

  // Wrap addDataPoint to convert legacy metrics to ChannelMetricsSnapshot
  const addDataPoint = useCallback((metrics: LegacyChannelMetrics[]) => {
    const snapshots: ChannelMetricsSnapshot[] = metrics.map(m => ({
      channel: m.channel,
      throughputMbps: m.throughputMbps,
      status: m.status || 'idle',
    }));
    addMetricsDataPoint(snapshots);
  }, [addMetricsDataPoint]);

  return {
    history: throughputHistory,
    addDataPoint,
    clearHistory,
  };
}

// Re-export ThroughputDataPoint for backward compatibility
export type { ThroughputDataPoint };
