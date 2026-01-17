// SOW-082: Lidar scan timing visualization

import { Sparkline } from './Sparkline';
import type { LidarPlotMetrics } from './types';

interface LidarPlotProps {
  channel: string;
  metrics: LidarPlotMetrics;
}

export function LidarPlot({ channel, metrics }: LidarPlotProps) {
  const completionPercent = metrics.expectedScans > 0
    ? (metrics.scanCount / metrics.expectedScans) * 100
    : 100;

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="lidar-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Lidar: Scan Timing
      </div>
      <Sparkline
        data={metrics.scanTimings}
        height={40}
        color="rgb(34, 197, 94)"
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>
          Scans: <span className="text-white">{metrics.scanCount}/{metrics.expectedScans}</span>
        </span>
        <span>
          Completion:{' '}
          <span className={completionPercent < 99 ? 'text-yellow-400' : 'text-white'}>
            {completionPercent.toFixed(1)}%
          </span>
        </span>
        <span>
          Avg interval: <span className="text-white">{metrics.avgIntervalMs.toFixed(1)}ms</span>
        </span>
        <span>
          Packets lost:{' '}
          <span className={metrics.packetsLost > 0 ? 'text-red-400' : 'text-white'}>
            {metrics.packetsLost}
          </span>
        </span>
      </div>
    </div>
  );
}
