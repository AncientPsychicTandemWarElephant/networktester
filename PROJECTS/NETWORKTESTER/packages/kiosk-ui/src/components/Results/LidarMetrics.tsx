// SOW-023: Lidar-Specific Metrics Component

import { memo } from 'react';

export interface LidarMetricsData {
  channel: string;
  preset: string;
  packetLossPercent: number;
  outOfOrderPercent: number;
  scanLineLoss: number;
  burstDurationMs: number;
  verdict: 'pass' | 'fail' | 'warning';
}

export interface LidarMetricsProps {
  data: LidarMetricsData;
}

export const LidarMetrics = memo(function LidarMetrics({ data }: LidarMetricsProps) {
  const verdictColors = {
    pass: 'text-green-500',
    fail: 'text-red-500',
    warning: 'text-yellow-500',
  };

  const verdictIcons = {
    pass: '●',
    fail: '✕',
    warning: '⚠',
  };

  const isOk = (value: number, threshold: number) => value <= threshold;

  // Extract channel number (e.g., "CH 1" -> "1")
  const channelNum = data.channel.replace(/\D/g, '');

  return (
    <div
      className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden"
      data-testid={`lidar-metrics-${channelNum}`}
    >
      <div className="px-4 py-3 bg-gray-800/50 border-b border-gray-700 flex items-center justify-between">
        <div>
          <span className="font-bold">{data.channel}</span>
          <span className="text-gray-500 ml-2">({data.preset})</span>
        </div>
        <span
          className={`font-bold ${verdictColors[data.verdict]}`}
          aria-live="polite"
          aria-label={`Verdict: ${data.verdict}`}
        >
          {verdictIcons[data.verdict]} {data.verdict.toUpperCase()}
        </span>
      </div>

      <div className="p-4 grid grid-cols-2 gap-4 text-sm">
        <div>
          <div className="text-gray-400 mb-1">Packet Loss</div>
          <div className={isOk(data.packetLossPercent, 0.5) ? 'text-green-400' : 'text-red-400'}>
            {data.packetLossPercent.toFixed(3)}%
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Out-of-Order</div>
          <div className={isOk(data.outOfOrderPercent, 0.1) ? 'text-green-400' : 'text-red-400'}>
            {data.outOfOrderPercent.toFixed(3)}%
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Scan Line Loss</div>
          <div className={isOk(data.scanLineLoss, 0) ? 'text-green-400' : 'text-red-400'}>
            {data.scanLineLoss} segments
            {data.scanLineLoss > 0 && ' (coverage gap)'}
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Max Burst Duration</div>
          <div className={isOk(data.burstDurationMs, 2) ? 'text-green-400' : 'text-red-400'}>
            {data.burstDurationMs.toFixed(1)} ms
          </div>
        </div>
      </div>
    </div>
  );
});
