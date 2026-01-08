// SOW-020: Event Log Panel for test results

import { useEffect, useRef } from 'react';
import type { ResultEvent } from './types';
import { formatMMSS, SEVERITY_COLORS } from './types';

export interface EventLogPanelProps {
  events: ResultEvent[];
}

export function EventLogPanel({ events }: EventLogPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when events change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [events]);

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 h-full flex flex-col"
      data-testid="event-log-panel"
    >
      <h3 className="font-bold mb-3 shrink-0">EVENT LOG</h3>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto font-mono text-sm space-y-1 touch-scroll"
        role="log"
        aria-live="polite"
        aria-label="Event log"
      >
        {events.length === 0 ? (
          <p className="text-gray-400 text-center py-4">No events recorded</p>
        ) : (
          events.map((event, idx) => {
            const colorClass = SEVERITY_COLORS[event.severity || 'info'];
            return (
              <div
                key={idx}
                className="flex gap-2 items-start"
                data-testid={`event-log-entry-${idx}`}
              >
                <span className="text-gray-500 shrink-0 w-[50px]">
                  {formatMMSS(event.time)}
                </span>
                <span className={`shrink-0 ${colorClass}`}>{event.icon}</span>
                <span className="flex-1">
                  {event.label}
                  {event.context && (
                    <span className="text-gray-500 ml-2">({event.context})</span>
                  )}
                </span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
