// SOW-079 Part F: Segment Results Panel
// Replaces flat PortDetailsTable with nested event/channel view

import { SegmentPlot } from './SegmentPlot';
import type { SegmentPlotData } from './types';

interface ChannelResult {
  channel: string;           // "CH 1", "CH 2", etc.
  trafficType: string;       // "Bulk TCP", "Video 4K", "Lidar MID360"
  throughputMbps: number;
  status: 'pass' | 'fail';
  failureReason?: string;    // "Connection timeout", "Below threshold", etc.
  plotData?: SegmentPlotData;  // SOW-082: Optional detailed metrics for inline plots
}

interface SegmentResult {
  index: number;
  eventName: string;
  startTime: number;         // seconds
  endTime: number;           // seconds
  channels: ChannelResult[];
  aggregateMbps: number;
  passCount: number;
  failCount: number;
}

interface SegmentResultsPanelProps {
  segments: SegmentResult[];
  totalDuration: number;
}

// REQ-F2: Get status badge for segment
const getSegmentStatus = (passCount: number, failCount: number) => {
  const total = passCount + failCount;
  if (failCount === 0) return { label: 'PASS', color: 'green', icon: '✓', count: `${passCount}/${total}` };
  if (passCount === 0) return { label: 'FAIL', color: 'red', icon: '✗', count: `0/${total}` };
  return { label: 'PARTIAL', color: 'yellow', icon: '⚠', count: `${passCount}/${total}` };
};

// REQ-F2: Format time as M:SS
const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${String(secs).padStart(2, '0')}`;
};

// REQ-F3: Tree connector component
const TreeConnector = ({ isLast }: { isLast: boolean }) => (
  <span className="text-gray-600 font-mono mr-2 select-none">
    {isLast ? '└─' : '├─'}
  </span>
);

export function SegmentResultsPanel({ segments, totalDuration }: SegmentResultsPanelProps) {
  if (!segments || segments.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4" data-testid="segment-results-panel">
        <h3 className="font-bold text-lg mb-4">SEGMENT RESULTS</h3>
        <div className="text-gray-400 text-center py-4">No segment data available</div>
      </div>
    );
  }

  // REQ-F5: Calculate summary stats
  const totalChannels = segments.reduce((sum, seg) => sum + seg.channels.length, 0);
  const totalPass = segments.reduce((sum, seg) => sum + seg.passCount, 0);
  const totalFail = segments.reduce((sum, seg) => sum + seg.failCount, 0);
  const avgThroughput = segments.length > 0
    ? segments.reduce((sum, seg) => sum + seg.aggregateMbps, 0) / segments.length
    : 0;

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="segment-results-panel">
      <h3 className="font-bold text-lg mb-4">SEGMENT RESULTS</h3>

      {/* Segment list */}
      <div className="space-y-4">
        {segments.map((segment) => {
          const status = getSegmentStatus(segment.passCount, segment.failCount);
          const badgeColors = {
            green: 'bg-green-500/20 text-green-400',
            yellow: 'bg-yellow-500/20 text-yellow-400',
            red: 'bg-red-500/20 text-red-400',
          };

          return (
            <div
              key={segment.index}
              className="border-b border-gray-700 last:border-0 pb-3 last:pb-0"
              data-testid={`segment-${segment.index}`}
            >
              {/* REQ-F2: Segment header row */}
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-3">
                  <span className="text-gray-500 font-mono text-sm w-6">#{segment.index}</span>
                  <span className="text-lg font-semibold">{segment.eventName}</span>
                  <span className="text-gray-400 font-mono text-sm">
                    {formatTime(segment.startTime)} → {formatTime(segment.endTime)}
                  </span>
                </div>
                <span className={`px-2 py-0.5 rounded text-sm font-medium ${badgeColors[status.color as keyof typeof badgeColors]}`}>
                  {status.icon} {status.label} ({status.count})
                </span>
              </div>

              {/* REQ-F3: Nested channel rows */}
              <div className="ml-8 space-y-1">
                {segment.channels.map((channel, idx) => {
                  const isLast = idx === segment.channels.length - 1;
                  const isPass = channel.status === 'pass';

                  return (
                    <div
                      key={channel.channel}
                      className="flex items-center text-sm"
                      data-testid={`segment-${segment.index}-channel-${channel.channel.replace(/\s/g, '-')}`}
                    >
                      <TreeConnector isLast={isLast} />
                      <span className="font-medium w-16">{channel.channel}</span>
                      <span className="text-gray-400 w-36 truncate">{channel.trafficType}</span>
                      <span className="font-mono text-right w-28">
                        {channel.throughputMbps.toFixed(1)} Mbps
                      </span>
                      <span className={`ml-2 ${isPass ? 'text-green-400' : 'text-red-400'}`}>
                        {isPass ? '✓' : '✗'}
                      </span>
                      {channel.failureReason && (
                        <span className="ml-2 text-red-400 text-xs italic truncate max-w-[200px]">
                          {channel.failureReason}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* REQ-F4: Segment subtotal */}
              {segment.channels.length > 1 && (
                <div className="ml-8 mt-2 flex items-center text-sm">
                  <span className="w-16" />
                  <span className="w-36" />
                  <span className="font-mono text-right w-28 border-t border-gray-600 pt-1 font-semibold">
                    {segment.aggregateMbps.toFixed(1)} Mbps
                  </span>
                </div>
              )}

              {/* SOW-082: Per-channel inline plots for video/lidar/rs485 */}
              {segment.channels
                .filter((ch) => ch.plotData && ch.plotData.type !== 'bulk')
                .map((ch) => (
                  <SegmentPlot
                    key={`${segment.index}-${ch.channel}-plot`}
                    channel={ch.channel}
                    trafficType={ch.trafficType}
                    plotData={ch.plotData}
                  />
                ))}
            </div>
          );
        })}
      </div>

      {/* REQ-F5: Summary footer */}
      <div
        className="mt-4 pt-3 border-t border-gray-700 bg-gray-800/50 rounded -mx-4 -mb-4 px-4 py-3 flex flex-wrap gap-x-6 gap-y-2 text-sm"
        data-testid="segment-results-summary"
      >
        <span>
          <span className="text-gray-400">Segments:</span>{' '}
          <span className="font-bold">{segments.length}</span>
        </span>
        <span>
          <span className="text-gray-400">Duration:</span>{' '}
          <span className="font-bold">{formatTime(totalDuration)}</span>
        </span>
        <span>
          <span className="text-gray-400">Pass Rate:</span>{' '}
          <span className={`font-bold ${totalFail === 0 ? 'text-green-400' : totalPass === 0 ? 'text-red-400' : 'text-yellow-400'}`}>
            {totalPass}/{totalChannels} channels ({totalChannels > 0 ? Math.round((totalPass / totalChannels) * 100) : 0}%)
          </span>
        </span>
        <span>
          <span className="text-gray-400">Avg Throughput:</span>{' '}
          <span className="font-bold">{avgThroughput.toFixed(1)} Mbps</span>
        </span>
      </div>
    </div>
  );
}

export type { SegmentResultsPanelProps, SegmentResult, ChannelResult };
