// SOW-035: Metrics History Hook for Adaptive Plot Visualization
// Extended from useThroughputHistory to store all metrics

import { useState, useCallback, useMemo } from 'react';
import type {
  MetricsDataPoint,
  ChannelMetricsSnapshot,
  ThroughputDataPoint,
  SegmentBoundary,
} from '../types/plotMetrics';

export interface UseMetricsHistoryOptions {
  windowSize?: number;  // default 60 seconds
  maxPoints?: number;   // default 300 (5 per second buffer)
}

export interface UseMetricsHistoryReturn {
  // Full metrics history
  history: MetricsDataPoint[];
  // Backward-compatible throughput history
  throughputHistory: ThroughputDataPoint[];
  // Segment boundaries for visualization
  segmentBoundaries: SegmentBoundary[];
  // Actions
  addDataPoint: (
    channels: ChannelMetricsSnapshot[],
    segment?: MetricsDataPoint['segment']
  ) => void;
  // SOW-052: Add historical data points (for video per-second metrics)
  addHistoricalDataPoints: (points: MetricsDataPoint[]) => void;
  clearHistory: () => void;
}

export function useMetricsHistory(
  options: UseMetricsHistoryOptions = {}
): UseMetricsHistoryReturn {
  const { windowSize = 60, maxPoints = 300 } = options;
  const [history, setHistory] = useState<MetricsDataPoint[]>([]);
  const [segmentBoundaries, setSegmentBoundaries] = useState<SegmentBoundary[]>([]);

  // Track last segment to detect boundary changes
  const lastSegmentRef = { current: null as MetricsDataPoint['segment'] | null };

  const addDataPoint = useCallback((
    channels: ChannelMetricsSnapshot[],
    segment?: MetricsDataPoint['segment']
  ) => {
    const now = Date.now();
    const cutoff = now - (windowSize * 1000);

    // Build channels record
    const channelsRecord: Record<string, ChannelMetricsSnapshot> = {};
    channels.forEach(ch => {
      channelsRecord[ch.channel] = ch;
    });

    const newPoint: MetricsDataPoint = {
      timestamp: now,
      channels: channelsRecord,
      segment,
    };

    setHistory(prev => {
      // Add new point and prune old ones
      const filtered = prev.filter(p => p.timestamp >= cutoff);
      const updated = [...filtered, newPoint];
      // Limit to maxPoints
      return updated.slice(-maxPoints);
    });

    // Track segment boundaries
    if (segment && (!lastSegmentRef.current || lastSegmentRef.current.index !== segment.index)) {
      // New segment started
      setSegmentBoundaries(prev => {
        // Don't add duplicate boundaries
        if (prev.some(b => b.name === segment.name && b.state === segment.state)) {
          return prev;
        }
        return [...prev, {
          time: now,
          elapsedSeconds: 0, // Will be calculated relative to test start
          name: segment.name,
          state: segment.state,
        }];
      });
      lastSegmentRef.current = segment;
    } else if (segment && lastSegmentRef.current?.state !== segment.state) {
      // Same segment but state changed (e.g., testing -> populated)
      setSegmentBoundaries(prev =>
        prev.map(b =>
          b.name === segment.name ? { ...b, state: segment.state } : b
        )
      );
      lastSegmentRef.current = segment;
    }
  }, [windowSize, maxPoints]);

  const clearHistory = useCallback(() => {
    setHistory([]);
    setSegmentBoundaries([]);
    lastSegmentRef.current = null;
  }, []);

  // SOW-052: Add multiple historical data points (for video per-second metrics)
  // These points are added retroactively after a video segment completes
  const addHistoricalDataPoints = useCallback((points: MetricsDataPoint[]) => {
    if (points.length === 0) return;

    setHistory(prev => {
      // Merge with existing history, sorted by timestamp
      const merged = [...prev, ...points].sort((a, b) => a.timestamp - b.timestamp);
      // Limit to maxPoints
      return merged.slice(-maxPoints);
    });
  }, [maxPoints]);

  // Compute backward-compatible throughput history
  const throughputHistory = useMemo((): ThroughputDataPoint[] => {
    return history.map(point => {
      const values: Record<string, number> = {};
      Object.entries(point.channels).forEach(([channel, metrics]) => {
        values[channel] = metrics.throughputMbps;
      });
      return { timestamp: point.timestamp, values };
    });
  }, [history]);

  return {
    history,
    throughputHistory,
    segmentBoundaries,
    addDataPoint,
    addHistoricalDataPoints,
    clearHistory,
  };
}

// Re-export types for convenience
export type { MetricsDataPoint, ChannelMetricsSnapshot, ThroughputDataPoint, SegmentBoundary };
