// SOW-019: Channel Control Popup with mode selection and level slider
// SOW-027: Added AUTO RAMP mode

import { useState, useEffect, useCallback } from 'react';
import type { ChannelState, ChannelMode } from './types';
import { CHANNELS, MODE_BUTTONS, getModeDisplay } from './types';

export interface ChannelControlPopupProps {
  isOpen: boolean;
  channels: ChannelState[];
  onApplyMode: (channels: string[], mode: ChannelMode, level?: number) => void;
  onStartAutoRamp?: (channels: string[]) => void;  // SOW-027
  isAutoRamping?: boolean;  // SOW-027
  onClose: () => void;
}

export function ChannelControlPopup({
  isOpen,
  channels,
  onApplyMode,
  onStartAutoRamp,
  isAutoRamping = false,
  onClose,
}: ChannelControlPopupProps) {
  const [selectedChannels, setSelectedChannels] = useState<Set<string>>(new Set());
  const [selectedMode, setSelectedMode] = useState<ChannelMode | 'stop' | 'auto'>('10s');
  const [constLevel, setConstLevel] = useState(50);

  // Reset selection when popup opens
  useEffect(() => {
    if (isOpen) {
      setSelectedChannels(new Set());
      setSelectedMode('10s');
      setConstLevel(50);
    }
  }, [isOpen]);

  // Handle escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  // Toggle channel selection
  const toggleChannel = useCallback((channel: string) => {
    setSelectedChannels(prev => {
      const next = new Set(prev);
      if (next.has(channel)) {
        next.delete(channel);
      } else {
        next.add(channel);
      }
      return next;
    });
  }, []);

  // Apply mode to selected channels
  const handleOk = useCallback(() => {
    if (selectedChannels.size === 0) {
      onClose();
      return;
    }

    // SOW-027: Handle AUTO RAMP mode
    if (selectedMode === 'auto') {
      if (onStartAutoRamp) {
        onStartAutoRamp(Array.from(selectedChannels));
      }
      onClose();
      return;
    }

    const mode: ChannelMode = selectedMode === 'stop' ? 'idle' : selectedMode;
    const level = selectedMode === 'const' ? constLevel : undefined;

    onApplyMode(Array.from(selectedChannels), mode, level);
    onClose();
  }, [selectedChannels, selectedMode, constLevel, onApplyMode, onStartAutoRamp, onClose]);

  // Get channel state by name
  const getChannel = (name: string): ChannelState | undefined => {
    return channels.find(c => c.channel === name);
  };

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="channel-control-title"
      data-testid="channel-control-popup"
    >
      <div className="bg-card border border-card-border rounded-xl p-6 max-w-3xl w-full mx-4">
        <h2
          id="channel-control-title"
          className="text-xl font-bold mb-6 text-center"
        >
          CHANNEL CONTROL
        </h2>

        {/* Channel Buttons with mini progress bars */}
        <div className="flex justify-center gap-3 mb-6">
          {CHANNELS.map((chName, idx) => {
            const ch = getChannel(chName);
            const isSelected = selectedChannels.has(chName);
            const isActive = ch && ch.mode !== 'idle';

            return (
              <button
                key={chName}
                type="button"
                onClick={() => toggleChannel(chName)}
                className={`w-[100px] h-[90px] rounded-lg flex flex-col items-center justify-center
                  border-2 transition-all focus-ring
                  ${isSelected
                    ? 'border-blue-500 bg-blue-500/20 ring-2 ring-blue-400'
                    : isActive
                      ? 'border-orange-500 bg-orange-500/10'
                      : 'border-gray-600 bg-gray-800'
                  }
                `}
                aria-pressed={isSelected}
                aria-label={`${chName}: ${ch ? getModeDisplay(ch.mode) : 'idle'}${isSelected ? ', selected' : ''}`}
                data-testid={`channel-btn-${idx + 1}`}
              >
                <span className="font-bold text-sm mb-1">{chName}</span>
                <span className={`text-xs mb-1 ${isActive ? 'text-orange-400' : 'text-gray-500'}`}>
                  {ch ? getModeDisplay(ch.mode) : 'idle'}
                </span>
                {/* Mini progress bar */}
                <div className="w-[70px] h-2 bg-gray-700 rounded overflow-hidden">
                  <div
                    className={`h-full ${isActive ? 'bg-orange-500' : 'bg-gray-600'}`}
                    style={{ width: `${ch?.level || 0}%` }}
                  />
                </div>
              </button>
            );
          })}
        </div>

        {/* Active indicator */}
        <div className="text-center text-sm text-gray-400 mb-4">
          {Array.from(selectedChannels).join(', ') || 'No channels selected'}
        </div>

        {/* Divider */}
        <div className="border-t border-gray-700 my-4" />

        {/* Apply to Selected Section */}
        <div className="mb-6">
          <p className="text-sm text-gray-400 mb-3">APPLY TO SELECTED:</p>

          {/* Mode Buttons */}
          <div className="mb-4">
            <p className="text-xs text-gray-500 mb-2">Mode:</p>
            <div className="flex flex-wrap gap-2 justify-center">
              {MODE_BUTTONS.map(({ mode, label }) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setSelectedMode(mode)}
                  className={`px-4 h-[60px] min-w-[80px] rounded-lg font-bold text-sm transition-all focus-ring
                    ${selectedMode === mode
                      ? mode === 'stop'
                        ? 'bg-red-600 text-white'
                        : 'bg-orange-600 text-white'
                      : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                    }
                  `}
                  aria-label={`Set mode to ${label}`}
                  data-testid={`mode-${mode}`}
                >
                  {label}
                </button>
              ))}
              {/* SOW-027: AUTO RAMP button */}
              {onStartAutoRamp && (
                <button
                  type="button"
                  onClick={() => setSelectedMode('auto')}
                  disabled={isAutoRamping}
                  className={`px-4 h-[60px] min-w-[100px] rounded-lg font-bold text-sm transition-all focus-ring
                    ${selectedMode === 'auto'
                      ? 'bg-blue-600 text-white'
                      : isAutoRamping
                        ? 'bg-blue-800 text-blue-300 cursor-not-allowed'
                        : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                    }
                  `}
                  aria-label="Set mode to auto ramp"
                  data-testid="mode-auto"
                >
                  {isAutoRamping ? 'RAMPING...' : 'AUTO RAMP'}
                </button>
              )}
            </div>
          </div>

          {/* Level Slider for CONST mode */}
          {selectedMode === 'const' && (
            <div className="mb-4">
              <p className="text-xs text-gray-500 mb-2">Level (CONST):</p>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={constLevel}
                  onChange={(e) => setConstLevel(Number(e.target.value))}
                  className="flex-1 h-3 bg-gray-700 rounded-lg appearance-none cursor-pointer
                    [&::-webkit-slider-thumb]:appearance-none
                    [&::-webkit-slider-thumb]:w-6
                    [&::-webkit-slider-thumb]:h-6
                    [&::-webkit-slider-thumb]:bg-orange-500
                    [&::-webkit-slider-thumb]:rounded-full
                    [&::-webkit-slider-thumb]:cursor-pointer"
                  data-testid="level-slider"
                />
                <span className="text-lg font-bold w-[60px] text-right">{constLevel}%</span>
              </div>
            </div>
          )}
        </div>

        {/* Hint text */}
        <p className="text-xs text-gray-500 text-center mb-4">
          (Tap backdrop or CANCEL button to close)
        </p>

        {/* Footer Buttons */}
        <div className="flex justify-end gap-3 border-t border-gray-700 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="min-w-[100px] h-[60px] px-6 bg-gray-700 hover:bg-gray-600
              rounded-lg font-bold transition-colors focus-ring btn-press"
            data-testid="popup-cancel-button"
          >
            CANCEL
          </button>
          <button
            type="button"
            onClick={handleOk}
            className="min-w-[100px] h-[60px] px-6 bg-orange-600 hover:bg-orange-700
              rounded-lg font-bold text-white transition-colors focus-ring btn-press"
            data-testid="popup-ok-button"
          >
            OK
          </button>
        </div>
      </div>
    </div>
  );
}
