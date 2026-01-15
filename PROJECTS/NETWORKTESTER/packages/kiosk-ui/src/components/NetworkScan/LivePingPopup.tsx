// SOW-030: Live Ping Popup with configurable ping rate, window size, and Y-axis controls

import { memo, useEffect, useRef } from 'react';
import type {
  WatchedDevice,
  PingRate,
  WindowSize,
  YAxisState,
} from './types';
import { PING_RATE_OPTIONS, WINDOW_SIZE_OPTIONS } from './types';
import { PingLatencyPlot } from './PingLatencyPlot';
import { PingStatsTable } from './PingStatsTable';
import { WarningBanner } from './WarningBanner';

export interface LivePingPopupProps {
  isOpen: boolean;
  availableDevices: { ip: string; name: string }[];
  watchedDevices: WatchedDevice[];
  watchedIds: Set<string>;
  onToggleWatch: (device: { ip: string; name: string }) => void;
  onClearHistory: () => void;
  onClose: () => void;
  // Ping rate
  pingRate: PingRate;
  onPingRateChange: (rate: PingRate) => void;
  // Window size
  windowSize: WindowSize;
  onWindowSizeChange: (size: WindowSize) => void;
  // Y-axis
  yAxisState: YAxisState;
  onYAxisChange: (state: YAxisState) => void;
}

export const LivePingPopup = memo(function LivePingPopup({
  isOpen,
  availableDevices,
  watchedDevices,
  watchedIds,
  onToggleWatch,
  onClearHistory,
  onClose,
  pingRate,
  onPingRateChange,
  windowSize,
  onWindowSizeChange,
  yAxisState,
  onYAxisChange,
}: LivePingPopupProps) {
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const livePingButtonRef = useRef<HTMLButtonElement | null>(null);

  // Focus management
  useEffect(() => {
    if (isOpen) {
      // Store reference to the trigger button
      livePingButtonRef.current = document.querySelector('[data-testid="live-ping-button"]');
      // Focus close button on open
      closeButtonRef.current?.focus();
    } else if (livePingButtonRef.current) {
      // Return focus to LIVE PING button on close
      livePingButtonRef.current.focus();
    }
  }, [isOpen]);

  // Handle escape key
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const hasWarning = watchedDevices.some((d) => d.stats.hasWarning);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center animate-fade-in"
      role="dialog"
      aria-modal="true"
      aria-labelledby="live-ping-title"
      data-testid="live-ping-popup"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/70"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Popup Content */}
      <div
        className="relative bg-card border border-card-border rounded-2xl shadow-2xl flex flex-col animate-scale-in"
        style={{
          width: 'min(90%, 1600px)',
          height: '85%',
        }}
      >
        {/* Header with CLOSE button */}
        <div className="px-6 py-4 border-b border-card-border flex items-center justify-between">
          <div className="flex items-center gap-4">
            {/* SOW-076: Label as ICMP to distinguish from HTTP ping shown in StatusBar */}
            <h2 id="live-ping-title" className="text-xl font-bold">
              LIVE PING MONITOR
              <span className="text-sm font-normal text-gray-400 ml-2">(ICMP)</span>
            </h2>
            <WarningBanner visible={hasWarning} />
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            className="px-4 h-[44px] rounded-lg font-bold bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
            aria-label="Close live ping monitor"
            data-testid="close-live-ping-button"
          >
            CLOSE
          </button>
        </div>

        {/* Main Content */}
        <div className="flex-1 overflow-auto p-6 space-y-4">
          {/* Control Row: Ping Rate and Window Size */}
          <div className="flex items-center justify-between flex-wrap gap-4">
            {/* Ping Rate Selector */}
            <div
              className="inline-flex gap-2 items-center"
              role="radiogroup"
              aria-label="Ping rate"
              data-testid="ping-rate-selector"
            >
              <span className="text-gray-400 text-sm mr-2">Ping Rate:</span>
              {PING_RATE_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  role="radio"
                  aria-checked={pingRate === option.value}
                  onClick={() => onPingRateChange(option.value)}
                  className={`
                    px-3 py-1.5 rounded-lg text-sm min-h-[36px]
                    transition-all focus-ring
                    ${pingRate === option.value
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                    }
                  `}
                  data-testid={`ping-rate-${option.value}`}
                >
                  {option.label}
                </button>
              ))}
            </div>

            {/* Window Size Selector */}
            <div
              className="inline-flex gap-2 items-center"
              role="radiogroup"
              aria-label="Window size"
              data-testid="window-size-selector"
            >
              <span className="text-gray-400 text-sm mr-2">Window:</span>
              {WINDOW_SIZE_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  role="radio"
                  aria-checked={windowSize === option.value}
                  onClick={() => onWindowSizeChange(option.value)}
                  className={`
                    px-3 py-1.5 rounded-lg text-sm min-h-[36px]
                    transition-all focus-ring
                    ${windowSize === option.value
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                    }
                  `}
                  data-testid={`window-size-${option.value}`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>

          {/* Ping Latency Plot with Y-axis controls */}
          <div className="bg-gray-900 rounded-lg border border-gray-700 p-4">
            <PingLatencyPlot
              devices={watchedDevices}
              windowSize={windowSize}
              yAxisState={yAxisState}
              onYAxisChange={onYAxisChange}
            />
          </div>

          {/* Statistics Table with checkboxes */}
          <PingStatsTable
            watchedDevices={watchedDevices}
            availableDevices={availableDevices}
            watchedIds={watchedIds}
            onToggleWatch={onToggleWatch}
          />
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-card-border flex items-center justify-start">
          <button
            type="button"
            onClick={onClearHistory}
            className="px-6 h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
            aria-label="Clear ping history"
            data-testid="clear-history-button"
          >
            CLEAR HISTORY
          </button>
        </div>
      </div>
    </div>
  );
});
