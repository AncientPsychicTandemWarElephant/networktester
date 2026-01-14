// SOW-020: Bidirectional Analysis Panel (Optional - when agent data available)

import type { ChannelComparison } from './types';

export interface BidirectionalAnalysisPanelProps {
  channelComparisons: ChannelComparison[];
}

const STATUS_COLORS: Record<string, string> = {
  pass: 'text-green-400',
  warn: 'text-yellow-400',
  fail: 'text-red-400',
};

export function BidirectionalAnalysisPanel({ channelComparisons }: BidirectionalAnalysisPanelProps) {
  if (channelComparisons.length === 0) return null;

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="bidirectional-panel"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold">BIDIRECTIONAL ANALYSIS</h3>
        <span className="text-sm text-green-400">(Agent data available)</span>
      </div>

      {/* Comparison table */}
      <div className="overflow-hidden rounded-lg border border-gray-700 mb-4">
        <table className="w-full text-sm" aria-label="Bidirectional packet analysis">
          <thead className="bg-gray-800">
            <tr>
              <th className="px-3 py-2 text-left w-[100px]">Channel</th>
              <th className="px-3 py-2 text-left">Type</th>
              <th className="px-3 py-2 text-right">KIOSK (SENT)</th>
              <th className="px-3 py-2 text-right">AGENT (RECEIVED)</th>
            </tr>
          </thead>
          <tbody>
            {channelComparisons.map((comparison, idx) => (
              <tr
                key={comparison.channel}
                className="border-t border-gray-700"
                data-testid={`bidir-channel-${idx + 1}`}
              >
                <td className="px-3 py-2 font-medium">{comparison.channel}</td>
                <td className="px-3 py-2 text-gray-400">{comparison.trafficType}</td>
                <td className="px-3 py-2 text-right">
                  {formatPackets(comparison.kioskSent.packets)} pkts
                </td>
                <td className="px-3 py-2 text-right">
                  {formatPackets(comparison.agentReceived.packets)} pkts
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Verdicts */}
      <div className="space-y-2">
        <h4 className="text-sm font-bold text-gray-400">VERDICTS:</h4>
        {channelComparisons.map((comparison, idx) => {
          const colorClass = STATUS_COLORS[comparison.verdict.status];
          return (
            <div
              key={comparison.channel}
              className="flex gap-2 text-sm"
              data-testid={`verdict-${idx + 1}`}
            >
              <span className="w-[60px] text-gray-400">{comparison.channel}:</span>
              <span className={colorClass}>
                {comparison.verdict.lossPercent.toFixed(2)}% loss -
                {' '}{comparison.verdict.status.toUpperCase()}
                {comparison.verdict.message && ` (${comparison.verdict.message})`}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function formatPackets(count: number): string {
  if (count >= 1000000) {
    return `${(count / 1000000).toFixed(1)}M`;
  }
  if (count >= 1000) {
    return `${(count / 1000).toFixed(0)}K`;
  }
  return count.toString();
}
