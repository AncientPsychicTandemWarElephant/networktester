/**
 * SOW-106 R4: Analysis Time Estimate Display
 *
 * Shows estimated post-test analysis time for video tests.
 * Displays prominently in test config screen to set user expectations.
 */

import { useMemo } from 'react';
import { TimelineEvent, calculatePlanAnalysisTime } from './types';

export interface AnalysisTimeEstimateProps {
  events: TimelineEvent[];
  duration: number;
  className?: string;
}

/**
 * Format duration in seconds to human-readable string.
 * Examples: "~15s", "~2m 15s", "~1h 5m"
 */
function formatDuration(seconds: number): string {
  if (seconds < 60) {
    return `~${seconds}s`;
  }

  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;

  if (mins < 60) {
    return secs > 0 ? `~${mins}m ${secs}s` : `~${mins}m`;
  }

  const hours = Math.floor(mins / 60);
  const remainingMins = mins % 60;

  if (remainingMins > 0) {
    return `~${hours}h ${remainingMins}m`;
  }
  return `~${hours}h`;
}

/**
 * Displays estimated analysis time for video tests.
 *
 * Only shows when there are video events that require deferred analysis.
 */
export function AnalysisTimeEstimate({
  events,
  duration,
  className = '',
}: AnalysisTimeEstimateProps) {
  const totalAnalysisTime = useMemo(() => {
    return calculatePlanAnalysisTime(events, duration);
  }, [events, duration]);

  // Don't show if no analysis required
  if (totalAnalysisTime === 0) {
    return null;
  }

  const formatted = formatDuration(totalAnalysisTime);

  return (
    <div
      className={`flex items-center gap-2 text-sm text-amber-400 ${className}`}
      data-testid="analysis-time-estimate"
    >
      <span className="text-lg">&#128337;</span>
      <span>Post-test analysis: {formatted}</span>
    </div>
  );
}

export default AnalysisTimeEstimate;
