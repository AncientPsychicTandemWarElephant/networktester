// SOW-022: Watch View Popup with live ping latency plot

import { memo } from 'react';
import type { WatchedDevice } from './types';
import { PingLatencyPlot } from './PingLatencyPlot';
import { PingStatsTable } from './PingStatsTable';
import { WarningBanner } from './WarningBanner';

export interface WatchViewPopupProps {
  isOpen: boolean;
  watchedDevices: WatchedDevice[];
  onClearHistory: () => void;
  onClose: () => void;
}

export const WatchViewPopup = memo(function WatchViewPopup({
  isOpen,
  watchedDevices,
  onClearHistory,
  onClose,
}: WatchViewPopupProps) {
  if (!isOpen) return null;

  const hasWarning = watchedDevices.some((d) => d.stats.hasWarning);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="watch-view-title"
      data-testid="watch-view-popup"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/70"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Popup Content */}
      <div
        className="relative bg-card border border-card-border rounded-2xl shadow-2xl flex flex-col"
        style={{
          width: 'min(90%, 1600px)',
          height: '85%',
        }}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b border-card-border flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h2 id="watch-view-title" className="text-xl font-bold">
              LIVE PING MONITOR
            </h2>
            <WarningBanner visible={hasWarning} />
          </div>
          <span className="text-gray-400">
            Watching: {watchedDevices.length} device{watchedDevices.length !== 1 ? 's' : ''}
          </span>
        </div>

        {/* Main Content */}
        <div className="flex-1 overflow-auto p-6 space-y-6">
          {/* Ping Latency Plot */}
          <div className="bg-gray-900 rounded-lg border border-gray-700 p-4">
            <PingLatencyPlot devices={watchedDevices} windowSeconds={60} />
          </div>

          {/* Statistics Table */}
          <PingStatsTable devices={watchedDevices} />
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-card-border flex items-center justify-end gap-4">
          <button
            type="button"
            onClick={onClearHistory}
            className="px-6 h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
            aria-label="Clear ping history"
            data-testid="clear-history-button"
          >
            CLEAR HISTORY
          </button>
          <button
            type="button"
            onClick={onClose}
            className="px-6 h-[56px] rounded-xl font-bold text-lg bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
            aria-label="Close watch view"
            data-testid="close-watch-view-button"
          >
            CLOSE
          </button>
        </div>
      </div>
    </div>
  );
});
