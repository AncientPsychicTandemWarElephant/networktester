// SOW-018: Timeline Panel with event markers and playhead

import type { TimelineEvent } from './types';

export interface TimelinePanelProps {
  duration: number;               // Total duration in seconds
  elapsed: number;                // Current elapsed time in seconds
  events: TimelineEvent[];        // Scheduled events
  isRunning: boolean;
  onEditPlan: () => void;
}

// Format seconds as M:SS
function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

export function TimelinePanel({
  duration,
  elapsed,
  events,
  isRunning,
  onEditPlan,
}: TimelinePanelProps) {
  // Calculate playhead position (0-100%)
  const playheadPosition = duration > 0 ? (elapsed / duration) * 100 : 0;

  // Calculate event marker positions
  const eventPositions = events.map(event => ({
    ...event,
    position: duration > 0 ? (event.time / duration) * 100 : 0,
  }));

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="timeline-panel"
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold">TIMELINE</h3>
        <div className="flex items-center gap-3">
          <span className={`text-sm ${isRunning ? 'text-blue-400' : 'text-gray-400'}`}>
            {isRunning ? '▶' : '⏸'} {formatTime(elapsed)}/{formatTime(duration)}
          </span>
        </div>
      </div>

      {/* Timeline Bar */}
      <div className="relative h-[40px] mb-2">
        {/* Background track */}
        <div className="absolute top-1/2 left-0 right-0 h-1 bg-gray-700 rounded -translate-y-1/2" />

        {/* Progress fill */}
        <div
          className="absolute top-1/2 left-0 h-1 bg-blue-500 rounded -translate-y-1/2 transition-all duration-1000"
          style={{ width: `${playheadPosition}%` }}
        />

        {/* Event markers */}
        {eventPositions.map((event, idx) => (
          <div
            key={`${event.name}-${event.time}`}
            className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2"
            style={{ left: `${event.position}%` }}
            data-testid={`timeline-event-${idx}`}
          >
            <div
              className={`w-3 h-3 rounded-full border-2 ${
                elapsed >= event.time
                  ? 'bg-blue-500 border-blue-400'
                  : 'bg-gray-700 border-gray-500'
              }`}
            />
          </div>
        ))}

        {/* Playhead */}
        <div
          className="absolute top-0 -translate-x-1/2 flex flex-col items-center pointer-events-none"
          style={{ left: `${playheadPosition}%` }}
          data-testid="timeline-playhead"
        >
          <div className="w-0 h-0 border-l-[6px] border-r-[6px] border-t-[8px] border-l-transparent border-r-transparent border-t-blue-500" />
          <div className="w-0.5 h-[32px] bg-blue-500" />
        </div>
      </div>

      {/* Event Labels */}
      <div className="relative h-[20px] text-xs text-gray-400">
        {eventPositions.map((event) => (
          <div
            key={`label-${event.name}-${event.time}`}
            className="absolute -translate-x-1/2 truncate max-w-[60px]"
            style={{ left: `${event.position}%` }}
          >
            {event.name}
          </div>
        ))}
      </div>

      {/* Edit Plan Button */}
      <div className="flex justify-end mt-4">
        <button
          type="button"
          onClick={onEditPlan}
          disabled={isRunning}
          className={`px-4 py-2 rounded-lg font-bold text-sm transition-all focus-ring
            ${isRunning
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-700 hover:bg-gray-600 text-white btn-press'
            }
          `}
          data-testid="edit-plan-button"
        >
          EDIT PLAN
        </button>
      </div>
    </div>
  );
}
