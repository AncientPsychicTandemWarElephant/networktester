// SOW-075: Feedback Log - Displays recent operator feedback entries

import { FEEDBACK_BUTTONS, type InterferenceFeedbackEntry } from './types';
import { FEEDBACK_SEVERITY_COLORS } from './constants';

export interface FeedbackLogProps {
  entries: InterferenceFeedbackEntry[];
  maxEntries?: number;
}

// Format elapsed seconds as MM:SS
function formatElapsed(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

export function FeedbackLog({ entries, maxEntries = 6 }: FeedbackLogProps) {
  // Show most recent entries at top
  const displayEntries = entries.slice(-maxEntries).reverse();

  return (
    <div
      className="space-y-1 text-sm"
      data-testid="feedback-log"
    >
      <h4 className="text-xs text-gray-500 font-semibold mb-2">RECENT</h4>
      {displayEntries.length === 0 ? (
        <div className="text-gray-500 text-xs">No feedback recorded</div>
      ) : (
        displayEntries.map((entry) => {
          const buttonConfig = FEEDBACK_BUTTONS.find(b => b.type === entry.type);
          const icon = buttonConfig?.icon || '?';
          const label = buttonConfig?.label || entry.type;
          const color = FEEDBACK_SEVERITY_COLORS[entry.severity] || '#6b7280';

          return (
            <div
              key={entry.id}
              className="flex items-center gap-2"
            >
              <span className="text-gray-400 font-mono text-xs">
                {formatElapsed(entry.elapsedSeconds)}
              </span>
              <span style={{ color }}>
                {icon} {label}
              </span>
              {entry.throughputAtTime !== undefined && (
                <span className="text-gray-500 text-xs">
                  ({entry.throughputAtTime.toFixed(0)} Mbps)
                </span>
              )}
            </div>
          );
        })
      )}
    </div>
  );
}
