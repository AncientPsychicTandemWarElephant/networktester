// SOW-017: Channel Status Table - Simplified for Production Test
// SOW-026: Renamed Port → Channel for consistency

import type { ChannelResult, ChannelStatus } from './types';

export interface ChannelStatusTableProps {
  channels: ChannelResult[];        // Channel test results
  threshold: number;                // Pass/fail threshold in Mbps
}

const STATUS_CONFIG: Record<ChannelStatus, { icon: string; color: string; text: string }> = {
  pending: { icon: '○', color: 'text-gray-400', text: 'PEND' },
  testing: { icon: '▶', color: 'text-blue-500', text: 'TEST' },
  pass: { icon: '●', color: 'text-green-500', text: 'PASS' },
  fail: { icon: '✗', color: 'text-red-500', text: 'FAIL' },
  skipped: { icon: '⊘', color: 'text-yellow-500', text: 'SKIP' },
};

export function ChannelStatusTable({ channels, threshold }: ChannelStatusTableProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="channel-status-table"
    >
      <h3 className="font-bold mb-4">CHANNEL STATUS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-base" role="table" aria-label="Channel test results">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[80px] px-4 py-2 text-left">CH</th>
              <th className="w-[100px] px-4 py-2 text-left">STATUS</th>
              <th className="w-[100px] px-4 py-2 text-left">SPEED</th>
            </tr>
          </thead>
          <tbody>
            {channels.map((result, idx) => {
              const config = STATUS_CONFIG[result.status];
              const speedDisplay =
                result.speedMbps != null ? `${result.speedMbps}Mbps` : '-';

              return (
                <tr
                  key={result.channel}
                  className={`border-t border-gray-700 ${
                    result.status === 'testing' ? 'bg-blue-500/10' : ''
                  }`}
                  aria-label={`${result.channel}: ${config.text}`}
                  data-testid={`channel-status-row-${idx + 1}`}
                >
                  <td className="px-4 py-2 font-medium">{result.channel}</td>
                  <td className={`px-4 py-2 ${config.color}`}>
                    <span className="flex items-center gap-2">
                      <span>{config.icon}</span>
                      <span>{config.text}</span>
                    </span>
                  </td>
                  <td className="px-4 py-2">{speedDisplay}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Threshold Display */}
      <div
        className="mt-3 text-sm text-gray-400"
        data-testid="threshold-display"
      >
        Threshold: {threshold} Mbps
      </div>
    </div>
  );
}

// Re-export types for convenience
export type { ChannelResult, ChannelStatus } from './types';
