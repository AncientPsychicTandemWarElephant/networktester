// SOW-023: RS485-Specific Metrics Component

import { memo } from 'react';

export interface Rs485MetricsData {
  channel: string;
  preset: string;
  avgRttMs: number;
  maxRttMs: number;
  minRttMs: number;
  jitterPercent: number;
  commandsSent: number;
  commandsAcknowledged: number;
  successRate: number;
  verdict: 'pass' | 'fail' | 'warning';
}

export interface Rs485MetricsProps {
  data: Rs485MetricsData;
  targetRttMs: number;
}

export const Rs485Metrics = memo(function Rs485Metrics({
  data,
  targetRttMs,
}: Rs485MetricsProps) {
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
      data-testid={`rs485-metrics-${channelNum}`}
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
          <div className="text-gray-400 mb-1">Average RTT</div>
          <div className={isOk(data.avgRttMs, targetRttMs) ? 'text-green-400' : 'text-red-400'}>
            {data.avgRttMs.toFixed(1)} ms (target: {targetRttMs}ms)
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">RTT Range</div>
          <div className="text-gray-300">
            {data.minRttMs.toFixed(1)} – {data.maxRttMs.toFixed(1)} ms
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Jitter</div>
          <div className={isOk(data.jitterPercent, 20) ? 'text-green-400' : 'text-red-400'}>
            {data.jitterPercent.toFixed(1)}% (max 20%)
          </div>
        </div>

        <div>
          <div className="text-gray-400 mb-1">Command Success</div>
          <div className={data.successRate >= 100 ? 'text-green-400' : 'text-red-400'}>
            {data.successRate.toFixed(1)}% ({data.commandsAcknowledged}/{data.commandsSent})
          </div>
        </div>
      </div>
    </div>
  );
});
