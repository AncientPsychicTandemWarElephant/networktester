// SOW-021: Channel Results Table with threshold bars
// SOW-026: Renamed Port -> Channel

import type { ChannelTestResult } from './types';
import { STATUS_CONFIG } from './types';

export interface PortResultsTableProps {
  ports: ChannelTestResult[];  // Legacy prop name kept for compatibility
  threshold: number;
}

export function PortResultsTable({ ports: channels, threshold: _threshold }: PortResultsTableProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="port-results-table"
    >
      <h3 className="font-bold mb-4">CHANNEL RESULTS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-base">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[100px] px-4 py-3 text-left font-bold">CHANNEL</th>
              <th className="w-[150px] px-4 py-3 text-left font-bold">STATUS</th>
              <th className="w-[150px] px-4 py-3 text-left font-bold">SPEED</th>
              <th className="px-4 py-3 text-left font-bold">THRESHOLD</th>
            </tr>
          </thead>
          <tbody>
            {channels.map((ch, idx) => {
              const config = STATUS_CONFIG[ch.status];
              const percent = ch.thresholdPercent || 0;
              // Cap display at 120% for visual bar
              const displayPercent = Math.min(percent, 120);
              const barWidth = (displayPercent / 120) * 100;

              return (
                <tr
                  key={ch.channel}
                  className={`border-t border-gray-700 ${
                    ch.status === 'fail' ? 'bg-red-500/10' : ''
                  }`}
                  data-testid={`channel-row-${idx + 1}`}
                >
                  <td className="px-4 py-3 font-medium">{ch.channel}</td>
                  <td
                    className={`px-4 py-3 font-medium ${config.colorClass}`}
                    data-testid={`channel-status-${idx + 1}`}
                  >
                    {config.icon} {config.label}
                  </td>
                  <td
                    className="px-4 py-3"
                    data-testid={`channel-speed-${idx + 1}`}
                  >
                    {ch.speedMbps !== undefined ? `${ch.speedMbps} Mbps` : '-'}
                  </td>
                  <td className="px-4 py-3">
                    {ch.status !== 'skipped' && ch.thresholdPercent !== undefined && (
                      <div className="flex items-center gap-3">
                        <div
                          className="flex-1 h-6 bg-gray-700 rounded overflow-hidden"
                          data-testid={`threshold-bar-${idx + 1}`}
                        >
                          <div
                            className={`h-full ${
                              ch.status === 'pass' ? 'bg-green-500' : 'bg-red-500'
                            }`}
                            style={{ width: `${barWidth}%` }}
                          />
                        </div>
                        <span className="w-[60px] text-right font-mono">
                          {Math.round(percent)}%
                        </span>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
