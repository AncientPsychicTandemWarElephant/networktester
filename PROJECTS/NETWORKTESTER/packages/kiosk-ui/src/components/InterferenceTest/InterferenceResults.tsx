// SOW-075: Interference Results - Correlation view and summary

import { useMemo } from 'react';
import {
  FEEDBACK_BUTTONS,
  type FeedbackType,
  type InterferenceFeedbackEntry,
  type FeedbackSummary,
  type SystemUnderTest,
} from './types';
import { FeedbackLog } from './FeedbackLog';

export interface InterferenceResultsProps {
  feedback: InterferenceFeedbackEntry[];
  systemUnderTest: SystemUnderTest | null;
  profileName: string;
  duration: number;
  onExport: () => void;
  onRunAgain: () => void;
}

// Format duration as MM:SS
function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// SOW-075 REQ-11: Calculate feedback summary
function calculateFeedbackSummary(feedback: InterferenceFeedbackEntry[]): FeedbackSummary {
  const byType = {} as FeedbackSummary['byType'];

  FEEDBACK_BUTTONS.forEach(({ type }) => {
    const entries = feedback.filter(f => f.type === type);
    if (entries.length === 0) {
      byType[type] = { count: 0, avgThroughput: 0, maxThroughput: 0, minThroughput: 0 };
    } else {
      const throughputs = entries.map(e => e.throughputAtTime ?? 0).filter(t => t > 0);
      byType[type] = {
        count: entries.length,
        avgThroughput: throughputs.length > 0 ? throughputs.reduce((a, b) => a + b, 0) / throughputs.length : 0,
        maxThroughput: throughputs.length > 0 ? Math.max(...throughputs) : 0,
        minThroughput: throughputs.length > 0 ? Math.min(...throughputs) : 0,
      };
    }
  });

  return { total: feedback.length, byType };
}

// Get label for feedback type
function getFeedbackLabel(type: FeedbackType): string {
  const btn = FEEDBACK_BUTTONS.find(b => b.type === type);
  return btn?.label || type;
}

export function InterferenceResults({
  feedback,
  systemUnderTest,
  profileName,
  duration,
  onExport,
  onRunAgain,
}: InterferenceResultsProps) {
  const summary = useMemo(() => calculateFeedbackSummary(feedback), [feedback]);

  // Group by category for display
  const videoTypes: FeedbackType[] = ['video_choppy', 'video_frozen'];
  const ctrlTypes: FeedbackType[] = ['ctrl_lag', 'ctrl_lost'];
  const otherTypes: FeedbackType[] = ['lost_conn', 'audio_issues'];
  const recoveredType: FeedbackType = 'all_good';

  const renderTypeStat = (type: FeedbackType) => {
    const stat = summary.byType[type];
    if (stat.count === 0) return null;

    return (
      <div key={type} className="flex justify-between text-sm">
        <span className="text-gray-300">{getFeedbackLabel(type)}:</span>
        <span className="text-gray-400">
          {stat.count} {stat.avgThroughput > 0 && `(avg ${stat.avgThroughput.toFixed(0)} Mbps)`}
        </span>
      </div>
    );
  };

  return (
    <div
      className="h-full flex flex-col gap-4"
      data-testid="interference-results-summary"
    >
      {/* Two column layout: Summary + Feedback Log */}
      <div className="flex-1 grid grid-cols-2 gap-4">
        {/* Summary panel */}
        <div className="bg-card border border-card-border rounded-lg p-4">
          <h3 className="font-bold mb-4 text-gray-400">SUMMARY</h3>

          <div className="space-y-3">
            {/* Test info */}
            <div className="space-y-1">
              <div className="flex justify-between text-sm">
                <span className="text-gray-400">Duration:</span>
                <span className="font-mono text-white">{formatDuration(duration)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-400">Profile:</span>
                <span className="text-white">{profileName || '-'}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-400">System:</span>
                <span className="text-white">{systemUnderTest?.label || '-'}</span>
              </div>
            </div>

            <hr className="border-gray-700" />

            {/* VIDEO stats */}
            {videoTypes.some(t => summary.byType[t].count > 0) && (
              <>
                <h4 className="text-xs text-yellow-500 font-semibold">VIDEO</h4>
                {videoTypes.map(renderTypeStat)}
              </>
            )}

            {/* CONTROL stats */}
            {ctrlTypes.some(t => summary.byType[t].count > 0) && (
              <>
                <h4 className="text-xs text-yellow-500 font-semibold mt-2">CONTROL</h4>
                {ctrlTypes.map(renderTypeStat)}
              </>
            )}

            {/* OTHER stats */}
            {otherTypes.some(t => summary.byType[t].count > 0) && (
              <>
                <h4 className="text-xs text-red-500 font-semibold mt-2">OTHER</h4>
                {otherTypes.map(renderTypeStat)}
              </>
            )}

            {/* RECOVERED */}
            {summary.byType[recoveredType].count > 0 && (
              <div className="flex justify-between text-sm mt-2">
                <span className="text-green-400 font-semibold">RECOVERED:</span>
                <span className="text-green-400">{summary.byType[recoveredType].count}</span>
              </div>
            )}

            {/* No feedback message */}
            {summary.total === 0 && (
              <div className="text-gray-500 text-sm">No feedback recorded during test.</div>
            )}
          </div>
        </div>

        {/* Feedback log panel */}
        <div className="bg-card border border-card-border rounded-lg p-4 flex flex-col">
          <h3 className="font-bold mb-4 text-gray-400">FEEDBACK LOG</h3>
          <div className="flex-1 overflow-auto">
            <FeedbackLog entries={feedback} maxEntries={20} />
          </div>
        </div>
      </div>

      {/* Footer actions */}
      <div className="flex justify-end gap-4">
        <button
          type="button"
          onClick={onExport}
          className="w-[160px] h-[50px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press flex items-center justify-center gap-2"
          data-testid="interference-export-btn"
        >
          EXPORT CSV
        </button>
        <button
          type="button"
          onClick={onRunAgain}
          className="w-[160px] h-[50px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press flex items-center justify-center gap-2"
          data-testid="run-again-btn"
        >
          RUN AGAIN
        </button>
      </div>
    </div>
  );
}

// SOW-075 REQ-12: CSV Export helper
export function generateFeedbackCSV(
  feedback: InterferenceFeedbackEntry[],
  systemUnderTest: SystemUnderTest | null,
  profileName: string,
  duration: number
): string {
  const summary = calculateFeedbackSummary(feedback);
  const now = new Date().toISOString().replace('T', ' ').slice(0, 19);

  let csv = 'Interference Test Results\n';
  csv += `Profile,${profileName || '-'}\n`;
  csv += `System,${systemUnderTest?.label || '-'} (${systemUnderTest?.ip || '-'})\n`;
  csv += `Duration,${formatDuration(duration)}\n`;
  csv += `Date,${now}\n`;
  csv += '\n';

  csv += 'Feedback Log\n';
  csv += 'Time (elapsed),Timestamp,Type,Throughput (Mbps)\n';
  feedback.forEach(entry => {
    const mins = Math.floor(entry.elapsedSeconds / 60);
    const secs = entry.elapsedSeconds % 60;
    const elapsed = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    csv += `${elapsed},${entry.timestamp},${entry.type},${entry.throughputAtTime?.toFixed(1) || '-'}\n`;
  });
  csv += '\n';

  csv += 'Summary\n';
  csv += 'Type,Count,Avg Throughput,Max Throughput\n';
  FEEDBACK_BUTTONS.forEach(({ type }) => {
    const stat = summary.byType[type];
    if (stat.count > 0) {
      csv += `${type},${stat.count},${stat.avgThroughput.toFixed(1)},${stat.maxThroughput.toFixed(1)}\n`;
    }
  });

  return csv;
}
