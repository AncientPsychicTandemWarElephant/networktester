// SOW-017: Live Log Component (shared with Load/Interference Test)
// SOW-026: Using shared LogEntry type

import { useEffect, useRef } from 'react';
import type { LogEntry } from '../../types/shared';

// Re-export for convenience
export type { LogEntry } from '../../types/shared';

export interface LiveLogProps {
  entries: LogEntry[];            // Log entries to display
  maxEntries?: number;            // Default 100
}

const LEVEL_COLORS: Record<string, string> = {
  info: 'text-gray-300',
  success: 'text-green-400',
  warning: 'text-yellow-400',
  error: 'text-red-400',
};

export function LiveLog({ entries, maxEntries = 100 }: LiveLogProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when entries change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [entries]);

  // Limit entries to maxEntries
  const displayEntries = entries.slice(-maxEntries);

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-1 h-full flex flex-col"
      data-testid="live-log"
    >
      {/* Log content area - dark grey background box */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto font-mono text-sm leading-5 scroll-smooth bg-gray-900 rounded p-1.5"
        role="log"
        aria-live="polite"
        aria-label="Activity log"
      >
        {displayEntries.length === 0 ? (
          <p className="text-gray-500 italic">No activity yet...</p>
        ) : (
          displayEntries.map((entry, idx) => {
            const levelColor = LEVEL_COLORS[entry.level || 'info'];
            return (
              <div
                key={`${entry.timestamp}-${idx}`}
                className={`${levelColor} whitespace-nowrap`}
                data-testid={`log-entry-${idx}`}
              >
                <span className="text-gray-500 mr-2">{entry.timestamp}</span>
                {entry.icon && <span className="mr-1">{entry.icon}</span>}
                <span>{entry.message}</span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
