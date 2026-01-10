// SOW-029: Test Page Unification - Preset Quick-Load Buttons
// Updated: Better presets with progressive event sequences

import { memo } from 'react';
import type { TestPresetConfig, TimelineEvent } from './types';

// Re-export for convenience
export type TestPreset = TestPresetConfig;

// Built-in test presets with progressive event sequences
export const TEST_PRESETS: TestPreset[] = [
  {
    id: 'preset-quick',
    name: 'Quick Test',
    icon: '\u26A1', // ⚡
    duration: 300, // 5 minutes
    channels: [
      { channel: 'CH 1', trafficType: 'video-4k30' },
      { channel: 'CH 2', trafficType: 'video-1080p60' },
      { channel: 'CH 3', trafficType: 'bulk-tcp' },
      { channel: 'CH 4', trafficType: 'bulk-tcp' },
    ],
    events: [
      {
        time: 0,
        name: 'Warm Up',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-1080p30' },
          { channel: 'CH 2', trafficType: 'off' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 60,
        name: 'Add Video',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k30' },
          { channel: 'CH 2', trafficType: 'video-1080p60' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 120,
        name: 'Full Load',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k30' },
          { channel: 'CH 2', trafficType: 'video-1080p60' },
          { channel: 'CH 3', trafficType: 'bulk-tcp' },
          { channel: 'CH 4', trafficType: 'bulk-tcp' },
        ],
      },
    ] as TimelineEvent[],
  },
  {
    id: 'preset-video',
    name: 'Video Stress',
    icon: '\uD83C\uDFAC', // 🎬
    duration: 600, // 10 minutes
    channels: [
      { channel: 'CH 1', trafficType: 'video-4k60' },
      { channel: 'CH 2', trafficType: 'video-4k30' },
      { channel: 'CH 3', trafficType: 'video-1080p60' },
      { channel: 'CH 4', trafficType: 'video-1080p30' },
    ],
    events: [
      {
        time: 0,
        name: 'HD Baseline',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-1080p30' },
          { channel: 'CH 2', trafficType: 'video-1080p30' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 120,
        name: 'Add 4K',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k30' },
          { channel: 'CH 2', trafficType: 'video-1080p60' },
          { channel: 'CH 3', trafficType: 'video-1080p30' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 240,
        name: 'Peak Stress',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k60' },
          { channel: 'CH 2', trafficType: 'video-4k30' },
          { channel: 'CH 3', trafficType: 'video-1080p60' },
          { channel: 'CH 4', trafficType: 'video-1080p30' },
        ],
      },
      {
        time: 420,
        name: 'Cool Down',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-1080p60' },
          { channel: 'CH 2', trafficType: 'video-1080p30' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
    ] as TimelineEvent[],
  },
  {
    id: 'preset-long',
    name: 'Endurance',
    icon: '\uD83D\uDD01', // 🔁
    duration: 3600, // 60 minutes
    channels: [
      { channel: 'CH 1', trafficType: 'bulk-tcp' },
      { channel: 'CH 2', trafficType: 'video-4k30' },
      { channel: 'CH 3', trafficType: 'video-1080p60' },
      { channel: 'CH 4', trafficType: 'lidar-vlp32' },
    ],
    events: [
      {
        time: 0,
        name: 'Light Load',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-1080p30' },
          { channel: 'CH 2', trafficType: 'off' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 600,
        name: 'Medium Load',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k30' },
          { channel: 'CH 2', trafficType: 'video-1080p60' },
          { channel: 'CH 3', trafficType: 'off' },
          { channel: 'CH 4', trafficType: 'off' },
        ],
      },
      {
        time: 1200,
        name: 'Full Load',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'bulk-tcp' },
          { channel: 'CH 2', trafficType: 'video-4k30' },
          { channel: 'CH 3', trafficType: 'video-1080p60' },
          { channel: 'CH 4', trafficType: 'bulk-tcp' },
        ],
      },
      {
        time: 2400,
        name: 'Mixed Traffic',
        channelConfigs: [
          { channel: 'CH 1', trafficType: 'video-4k60' },
          { channel: 'CH 2', trafficType: 'lidar-vlp32' },
          { channel: 'CH 3', trafficType: 'bulk-tcp' },
          { channel: 'CH 4', trafficType: 'video-1080p30' },
        ],
      },
    ] as TimelineEvent[],
  },
];

export interface PresetButtonsProps {
  onSelectPreset: (preset: TestPreset) => void;
  disabled?: boolean;
}

export const PresetButtons = memo(function PresetButtons({
  onSelectPreset,
  disabled = false,
}: PresetButtonsProps) {
  return (
    <div className="flex gap-2" data-testid="preset-buttons">
      {TEST_PRESETS.map((preset) => (
        <button
          key={preset.id}
          type="button"
          onClick={() => onSelectPreset(preset)}
          disabled={disabled}
          className={`w-[50px] h-[50px] rounded-xl text-xl transition-all focus-ring btn-press
            flex items-center justify-center
            ${disabled
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-700 hover:bg-gray-600 text-white hover:scale-105'
            }
          `}
          aria-label={`Load ${preset.name} preset`}
          title={`${preset.name} (${Math.floor(preset.duration / 60)} min)`}
          data-testid={`preset-button-${preset.id}`}
        >
          {preset.icon}
        </button>
      ))}
    </div>
  );
});
