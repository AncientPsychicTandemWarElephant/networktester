// SOW-022: Network Scan Watch Mode Types
// SOW-030: Network Scan Page Optimization - Extended Types

// SOW-030: Scan mode types
export type ScanMode = 'known' | 'wide';
export type PingRate = 500 | 1000 | 2000 | 5000;
export type WindowSize = 30 | 60 | 120 | 300;

export interface YAxisState {
  mode: 'auto' | 'fixed';
  fixedMax: number; // Current fixed value in ms
}

export interface ScanModeState {
  mode: ScanMode;
  rangeStart: string; // IPv4 format: "10.42.0.1"
  rangeEnd: string; // IPv4 format: "10.42.0.255"
}

export const Y_SCALE_STEPS = [10, 25, 50, 100, 200, 500, 1000] as const;

export const PING_RATE_OPTIONS: { label: string; value: PingRate }[] = [
  { label: '0.5s', value: 500 },
  { label: '1s', value: 1000 },
  { label: '2s', value: 2000 },
  { label: '5s', value: 5000 },
];

export const WINDOW_SIZE_OPTIONS: { label: string; value: WindowSize }[] = [
  { label: '30s', value: 30 },
  { label: '1m', value: 60 },
  { label: '2m', value: 120 },
  { label: '5m', value: 300 },
];

export interface PingDataPoint {
  timestamp: number;              // Unix ms
  latencyMs: number | null;       // null = packet lost
}

export interface PingStats {
  current: number | null;
  average: number;
  min: number;
  max: number;
  lossPercent: number;
  hasWarning: boolean;
}

export interface WatchedDevice {
  id: string;
  name: string;
  ip: string;
  color: string;
  pingHistory: PingDataPoint[];
  stats: PingStats;
}

// Line colors for up to 10 devices
export const WATCH_COLORS = [
  '#3B82F6', // blue-500
  '#22C55E', // green-500
  '#EAB308', // yellow-500
  '#A855F7', // purple-500
  '#06B6D4', // cyan-500
  '#F97316', // orange-500
  '#EC4899', // pink-500
  '#84CC16', // lime-500
  '#6366F1', // indigo-500
  '#EF4444', // red-500
];

// Warning thresholds
export const WARNING_LATENCY_MS = 50;
export const WARNING_LOSS_PERCENT = 5;
export const SPIKE_MULTIPLIER = 3;

// Calculate stats from ping history
export function calculateStats(history: PingDataPoint[]): PingStats {
  if (history.length === 0) {
    return { current: null, average: 0, min: 0, max: 0, lossPercent: 0, hasWarning: false };
  }

  const validPings = history.filter((p) => p.latencyMs !== null).map((p) => p.latencyMs!);
  const lostCount = history.filter((p) => p.latencyMs === null).length;
  const current = history[history.length - 1]?.latencyMs ?? null;

  if (validPings.length === 0) {
    return {
      current,
      average: 0,
      min: 0,
      max: 0,
      lossPercent: 100,
      hasWarning: true,
    };
  }

  const average = validPings.reduce((a, b) => a + b, 0) / validPings.length;
  const min = Math.min(...validPings);
  const max = Math.max(...validPings);
  const lossPercent = (lostCount / history.length) * 100;

  const hasWarning =
    max > WARNING_LATENCY_MS ||
    lossPercent > WARNING_LOSS_PERCENT ||
    (current !== null && current > average * SPIKE_MULTIPLIER);

  return { current, average, min, max, lossPercent, hasWarning };
}
