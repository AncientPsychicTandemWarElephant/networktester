// SOW-022: Ping Statistics Table

import { memo } from 'react';
import type { WatchedDevice } from './types';

export interface PingStatsTableProps {
  devices: WatchedDevice[];
}

function formatMs(value: number | null): string {
  if (value === null) return '--';
  return `${value.toFixed(1)}ms`;
}

function formatPercent(value: number): string {
  return `${value.toFixed(1)}%`;
}

export const PingStatsTable = memo(function PingStatsTable({
  devices,
}: PingStatsTableProps) {
  return (
    <div
      className="bg-gray-800/50 rounded-lg border border-gray-700 overflow-hidden"
      data-testid="ping-stats-table"
      aria-live="polite"
    >
      <div className="px-4 py-2 border-b border-gray-700 bg-gray-800">
        <h3 className="font-bold text-sm">STATISTICS</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-800/50">
            <tr>
              <th className="w-[200px] px-4 py-2 text-left font-bold">DEVICE</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">CURR</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">AVG</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">MIN</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">MAX</th>
              <th className="w-[100px] px-4 py-2 text-right font-bold">LOSS</th>
            </tr>
          </thead>
          <tbody>
            {devices.map((device) => (
              <tr
                key={device.id}
                className="border-t border-gray-700"
                data-testid={`stats-row-${device.ip}`}
              >
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2">
                    <span
                      className="w-3 h-0.5 rounded"
                      style={{ backgroundColor: device.color }}
                    />
                    <span className="truncate">{device.name}</span>
                  </div>
                </td>
                <td className="px-4 py-2 text-right font-mono">
                  {formatMs(device.stats.current)}
                </td>
                <td className="px-4 py-2 text-right font-mono">
                  {formatMs(device.stats.average)}
                </td>
                <td className="px-4 py-2 text-right font-mono">
                  {formatMs(device.stats.min)}
                </td>
                <td className="px-4 py-2 text-right font-mono">
                  {formatMs(device.stats.max)}
                </td>
                <td className="px-4 py-2 text-right font-mono">
                  <span className="flex items-center justify-end gap-1">
                    {formatPercent(device.stats.lossPercent)}
                    {device.stats.hasWarning && (
                      <span className="text-yellow-500" aria-label="Warning">⚠</span>
                    )}
                  </span>
                </td>
              </tr>
            ))}
            {devices.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-4 text-center text-gray-500">
                  No devices being watched
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
});
