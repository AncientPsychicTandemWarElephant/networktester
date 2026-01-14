// SOW-020: Summary Panel for test results

import type { TestSummary } from './types';
import { formatMMSS } from './types';

export interface SummaryPanelProps {
  testType: 'interference' | 'load';
  summary: TestSummary;
}

export function SummaryPanel({ testType, summary }: SummaryPanelProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-6"
      data-testid="summary-panel"
      role="region"
      aria-label="Test summary"
      aria-live="polite"
    >
      <h3 className="font-bold mb-4">SUMMARY</h3>

      <div className="space-y-3 text-sm">
        <div className="flex justify-between">
          <span className="text-gray-400">Test Type:</span>
          <span className="font-medium">
            {testType === 'interference' ? 'Interference' : 'Load Test'}
          </span>
        </div>

        <div className="flex justify-between">
          <span className="text-gray-400">Duration:</span>
          <span className="font-medium">{formatMMSS(summary.duration)}</span>
        </div>

        <div className="flex justify-between">
          <span className="text-gray-400">Channels:</span>
          <span className="font-medium">{summary.activeChannels} active</span>
        </div>

        {/* Load Test specific */}
        {testType === 'load' && (
          <>
            {summary.planName && (
              <div className="flex justify-between">
                <span className="text-gray-400">Plan:</span>
                <span className="font-medium">{summary.planName}</span>
              </div>
            )}
            {summary.avgThroughput !== undefined && (
              <div className="flex justify-between">
                <span className="text-gray-400">Avg Throughput:</span>
                <span className="font-medium">{formatThroughput(summary.avgThroughput)}</span>
              </div>
            )}
            {summary.peakThroughput !== undefined && (
              <div className="flex justify-between">
                <span className="text-gray-400">Peak Throughput:</span>
                <span className="font-medium">{formatThroughput(summary.peakThroughput)}</span>
              </div>
            )}
          </>
        )}
      </div>

      {/* Feedback counts for Interference Test */}
      {testType === 'interference' && summary.feedbackCounts && (
        <div className="mt-6">
          <div className="grid grid-cols-3 gap-2">
            <FeedbackCount
              icon="✓"
              count={summary.feedbackCounts.good}
              label="GOOD"
              colorClass="text-green-400 bg-green-500/20 border-green-500/30"
            />
            <FeedbackCount
              icon="⚠"
              count={summary.feedbackCounts.warning}
              label="WARN"
              colorClass="text-yellow-400 bg-yellow-500/20 border-yellow-500/30"
            />
            <FeedbackCount
              icon="✗"
              count={summary.feedbackCounts.critical}
              label="CRIT"
              colorClass="text-red-400 bg-red-500/20 border-red-500/30"
            />
          </div>
        </div>
      )}
    </div>
  );
}

interface FeedbackCountProps {
  icon: string;
  count: number;
  label: string;
  colorClass: string;
}

function FeedbackCount({ icon, count, label, colorClass }: FeedbackCountProps) {
  return (
    <div className={`border rounded-lg p-3 text-center ${colorClass}`}>
      <div className="text-lg font-bold">
        {icon} {count}
      </div>
      <div className="text-xs opacity-80">{label}</div>
    </div>
  );
}

function formatThroughput(mbps: number): string {
  if (mbps >= 1000) {
    return `${(mbps / 1000).toFixed(1)} Gbps`;
  }
  return `${mbps.toFixed(0)} Mbps`;
}
