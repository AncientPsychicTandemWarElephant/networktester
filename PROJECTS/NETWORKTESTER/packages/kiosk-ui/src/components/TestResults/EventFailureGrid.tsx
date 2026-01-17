// SOW-081: Event-based Failure Analysis Grid
// Replaces flat FailureAnalysisPanel with event-based grid view

import type { SegmentResult } from './SegmentResultsPanel';

export interface EventFailureGridProps {
  segments: SegmentResult[];
  channelNames: string[];
}

// Format time as M:SS
const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${String(secs).padStart(2, '0')}`;
};

// Status icon component
const StatusIcon = ({ status }: { status: 'pass' | 'fail' }) => (
  <span
    className={`text-lg ${status === 'pass' ? 'text-green-500' : 'text-red-500'}`}
    data-testid={`status-icon-${status}`}
  >
    {status === 'pass' ? '✓' : '✗'}
  </span>
);

// Get channel status from segment
const getChannelStatus = (
  segment: SegmentResult,
  channelName: string
): 'pass' | 'fail' | 'none' => {
  const channel = segment.channels.find((ch) => ch.channel === channelName);
  if (!channel) return 'none';
  return channel.status;
};

export function EventFailureGrid({
  segments,
  channelNames,
}: EventFailureGridProps): JSX.Element {
  // Calculate totals
  const totalFailures = segments.reduce((sum, seg) => sum + seg.failCount, 0);
  const failedEventCount = segments.filter((seg) => seg.failCount > 0).length;
  const failedSegments = segments.filter((seg) => seg.failCount > 0);

  if (segments.length === 0) {
    return (
      <div
        data-testid="event-failure-grid"
        className="bg-card border border-card-border rounded-lg p-4"
      >
        <h3 className="font-bold text-lg text-gray-400">FAILURE ANALYSIS</h3>
        <div className="text-gray-500 text-center py-4">No segment data available</div>
      </div>
    );
  }

  return (
    <div
      data-testid="event-failure-grid"
      className="bg-card border border-card-border rounded-lg p-4"
    >
      {/* REQ-5: Summary Header */}
      <h3
        className="font-bold text-lg text-red-400 mb-4 flex items-center justify-between"
        data-testid="failure-summary-header"
      >
        <span className="flex items-center gap-2">
          <span className="text-xl">✗</span>
          FAILURE ANALYSIS
        </span>
        <span className="text-sm font-normal text-gray-400">
          {totalFailures} failure{totalFailures !== 1 ? 's' : ''} in {failedEventCount} of{' '}
          {segments.length} events
        </span>
      </h3>

      {/* REQ-2: Grid Header Row */}
      <div
        className="grid gap-2 text-sm mb-2"
        style={{
          gridTemplateColumns: `minmax(150px, 1fr) 90px repeat(${channelNames.length}, 50px) auto`,
        }}
      >
        <div className="font-bold text-gray-400">Event</div>
        <div className="font-bold text-gray-400">Time</div>
        {channelNames.map((ch) => (
          <div key={ch} className="font-bold text-gray-400 text-center text-xs">
            {ch}
          </div>
        ))}
        <div className="font-bold text-gray-400 text-right">Issues</div>
      </div>

      {/* REQ-3: Event Rows */}
      <div className="space-y-1">
        {segments.map((segment) => {
          const hasFailures = segment.failCount > 0;
          return (
            <div
              key={segment.index}
              className={`grid gap-2 text-sm py-1 border-b border-gray-700/50 last:border-0 ${
                hasFailures ? 'bg-red-500/5' : ''
              }`}
              style={{
                gridTemplateColumns: `minmax(150px, 1fr) 90px repeat(${channelNames.length}, 50px) auto`,
              }}
              data-testid={`event-row-${segment.index}`}
            >
              <div className="truncate">
                <span className="text-gray-500 mr-2">{segment.index}.</span>
                <span className={hasFailures ? 'text-red-300' : 'text-white'}>
                  {segment.eventName}
                </span>
              </div>
              <div className="text-gray-400 font-mono text-xs">
                {formatTime(segment.startTime)}→{formatTime(segment.endTime)}
              </div>
              {channelNames.map((ch) => {
                const status = getChannelStatus(segment, ch);
                if (status === 'none') {
                  return (
                    <div key={ch} className="text-center text-gray-600">
                      —
                    </div>
                  );
                }
                return (
                  <div key={ch} className="text-center">
                    <StatusIcon status={status} />
                  </div>
                );
              })}
              <div className="text-right">
                {hasFailures && (
                  <span className="text-red-400 text-xs font-medium">
                    {segment.failCount} fail{segment.failCount !== 1 ? 's' : ''}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* REQ-4: Failure Details Section */}
      {failedSegments.length > 0 && (
        <div className="mt-4">
          <h4 className="text-sm font-bold text-gray-400 mb-3">FAILURE DETAILS</h4>
          <div className="space-y-4">
            {failedSegments.map((segment) => (
              <div
                key={segment.index}
                className="bg-gray-800/50 rounded-lg p-3"
                data-testid={`failure-details-${segment.index}`}
              >
                <div className="font-bold text-red-400 mb-2">
                  {segment.index}. {segment.eventName} ({formatTime(segment.startTime)} →{' '}
                  {formatTime(segment.endTime)}):
                </div>
                <div className="space-y-1 ml-4">
                  {segment.channels
                    .filter((ch) => ch.status === 'fail')
                    .map((ch) => (
                      <div key={ch.channel} className="flex items-baseline gap-4 text-sm">
                        <span className="font-medium text-white w-20">{ch.channel}</span>
                        <span className="text-gray-400 w-32 truncate">({ch.trafficType})</span>
                        <span className="text-red-400 w-24">
                          {ch.throughputMbps.toFixed(1)} Mbps
                        </span>
                        <span className="text-red-400 font-bold uppercase text-xs">
                          {ch.failureReason || 'FAILED'}
                        </span>
                      </div>
                    ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
