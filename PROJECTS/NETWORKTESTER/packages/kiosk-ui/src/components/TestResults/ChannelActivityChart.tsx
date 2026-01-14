// SOW-020: Channel Activity Chart with time-based timeline

import type { ChannelActivityData, ResultEvent } from './types';
import { getTimeTicks, formatMMSS } from './types';
import { EventMarker } from './EventMarker';

export interface ChannelActivityChartProps {
  duration: number;
  channels: ChannelActivityData[];
  events: ResultEvent[];
  testType: 'interference' | 'load';
}

export function ChannelActivityChart({
  duration,
  channels,
  events,
  testType,
}: ChannelActivityChartProps) {
  const ticks = getTimeTicks(duration);

  // Calculate segment width as percentage
  const getSegmentStyle = (segment: { startTime: number; endTime: number; level: number }) => {
    const left = (segment.startTime / duration) * 100;
    const width = ((segment.endTime - segment.startTime) / duration) * 100;

    // Intensity based on level
    let opacity = 0.2;
    if (segment.level > 0) {
      opacity = testType === 'load'
        ? Math.min(0.3 + (segment.level / 1000) * 0.7, 1) // Scale for Mbps
        : Math.min(0.3 + (segment.level / 100) * 0.7, 1); // Scale for percentage
    }

    return {
      left: `${left}%`,
      width: `${width}%`,
      opacity: segment.level > 0 ? opacity : 0.1,
    };
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="channel-activity-chart"
    >
      <h3 className="font-bold mb-4">CHANNEL ACTIVITY</h3>

      {/* Time axis */}
      <div className="relative h-6 mb-2" data-testid="time-axis">
        <div className="absolute inset-x-0 top-0 flex justify-between text-xs text-gray-400 px-[70px]">
          {ticks.map((tick) => (
            <span
              key={tick}
              className="absolute transform -translate-x-1/2"
              style={{ left: `${(tick / duration) * 100}%` }}
            >
              {formatMMSS(tick)}
            </span>
          ))}
        </div>
      </div>

      {/* Channel rows */}
      <div className="space-y-2 mb-4">
        {channels.map((channel, idx) => (
          <div
            key={channel.channel}
            className="flex items-center gap-2"
            data-testid={`channel-row-${idx + 1}`}
            aria-label={`${channel.channel} activity: ${channel.summaryValue}`}
          >
            {/* Channel label */}
            <span className="w-[60px] text-sm font-medium shrink-0">{channel.channel}</span>

            {/* Activity bar container */}
            <div className="flex-1 h-10 bg-gray-800 rounded relative overflow-hidden">
              {/* Render segments */}
              {channel.segments.map((segment, segIdx) => (
                <div
                  key={segIdx}
                  className={`absolute inset-y-0 ${
                    testType === 'interference' ? 'bg-orange-500' : 'bg-blue-500'
                  }`}
                  style={getSegmentStyle(segment)}
                />
              ))}

              {/* Grid lines at tick marks */}
              {ticks.map((tick) => (
                <div
                  key={tick}
                  className="absolute top-0 bottom-0 w-px bg-gray-600/30"
                  style={{ left: `${(tick / duration) * 100}%` }}
                />
              ))}
            </div>

            {/* Summary value */}
            <span className="w-[120px] text-sm text-right shrink-0 text-gray-300">
              {channel.summaryValue}
            </span>
          </div>
        ))}
      </div>

      {/* Event markers row */}
      <div className="relative h-12 ml-[70px] mr-[120px]">
        {events.map((event, idx) => {
          const left = (event.time / duration) * 100;
          return (
            <EventMarker
              key={idx}
              event={event}
              index={idx}
              left={left}
            />
          );
        })}
      </div>
    </div>
  );
}
