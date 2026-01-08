// SOW-020: Individual event marker for timeline

import type { ResultEvent } from './types';
import { SEVERITY_COLORS } from './types';

export interface EventMarkerProps {
  event: ResultEvent;
  index: number;
  left: number;                         // Percentage position from left
}

export function EventMarker({ event, index, left }: EventMarkerProps) {
  const colorClass = SEVERITY_COLORS[event.severity || 'info'];

  return (
    <div
      className="absolute bottom-0 transform -translate-x-1/2 flex flex-col items-center"
      style={{ left: `${left}%` }}
      data-testid={`event-marker-${index}`}
      title={`${event.label}${event.context ? ` (${event.context})` : ''}`}
    >
      <span className={`text-lg ${colorClass}`}>{event.icon}</span>
      <span className="text-xs text-gray-400 whitespace-nowrap max-w-[60px] truncate">
        {event.label}
      </span>
    </div>
  );
}
