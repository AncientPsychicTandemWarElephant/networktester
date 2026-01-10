// SOW-017: Live Log Component (shared with Load/Interference Test)
// SOW-026: Using shared LogEntry type
// SOW-035: Enhanced with rich log styling

import { useEffect, useRef } from 'react';
import type { LogEntry } from '../../types/shared';

// Re-export for convenience
export type { LogEntry } from '../../types/shared';

export interface LiveLogProps {
  entries: LogEntry[];            // Log entries to display
  maxEntries?: number;            // Default 100
}

// SOW-035: Extended level colors with event and summary types
const LEVEL_COLORS: Record<string, string> = {
  info: 'text-gray-300',
  success: 'text-green-400',
  warning: 'text-yellow-400',
  error: 'text-red-400',
  event: 'text-blue-400',
  summary: 'text-purple-300',
};

// SOW-035: Icons for each level
const LEVEL_ICONS: Record<string, string> = {
  info: 'ℹ',
  success: '✓',
  warning: '⚠',
  error: '✕',
  event: '▶',
  summary: '═',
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
            const level = entry.level || 'info';
            const levelColor = LEVEL_COLORS[level];
            // SOW-035: Use entry icon if provided, otherwise use level icon
            const icon = entry.icon || LEVEL_ICONS[level];
            const hasDetails = entry.details && (
              entry.details.channels?.length ||
              entry.details.aggregate ||
              entry.details.threshold
            );

            return (
              <div
                key={`${entry.timestamp}-${idx}`}
                className={`${levelColor} whitespace-pre-wrap`}
                data-testid={`log-entry-${idx}`}
              >
                <span className="text-gray-500 mr-2">{entry.timestamp}</span>
                {icon && <span className="mr-1">{icon}</span>}
                <span>{entry.message}</span>
                {/* SOW-035: Render rich details if present */}
                {hasDetails && entry.details && (
                  <div className="ml-16 text-xs text-gray-400 mt-0.5">
                    {entry.details.channels?.map((ch) => (
                      <div key={ch.channel} className="flex gap-2">
                        <span className={ch.status === 'ok' ? 'text-green-400' : ch.status === 'warning' ? 'text-yellow-400' : 'text-red-400'}>
                          {ch.channel}:
                        </span>
                        <span>{ch.throughputMbps.toFixed(0)} Mbps</span>
                        {ch.jitterMs !== undefined && <span>J:{ch.jitterMs.toFixed(1)}ms</span>}
                        {ch.lossPercent !== undefined && <span>L:{ch.lossPercent.toFixed(2)}%</span>}
                      </div>
                    ))}
                    {entry.details.aggregate && (
                      <div className="text-gray-300">
                        Total: {entry.details.aggregate.throughputMbps.toFixed(0)} Mbps
                        {entry.details.aggregate.efficiency !== undefined && (
                          <span> ({entry.details.aggregate.efficiency.toFixed(1)}% efficiency)</span>
                        )}
                      </div>
                    )}
                    {entry.details.threshold && (
                      <div className="text-yellow-400">
                        {entry.details.threshold.metric}: {entry.details.threshold.value} (limit: {entry.details.threshold.limit})
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
