// SOW-022 + SOW-030: Ping Statistics Table with checkbox column

import { memo, useMemo, useCallback } from 'react';
import type { WatchedDevice } from './types';

export interface PingStatsTableProps {
  watchedDevices: WatchedDevice[];
  availableDevices: { ip: string; name: string }[];
  watchedIds: Set<string>;
  onToggleWatch: (device: { ip: string; name: string }) => void;
  maxWatchedDevices?: number;
}

function formatMs(value: number | null): string {
  if (value === null) return '--';
  return `${value.toFixed(1)}ms`;
}

function formatPercent(value: number): string {
  return `${value.toFixed(1)}%`;
}

interface DeviceRowProps {
  device: { ip: string; name: string };
  watchedDevice?: WatchedDevice;
  isWatched: boolean;
  isDisabled: boolean;
  onToggle: () => void;
}

const DeviceRow = memo(function DeviceRow({
  device,
  watchedDevice,
  isWatched,
  isDisabled,
  onToggle,
}: DeviceRowProps) {
  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if ((e.key === 'Enter' || e.key === ' ') && !isDisabled) {
        e.preventDefault();
        onToggle();
      }
    },
    [isDisabled, onToggle]
  );

  return (
    <tr
      className="border-t border-gray-700"
      data-testid={`stats-row-${device.ip}`}
    >
      {/* Checkbox column */}
      <td className="w-[50px] px-4 py-2">
        <div
          role="checkbox"
          aria-checked={isWatched}
          aria-label={`Watch ${device.name}`}
          aria-disabled={isDisabled && !isWatched}
          tabIndex={0}
          onClick={!isDisabled || isWatched ? onToggle : undefined}
          onKeyDown={handleKeyDown}
          className={`
            w-5 h-5 rounded flex items-center justify-center cursor-pointer
            transition-all focus-ring
            ${isWatched
              ? 'bg-blue-600 text-white'
              : isDisabled
                ? 'bg-gray-700 border-2 border-gray-600 opacity-50 cursor-not-allowed'
                : 'bg-gray-700 border-2 border-gray-500 hover:border-gray-400'
            }
          `}
          data-testid={`device-checkbox-${device.ip}`}
        >
          {isWatched && <span className="text-sm font-bold">✓</span>}
        </div>
      </td>
      <td className="px-4 py-2">
        <div className="flex items-center gap-2">
          {watchedDevice && (
            <span
              className="w-3 h-0.5 rounded"
              style={{ backgroundColor: watchedDevice.color }}
            />
          )}
          <span className="truncate">{device.name}</span>
        </div>
      </td>
      <td className="px-4 py-2 text-right font-mono">
        {watchedDevice ? formatMs(watchedDevice.stats.current) : '--'}
      </td>
      <td className="px-4 py-2 text-right font-mono">
        {watchedDevice ? formatMs(watchedDevice.stats.average) : '--'}
      </td>
      <td className="px-4 py-2 text-right font-mono">
        {watchedDevice ? formatMs(watchedDevice.stats.min) : '--'}
      </td>
      <td className="px-4 py-2 text-right font-mono">
        {watchedDevice ? formatMs(watchedDevice.stats.max) : '--'}
      </td>
      <td className="px-4 py-2 text-right font-mono">
        <span className="flex items-center justify-end gap-1">
          {watchedDevice ? formatPercent(watchedDevice.stats.lossPercent) : '--'}
          {watchedDevice?.stats.hasWarning && (
            <span className="text-yellow-500" aria-label="Warning">⚠</span>
          )}
        </span>
      </td>
    </tr>
  );
});

export const PingStatsTable = memo(function PingStatsTable({
  watchedDevices,
  availableDevices,
  watchedIds,
  onToggleWatch,
  maxWatchedDevices = 10,
}: PingStatsTableProps) {
  // Create a map of watched devices for quick lookup
  const watchedDeviceMap = useMemo(() => {
    const map = new Map<string, WatchedDevice>();
    watchedDevices.forEach((d) => map.set(d.ip, d));
    return map;
  }, [watchedDevices]);

  // Sort devices: watched first, then unwatched
  const sortedDevices = useMemo(() => {
    return [...availableDevices].sort((a, b) => {
      const aWatched = watchedIds.has(a.ip);
      const bWatched = watchedIds.has(b.ip);
      if (aWatched && !bWatched) return -1;
      if (!aWatched && bWatched) return 1;
      return a.name.localeCompare(b.name);
    });
  }, [availableDevices, watchedIds]);

  const isAtLimit = watchedIds.size >= maxWatchedDevices;

  return (
    <div
      className="bg-gray-800/50 rounded-lg border border-gray-700 overflow-hidden"
      data-testid="ping-stats-table"
      aria-live="polite"
    >
      <div className="px-4 py-2 border-b border-gray-700 bg-gray-800 flex items-center justify-between">
        <h3 className="font-bold text-sm">STATISTICS</h3>
        <span className="text-xs text-gray-400">
          {watchedIds.size}/{maxWatchedDevices} devices watched
        </span>
      </div>
      <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-800/50 sticky top-0">
            <tr>
              <th className="w-[50px] px-4 py-2 text-left"></th>
              <th className="w-[200px] px-4 py-2 text-left font-bold">DEVICE</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">CURR</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">AVG</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">MIN</th>
              <th className="w-[80px] px-4 py-2 text-right font-bold">MAX</th>
              <th className="w-[100px] px-4 py-2 text-right font-bold">LOSS</th>
            </tr>
          </thead>
          <tbody>
            {sortedDevices.map((device) => {
              const isWatched = watchedIds.has(device.ip);
              const watchedDevice = watchedDeviceMap.get(device.ip);
              return (
                <DeviceRow
                  key={device.ip}
                  device={device}
                  watchedDevice={watchedDevice}
                  isWatched={isWatched}
                  isDisabled={isAtLimit && !isWatched}
                  onToggle={() => onToggleWatch(device)}
                />
              );
            })}
            {availableDevices.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-4 text-center text-gray-500">
                  No online devices available
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
});
