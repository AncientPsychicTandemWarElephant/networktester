// SOW-021: Port Results Table with threshold bars

import type { PortTestResult } from './types';
import { STATUS_CONFIG } from './types';

export interface PortResultsTableProps {
  ports: PortTestResult[];
  threshold: number;
}

export function PortResultsTable({ ports, threshold: _threshold }: PortResultsTableProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="port-results-table"
    >
      <h3 className="font-bold mb-4">PORT RESULTS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-base">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[100px] px-4 py-3 text-left font-bold">PORT</th>
              <th className="w-[150px] px-4 py-3 text-left font-bold">STATUS</th>
              <th className="w-[150px] px-4 py-3 text-left font-bold">SPEED</th>
              <th className="px-4 py-3 text-left font-bold">THRESHOLD</th>
            </tr>
          </thead>
          <tbody>
            {ports.map((port, idx) => {
              const config = STATUS_CONFIG[port.status];
              const percent = port.thresholdPercent || 0;
              // Cap display at 120% for visual bar
              const displayPercent = Math.min(percent, 120);
              const barWidth = (displayPercent / 120) * 100;

              return (
                <tr
                  key={port.port}
                  className={`border-t border-gray-700 ${
                    port.status === 'fail' ? 'bg-red-500/10' : ''
                  }`}
                  data-testid={`port-row-${idx + 1}`}
                >
                  <td className="px-4 py-3 font-medium">{port.port}</td>
                  <td
                    className={`px-4 py-3 font-medium ${config.colorClass}`}
                    data-testid={`port-status-${idx + 1}`}
                  >
                    {config.icon} {config.label}
                  </td>
                  <td
                    className="px-4 py-3"
                    data-testid={`port-speed-${idx + 1}`}
                  >
                    {port.speedMbps !== undefined ? `${port.speedMbps} Mbps` : '-'}
                  </td>
                  <td className="px-4 py-3">
                    {port.status !== 'skipped' && port.thresholdPercent !== undefined && (
                      <div className="flex items-center gap-3">
                        <div
                          className="flex-1 h-6 bg-gray-700 rounded overflow-hidden"
                          data-testid={`threshold-bar-${idx + 1}`}
                        >
                          <div
                            className={`h-full ${
                              port.status === 'pass' ? 'bg-green-500' : 'bg-red-500'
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
