// SOW-017: Channel Selection Popup
// SOW-026: Renamed Port → Channel for consistency

import { useEffect, useCallback } from 'react';
import { CHANNELS } from '../../constants/channels';

export interface ChannelSelectionPopupProps {
  isOpen: boolean;
  selectedChannels: string[];       // ["CH 1", "CH 2", ...]
  onToggleChannel: (channel: string) => void;
  onClose: () => void;
  onConfirm: () => void;
}

export function ChannelSelectionPopup({
  isOpen,
  selectedChannels,
  onToggleChannel,
  onClose,
  onConfirm,
}: ChannelSelectionPopupProps) {
  // Handle escape key
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    },
    [onClose]
  );

  useEffect(() => {
    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown);
      return () => document.removeEventListener('keydown', handleKeyDown);
    }
  }, [isOpen, handleKeyDown]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="channel-selection-title"
      data-testid="channel-selection-popup"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/70"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Popup Container */}
      <div className="relative w-[600px] bg-card border border-card-border rounded-xl shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="px-6 py-4 border-b border-card-border">
          <h2 id="channel-selection-title" className="text-xl font-bold text-center">
            CHANNEL SELECTION
          </h2>
        </div>

        {/* Channel Toggles */}
        <div className="p-6">
          <div className="flex justify-center gap-3">
            {CHANNELS.map((channel) => {
              const isSelected = selectedChannels.includes(channel);
              const channelNum = channel.replace('CH ', '');

              return (
                <button
                  key={channel}
                  type="button"
                  onClick={() => onToggleChannel(channel)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      onToggleChannel(channel);
                    }
                  }}
                  className={`
                    w-[100px] h-[120px] rounded-xl
                    flex flex-col items-center justify-center gap-2
                    border-2 transition-all duration-150
                    focus-ring btn-press
                    ${
                      isSelected
                        ? 'bg-green-600 border-green-500 text-white'
                        : 'bg-gray-700 border-gray-600 text-gray-300'
                    }
                  `}
                  role="button"
                  aria-pressed={isSelected}
                  aria-label={`Channel ${channelNum}: ${isSelected ? 'ON' : 'OFF'}`}
                  data-testid={`channel-toggle-${channelNum}`}
                  tabIndex={0}
                >
                  <span className="text-lg font-bold">{channel}</span>
                  <span className="text-2xl">{isSelected ? '●' : '○'}</span>
                  <span className="text-sm font-medium">
                    {isSelected ? 'ON' : 'OFF'}
                  </span>
                </button>
              );
            })}
          </div>

          <p className="text-center text-gray-400 mt-4">
            Tap a channel to toggle ON/OFF
          </p>
        </div>

        {/* Footer with Buttons */}
        <div className="px-6 py-4 border-t border-card-border flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="w-[120px] h-[60px] rounded-xl font-bold text-lg
              bg-gray-700 hover:bg-gray-600 text-white
              transition-all focus-ring btn-press"
            data-testid="popup-cancel-button"
          >
            CANCEL
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="w-[120px] h-[60px] rounded-xl font-bold text-lg
              bg-blue-600 hover:bg-blue-700 text-white
              transition-all focus-ring btn-press"
            data-testid="popup-ok-button"
          >
            OK
          </button>
        </div>
      </div>
    </div>
  );
}
