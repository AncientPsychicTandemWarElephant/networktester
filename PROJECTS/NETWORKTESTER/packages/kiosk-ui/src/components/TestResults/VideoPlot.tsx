// SOW-082: Video frame timing visualization

import { Sparkline } from './Sparkline';
import type { VideoPlotMetrics } from './types';

interface VideoPlotProps {
  channel: string;
  metrics: VideoPlotMetrics;
}

export function VideoPlot({ channel, metrics }: VideoPlotProps) {
  // Calculate jitter values (deviation from target interval)
  const jitterValues = metrics.frameTimings.map((t) =>
    Math.abs(t - metrics.targetIntervalMs)
  );

  return (
    <div className="bg-gray-800/30 rounded-lg p-3 mt-2" data-testid="video-plot">
      <div className="text-sm font-medium text-gray-400 mb-2">
        {channel} Video: Frame Timing
      </div>
      <Sparkline
        data={jitterValues}
        height={40}
        highlightMax={true}
      />
      <div className="flex gap-6 text-xs text-gray-400 mt-2">
        <span>
          Frames: <span className="text-white">{metrics.frameCount.toLocaleString()}</span>
        </span>
        <span>
          Avg jitter: <span className="text-white">{metrics.avgJitterMs.toFixed(1)}ms</span>
        </span>
        <span>
          Max: <span className="text-white">{metrics.maxJitterMs.toFixed(1)}ms</span>
        </span>
        <span>
          Drops:{' '}
          <span className={metrics.droppedFrames > 0 ? 'text-red-400' : 'text-white'}>
            {metrics.droppedFrames}
          </span>
        </span>
      </div>
    </div>
  );
}
