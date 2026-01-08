import type { TestEvent } from './types';

export interface ResultsTimelineProps {
  events: TestEvent[];
  maxLevel: number;
  firstWarningLevel: number | null;
  headroomPercent: number | null;
}

export function ResultsTimeline({
  events,
  maxLevel,
  firstWarningLevel,
  headroomPercent,
}: ResultsTimelineProps) {
  const levelChanges = events.filter((e) => e.type === 'level_change' || e.type === 'start');
  const feedbackEvents = events.filter((e) => e.type === 'feedback');

  return (
    <div className="space-y-6" data-testid="results-timeline">
      {/* Headroom summary */}
      <div className="bg-card border border-card-border rounded-lg p-6 text-center">
        <h3 className="text-2xl font-bold mb-2">
          HEADROOM: {headroomPercent !== null ? `${headroomPercent}%` : 'N/A'}
        </h3>
        <p className="text-gray-400">
          {firstWarningLevel !== null
            ? `System showed first issues at ${firstWarningLevel}% interference`
            : 'No issues reported during test'}
        </p>
        <p className="text-gray-400">
          {headroomPercent !== null
            ? `Network can handle ${headroomPercent}% additional load before degradation`
            : 'Maximum level reached: ' + maxLevel + '%'}
        </p>
      </div>

      {/* Visual timeline */}
      <div className="bg-card border border-card-border rounded-lg p-6">
        <h3 className="font-bold mb-4">TIMELINE</h3>
        <div className="relative">
          {/* Track */}
          <div className="h-2 bg-gray-700 rounded-full relative">
            {/* Filled portion to max level */}
            <div
              className="absolute h-full bg-blue-500 rounded-full"
              style={{ width: `${maxLevel}%` }}
            />
            {/* Warning marker */}
            {firstWarningLevel !== null && (
              <div
                className="absolute top-1/2 -translate-y-1/2 w-4 h-4 bg-yellow-500 rounded-full border-2 border-white"
                style={{ left: `calc(${firstWarningLevel}% - 8px)` }}
                title={`First warning at ${firstWarningLevel}%`}
              />
            )}
          </div>

          {/* Tick marks */}
          <div className="flex justify-between text-xs text-gray-500 mt-2">
            <span>0%</span>
            <span>25%</span>
            <span>50%</span>
            <span>75%</span>
            <span>100%</span>
          </div>

          {/* Event markers */}
          <div className="mt-4 flex flex-wrap gap-2">
            {feedbackEvents.slice(0, 10).map((event, i) => {
              const severity = event.feedback?.severity || 'info';
              const colorClass =
                severity === 'critical'
                  ? 'bg-red-500'
                  : severity === 'warning'
                  ? 'bg-yellow-500'
                  : 'bg-green-500';
              return (
                <span
                  key={i}
                  className={`px-2 py-1 rounded text-xs font-medium ${colorClass}`}
                >
                  {event.feedback?.type.replace(/_/g, ' ').toUpperCase()} @ {event.level}%
                </span>
              );
            })}
          </div>
        </div>
      </div>

      {/* Event summary */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3">EVENT SUMMARY</h3>
        <div className="grid grid-cols-3 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-blue-400">{levelChanges.length}</div>
            <div className="text-sm text-gray-400">Level Changes</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-yellow-400">
              {feedbackEvents.filter((e) => e.feedback?.severity === 'warning').length}
            </div>
            <div className="text-sm text-gray-400">Warnings</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-red-400">
              {feedbackEvents.filter((e) => e.feedback?.severity === 'critical').length}
            </div>
            <div className="text-sm text-gray-400">Critical</div>
          </div>
        </div>
      </div>
    </div>
  );
}
