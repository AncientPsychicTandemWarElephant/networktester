import { useEffect, useRef } from 'react';
import type { TestEvent } from './types';

export interface TestLogProps {
  events: TestEvent[];
}

const SEVERITY_COLORS: Record<string, string> = {
  info: 'text-green-400',
  warning: 'text-yellow-400',
  critical: 'text-red-400',
};

function formatEventMessage(event: TestEvent): { text: string; color: string } {
  switch (event.type) {
    case 'start':
      return { text: `Started at ${event.level}%`, color: 'text-white' };
    case 'stop':
      return { text: `Test stopped at ${event.level}%`, color: 'text-white' };
    case 'level_change':
      return { text: `Level changed to ${event.level}%`, color: 'text-white' };
    case 'feedback':
      if (event.feedback) {
        const label = event.feedback.type === 'custom'
          ? event.feedback.customText || 'CUSTOM'
          : event.feedback.type.toUpperCase().replace(/_/g, ' ');
        return {
          text: `Operator: ${label}`,
          color: SEVERITY_COLORS[event.feedback.severity] || 'text-white',
        };
      }
      return { text: 'Feedback recorded', color: 'text-white' };
    default:
      return { text: 'Unknown event', color: 'text-gray-400' };
  }
}

export function TestLog({ events }: TestLogProps) {
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [events.length]);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4 h-full flex flex-col" data-testid="test-log-panel">
      <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">TEST LOG</h3>
      <div
        className="flex-1 overflow-y-auto max-h-[300px] scroll-smooth font-mono text-sm space-y-1"
        role="log"
        aria-live="polite"
        aria-label="Test event log"
        data-testid="test-log"
      >
        {events.length === 0 ? (
          <p className="text-gray-500 text-center py-4">No events yet</p>
        ) : (
          events.map((event, i) => {
            const { text, color } = formatEventMessage(event);
            return (
              <div key={i} className="flex gap-2" data-testid={`log-entry-${i}`}>
                <span className="text-gray-500 shrink-0">{event.timestamp}</span>
                <span className={color}>{text}</span>
              </div>
            );
          })
        )}
        <div ref={logEndRef} />
      </div>
    </div>
  );
}
