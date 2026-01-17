// SOW-027: Aggregate Throughput Display
// Shows total bandwidth during load test with progress bar

import { useMemo } from 'react';
import type { ChannelMetrics } from './types';

export interface AggregateDisplayProps {
  channelMetrics: ChannelMetrics[];
  theoreticalMaxMbps?: number; // Default: 5000 Mbps (5 channels x 1 Gbps)
  visible?: boolean;
}

// Format Mbps as Gbps or Mbps depending on magnitude
function formatThroughput(mbps: number): string {
  if (mbps >= 1000) {
    return `${(mbps / 1000).toFixed(2)} Gbps`;
  }
  return `${mbps.toFixed(0)} Mbps`;
}

export function AggregateDisplay({
  channelMetrics,
  theoreticalMaxMbps = 5000,
  visible = true,
}: AggregateDisplayProps) {
  // Calculate aggregate throughput
  const { totalMbps, percentage, activeChannels } = useMemo(() => {
    const active = channelMetrics.filter(
      (m) => m.status === 'active' && m.throughputMbps > 0
    );
    const total = active.reduce((sum, m) => sum + m.throughputMbps, 0);
    const pct = Math.min((total / theoreticalMaxMbps) * 100, 100);
    return {
      totalMbps: total,
      percentage: pct,
      activeChannels: active.length,
    };
  }, [channelMetrics, theoreticalMaxMbps]);

  if (!visible) return null;

  // Determine color based on percentage
  const getBarColor = () => {
    if (percentage >= 80) return 'bg-green-500';
    if (percentage >= 50) return 'bg-blue-500';
    if (percentage >= 25) return 'bg-yellow-500';
    return 'bg-gray-500';
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="aggregate-display"
    >
      <div className="flex items-center justify-between mb-2">
        <h3 className="font-bold text-sm text-gray-300">AGGREGATE THROUGHPUT</h3>
        <span className="text-xs text-gray-500">
          {activeChannels} active channel{activeChannels !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Main throughput display */}
      <div className="flex items-center gap-4 mb-2">
        <span
          className="text-2xl font-bold text-white min-w-[120px]"
          data-testid="aggregate-value"
        >
          {formatThroughput(totalMbps)}
        </span>

        {/* Progress bar */}
        <div className="flex-1 h-6 bg-gray-700 rounded-lg overflow-hidden">
          <div
            className={`h-full ${getBarColor()} transition-all duration-300`}
            style={{ width: `${percentage}%` }}
            role="progressbar"
            aria-valuenow={percentage}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={`${percentage.toFixed(0)}% of theoretical maximum`}
          />
        </div>

        <span
          className="text-lg font-bold text-white min-w-[50px] text-right"
          data-testid="aggregate-percentage"
        >
          {percentage.toFixed(0)}%
        </span>
      </div>

      {/* Theoretical max reference */}
      <p className="text-xs text-gray-500">
        of {formatThroughput(theoreticalMaxMbps)} theoretical maximum
      </p>
    </div>
  );
}
