// SOW-018: Channel Config Popup with SOW-023 traffic type dropdown

import { useState, useEffect, useCallback } from 'react';
import type { ChannelConfig, TrafficType } from './types';
import { TRAFFIC_TYPE_OPTIONS, getTrafficTypeOption, getTrafficTypeShortLabel } from './types';

export interface ChannelConfigPopupProps {
  isOpen: boolean;
  channelConfigs: ChannelConfig[];
  onUpdateChannel: (channel: string, config: ChannelConfig) => void;
  onClose: () => void;
}

export function ChannelConfigPopup({
  isOpen,
  channelConfigs,
  onUpdateChannel,
  onClose,
}: ChannelConfigPopupProps) {
  // Local state for editing
  const [localConfigs, setLocalConfigs] = useState<ChannelConfig[]>(channelConfigs);
  const [selectedChannels, setSelectedChannels] = useState<Set<string>>(new Set());
  const [selectedTrafficType, setSelectedTrafficType] = useState<TrafficType>('bulk-tcp');

  // Sync local state when popup opens
  useEffect(() => {
    if (isOpen) {
      setLocalConfigs(channelConfigs);
      setSelectedChannels(new Set());
      setSelectedTrafficType('bulk-tcp');
    }
  }, [isOpen, channelConfigs]);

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

  // Apply traffic type to selected channels
  const applyToSelected = useCallback(() => {
    if (selectedChannels.size === 0) return;

    setLocalConfigs(prev => prev.map(config => {
      if (selectedChannels.has(config.channel)) {
        return { ...config, trafficType: selectedTrafficType };
      }
      return config;
    }));
    setSelectedChannels(new Set());
  }, [selectedChannels, selectedTrafficType]);

  // Save and close
  const handleOk = useCallback(() => {
    // Update all configs
    localConfigs.forEach(config => {
      onUpdateChannel(config.channel, config);
    });
    onClose();
  }, [localConfigs, onUpdateChannel, onClose]);

  // Get current traffic type option
  const currentOption = getTrafficTypeOption(selectedTrafficType);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="channel-config-title"
      data-testid="channel-config-popup"
    >
      <div className="bg-card border border-card-border rounded-xl p-6 max-w-2xl w-full mx-4">
        <h2
          id="channel-config-title"
          className="text-xl font-bold mb-6 text-center"
        >
          CHANNEL CONFIG
        </h2>

        {/* Channel Buttons */}
        <div className="flex justify-center gap-3 mb-6">
          {localConfigs.map((config, idx) => {
            const isSelected = selectedChannels.has(config.channel);
            const isActive = config.trafficType !== 'off';
            return (
              <button
                key={config.channel}
                type="button"
                onClick={() => toggleChannel(config.channel)}
                className={`w-[100px] h-[80px] rounded-lg flex flex-col items-center justify-center
                  border-2 transition-all focus-ring
                  ${isSelected
                    ? 'border-blue-500 bg-blue-500/20'
                    : isActive
                      ? 'border-green-500 bg-green-500/10'
                      : 'border-gray-600 bg-gray-800'
                  }
                  ${isSelected ? 'ring-2 ring-blue-400' : ''}
                `}
                aria-pressed={isSelected}
                aria-label={`${config.channel}: ${getTrafficTypeShortLabel(config.trafficType)}${isSelected ? ', selected' : ''}`}
                data-testid={`channel-btn-${idx + 1}`}
              >
                <span className="font-bold text-sm mb-1">{config.channel}</span>
                <span className={`text-xs ${isActive ? 'text-green-400' : 'text-gray-500'}`}>
                  {getTrafficTypeShortLabel(config.trafficType)}
                </span>
              </button>
            );
          })}
        </div>

        {/* Divider */}
        <div className="border-t border-gray-700 my-4" />

        {/* Apply to Selected Section */}
        <div className="mb-6">
          <p className="text-sm text-gray-400 mb-3">APPLY TO SELECTED:</p>

          {/* Traffic Type Dropdown */}
          <label className="block mb-2">
            <span className="text-sm text-gray-400 mb-1 block">Traffic Type:</span>
            <select
              value={selectedTrafficType}
              onChange={(e) => setSelectedTrafficType(e.target.value as TrafficType)}
              className="w-full h-[60px] px-4 bg-gray-800 border border-gray-600 rounded-lg
                text-white focus-ring text-base"
              data-testid="traffic-type-dropdown"
            >
              <optgroup label="Control">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'control').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
              <optgroup label="Bulk">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'bulk').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
              <optgroup label="Video">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'video').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
              <optgroup label="Lidar">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'lidar').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
              <optgroup label="RS485">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'rs485').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
              <optgroup label="Custom">
                {TRAFFIC_TYPE_OPTIONS.filter(o => o.category === 'custom').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </optgroup>
            </select>
          </label>

          {/* Preset Summary */}
          {currentOption && (
            <div
              className="bg-gray-800 rounded-lg p-3 text-sm"
              data-testid="preset-summary"
            >
              <div className="flex gap-2 text-gray-300">
                {currentOption.protocol && (
                  <span className="text-blue-400">{currentOption.protocol}</span>
                )}
                {currentOption.bandwidth && (
                  <span>• {currentOption.bandwidth}</span>
                )}
              </div>
              <p className="text-gray-500 mt-1">{currentOption.description}</p>
            </div>
          )}

          {/* Apply Button */}
          <button
            type="button"
            onClick={applyToSelected}
            disabled={selectedChannels.size === 0}
            className={`mt-4 w-full h-[60px] rounded-lg font-bold transition-all focus-ring
              ${selectedChannels.size === 0
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-blue-600 hover:bg-blue-700 text-white btn-press'
              }
            `}
          >
            APPLY TO {selectedChannels.size} CHANNEL{selectedChannels.size !== 1 ? 'S' : ''}
          </button>
        </div>

        {/* Footer Buttons */}
        <div className="flex justify-end gap-3 border-t border-gray-700 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="min-w-[100px] h-[60px] px-6 bg-gray-700 hover:bg-gray-600
              rounded-lg font-bold transition-colors focus-ring btn-press"
            data-testid="channel-popup-cancel"
          >
            CANCEL
          </button>
          <button
            type="button"
            onClick={handleOk}
            className="min-w-[100px] h-[60px] px-6 bg-green-600 hover:bg-green-700
              rounded-lg font-bold text-white transition-colors focus-ring btn-press"
            data-testid="channel-popup-ok"
          >
            OK
          </button>
        </div>
      </div>
    </div>
  );
}
