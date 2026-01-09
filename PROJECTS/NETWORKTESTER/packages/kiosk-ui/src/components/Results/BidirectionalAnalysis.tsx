// SOW-023: Bidirectional Analysis Component

import { memo } from 'react';
import type { ChannelMetrics, AnalysisResult } from '../../types/profiles';

export interface BidirectionalAnalysisProps {
  channelMetrics: ChannelMetrics[];
  analysisResults: AnalysisResult[];
}

function formatBytes(bytes: number): string {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(2)} GB`;
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`;
  return `${bytes} B`;
}

function formatPackets(count: number): string {
  if (count >= 1e6) return `${(count / 1e6).toFixed(2)}M`;
  if (count >= 1e3) return `${(count / 1e3).toFixed(1)}K`;
  return count.toString();
}

export const BidirectionalAnalysis = memo(function BidirectionalAnalysis({
  channelMetrics,
  analysisResults,
}: BidirectionalAnalysisProps) {
  const verdictColors = {
    pass: 'text-green-500',
    fail: 'text-red-500',
    warning: 'text-yellow-500',
  };

  const verdictIcons = {
    pass: '●',
    fail: '✕',
    warning: '⚠',
  };

  return (
    <div
      className="space-y-6"
      data-testid="bidirectional-analysis"
    >
      {/* Sent vs Received Comparison */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden">
        <div className="px-4 py-3 bg-gray-800/50 border-b border-gray-700">
          <h3 className="font-bold">BIDIRECTIONAL ANALYSIS</h3>
        </div>

        <div className="p-4">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400">
                <th className="w-[200px] text-left py-2"></th>
                <th className="text-right py-2">KIOSK (SENT)</th>
                <th className="text-right py-2">AGENT (RECEIVED)</th>
              </tr>
            </thead>
            <tbody>
              {channelMetrics.map((cm) => (
                <tr key={cm.channel} className="border-t border-gray-700">
                  <td className="py-3 font-medium">
                    {cm.channel} <span className="text-gray-500">({cm.trafficType})</span>
                  </td>
                  <td className="py-3 text-right">
                    <div>{formatPackets(cm.kioskSent.packets)} pkts</div>
                    <div className="text-gray-500">{formatBytes(cm.kioskSent.bytes)}</div>
                  </td>
                  <td className="py-3 text-right">
                    <div>{formatPackets(cm.agentReceived.packets)} pkts</div>
                    <div className="text-gray-500">{formatBytes(cm.agentReceived.bytes)}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Analysis Summary */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden">
        <div className="px-4 py-3 bg-gray-800/50 border-b border-gray-700">
          <h3 className="font-bold">ANALYSIS SUMMARY</h3>
        </div>

        <div className="p-4 space-y-4">
          {analysisResults.map((result) => (
            <div
              key={result.channel}
              className="flex items-start gap-4 pb-4 border-b border-gray-700 last:border-0 last:pb-0"
            >
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium">{result.channel}</span>
                  <span className="text-gray-500">({result.trafficType}):</span>
                </div>
                <div className="text-gray-400 text-sm space-y-1">
                  {result.packetLossPercent !== undefined && (
                    <div>{result.packetLossPercent.toFixed(2)}% packet loss</div>
                  )}
                  {result.jitterMs !== undefined && (
                    <div>{result.jitterMs.toFixed(1)}ms jitter</div>
                  )}
                  {result.rttMs !== undefined && (
                    <div>{result.rttMs.toFixed(1)}ms avg RTT</div>
                  )}
                  {result.frameLossPercent !== undefined && (
                    <div>~{result.frameLossPercent.toFixed(3)}% frame loss</div>
                  )}
                  {result.outOfOrderPercent !== undefined && (
                    <div>{result.outOfOrderPercent.toFixed(3)}% out-of-order</div>
                  )}
                </div>
                <div className="text-gray-500 text-sm mt-1">
                  {result.recommendation}
                </div>
              </div>
              <div className={`text-lg font-bold ${verdictColors[result.verdict]}`}>
                {verdictIcons[result.verdict]} {result.verdict.toUpperCase()}
              </div>
            </div>
          ))}

          {analysisResults.length === 0 && (
            <div className="text-gray-500 text-center py-4">
              No analysis results available
            </div>
          )}
        </div>
      </div>
    </div>
  );
});
