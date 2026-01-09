// SOW-023: Video-Specific Metrics Component

import { memo } from 'react';

export interface VideoMetricsData {
  channel: string;
  preset: string;
  jitterMs: number;
  packetLossPercent: number;
  burstLossEvents: number;
  frameLossPercent: number;
  packetsPerFrame: number;
  framesAffected: number;
  verdict: 'pass' | 'fail' | 'warning';
}

export interface VideoMetricsProps {
  data: VideoMetricsData;
}

export const VideoMetrics = memo(function VideoMetrics({ data }: VideoMetricsProps) {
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

  const isOk = (value: number, threshold: number, type: 'max' | 'min' = 'max') =>
    type === 'max' ? value <= threshold : value >= threshold;

  // Extract channel number (e.g., "CH 1" -> "1")
  const channelNum = data.channel.replace(/\D/g, '');

  return (
    <div
      className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden"
      data-testid={`video-metrics-${channelNum}`}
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
          <div className="text-gray-400 mb-1">Jitter</div>
          <div className={isOk(data.jitterMs, 5) ? 'text-green-400' : 'text-red-400'}>
            {data.jitterMs.toFixed(1)} ms
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Packet Loss</div>
          <div className={isOk(data.packetLossPercent, 0.1) ? 'text-green-400' : 'text-red-400'}>
            {data.packetLossPercent.toFixed(3)}%
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Burst Loss Events</div>
          <div className={isOk(data.burstLossEvents, 3) ? 'text-green-400' : 'text-red-400'}>
            {data.burstLossEvents} ({'>'}3 consecutive packets)
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Frame Loss</div>
          <div className={isOk(data.frameLossPercent, 0.1) ? 'text-green-400' : 'text-red-400'}>
            {data.frameLossPercent.toFixed(3)}% (~{data.framesAffected} frames)
          </div>
        </div>
      </div>
    </div>
  );
});
