// SOW-082: RS485 RTT timeline visualization

import { Sparkline } from './Sparkline';
import type { Rs485PlotMetrics } from './types';

interface Rs485PlotProps {
  channel: string;
  metrics: Rs485PlotMetrics;
}

export function Rs485Plot({ channel, metrics }: Rs485PlotProps) {
  const successRate = metrics.commandCount > 0
    ? (metrics.successCount / metrics.commandCount) * 100
    : 100;

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="rs485-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} RS485: RTT Timeline
      </div>
      <Sparkline
        data={metrics.rttValues}
        height={40}
        color="rgb(168, 85, 247)"
        highlightMax={true}
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>
          Commands: <span className="text-white">{metrics.commandCount.toLocaleString()}</span>
        </span>
        <span>
          Success:{' '}
          <span className={successRate < 100 ? 'text-yellow-400' : 'text-white'}>
            {successRate.toFixed(1)}%
          </span>
        </span>
        <span>
          Median RTT: <span className="text-white">{metrics.medianRttMs.toFixed(1)}ms</span>
        </span>
        <span>
          P95: <span className="text-white">{metrics.p95RttMs.toFixed(1)}ms</span>
        </span>
      </div>
    </div>
  );
}
