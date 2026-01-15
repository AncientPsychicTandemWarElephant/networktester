// SOW-031: Load Test Constants
// SOW-035: Added plot modes and rich log types

import type { ChannelConfig } from '../ProductionTest/types';

// Channel colors for throughput plot
export const CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3B82F6', // blue-500
  'CH 2': '#10B981', // emerald-500
  'CH 3': '#F59E0B', // amber-500
  'CH 4': '#EF4444', // red-500
  'CH 5': '#8B5CF6', // violet-500
};

// Y-axis scale steps for fixed mode
export const THROUGHPUT_Y_STEPS = [100, 250, 500, 750, 1000, 1500, 2000] as const;

// Default Y-axis maximum
export const DEFAULT_THROUGHPUT_Y_MAX = 1000;

// Default time window in seconds
export const THROUGHPUT_WINDOW_SIZE = 60;

// Plot dimensions
export const THROUGHPUT_PLOT_HEIGHT = 280;
export const THROUGHPUT_PLOT_PADDING = { top: 15, right: 45, bottom: 25, left: 45 };

// SOW-035: Plot Mode Types
export type PlotMode = 'throughput' | 'quality' | 'latency' | 'combined';

/**
 * SOW-035: Auto-select plot mode based on traffic types
 * Mode is determined automatically - no user selection
 */
export function getPlotMode(channelConfigs: ChannelConfig[]): PlotMode {
  const activeTypes = channelConfigs
    .filter(c => c.trafficType !== 'off')
    .map(c => c.trafficType);

  if (activeTypes.length === 0) {
    return 'throughput';
  }

  const categories = {
    bulk: activeTypes.filter(t => t.startsWith('bulk-')).length,
    video: activeTypes.filter(t => t.startsWith('video-')).length,
    lidar: activeTypes.filter(t => t.startsWith('lidar-')).length,
    rs485: activeTypes.filter(t => t.startsWith('rs485-')).length,
  };

  // Pure RS485 test → Latency mode
  if (categories.rs485 > 0 && categories.bulk === 0 && categories.video === 0 && categories.lidar === 0) {
    return 'latency';
  }

  // Pure bulk test → Throughput mode
  if (categories.bulk > 0 && categories.video === 0 && categories.lidar === 0 && categories.rs485 === 0) {
    return 'throughput';
  }

  // Pure video/lidar test → Quality mode
  if ((categories.video > 0 || categories.lidar > 0) && categories.bulk === 0 && categories.rs485 === 0) {
    return 'quality';
  }

  // Mixed → Combined mode with dual Y-axis
  return 'combined';
}

/**
 * SOW-035: Get human-readable plot mode label
 */
export function getPlotModeLabel(mode: PlotMode): string {
  switch (mode) {
    case 'throughput':
      return 'THROUGHPUT';
    case 'quality':
      return 'QUALITY';
    case 'latency':
      return 'LATENCY';
    case 'combined':
      return 'COMBINED';
    default:
      return 'THROUGHPUT';
  }
}

// SOW-069: Event Status Colors (for running test mode)
// Status colors replace load-level colors during test execution
export const EVENT_STATUS_COLORS = {
  pending: { bg: '#6b7280', border: '#4b5563' },   // Gray
  active: { bg: '#3b82f6', border: '#2563eb' },    // Blue
  completed: { bg: '#22c55e', border: '#16a34a' }, // Green
  failed: { bg: '#ef4444', border: '#dc2626' },    // Red
} as const;

export type EventStatus = keyof typeof EVENT_STATUS_COLORS;

// SOW-069: Gesture detection thresholds
export const TAP_THRESHOLD_PX = 5;
export const TAP_THRESHOLD_MS = 300;

// SOW-069: Scroll thresholds for event count
export const SCROLL_THRESHOLD_COMPRESS = 10;  // Events > 10 && <= 20: compress spacing
export const SCROLL_THRESHOLD_SCROLL = 20;    // Events > 20: enable horizontal scroll

// SOW-035: Rich Log Entry Types
export type RichLogLevel = 'info' | 'success' | 'warning' | 'error' | 'event' | 'summary';

export interface RichLogStyle {
  icon: string;
  bgColor: string;
  borderColor: string;
  textColor: string;
}

export const LOG_STYLES: Record<RichLogLevel, RichLogStyle> = {
  info: {
    icon: 'ℹ',
    bgColor: 'bg-gray-800',
    borderColor: 'border-gray-600',
    textColor: 'text-gray-300',
  },
  success: {
    icon: '✓',
    bgColor: 'bg-green-900/30',
    borderColor: 'border-green-600',
    textColor: 'text-green-400',
  },
  warning: {
    icon: '⚠',
    bgColor: 'bg-yellow-900/30',
    borderColor: 'border-yellow-600',
    textColor: 'text-yellow-400',
  },
  error: {
    icon: '✕',
    bgColor: 'bg-red-900/30',
    borderColor: 'border-red-600',
    textColor: 'text-red-400',
  },
  event: {
    icon: '▶',
    bgColor: 'bg-blue-900/30',
    borderColor: 'border-blue-600',
    textColor: 'text-blue-400',
  },
  summary: {
    icon: '═',
    bgColor: 'bg-purple-900/30',
    borderColor: 'border-purple-600',
    textColor: 'text-purple-300',
  },
};
