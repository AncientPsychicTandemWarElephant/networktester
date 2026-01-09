// SOW-022: Network Scan Watch Mode Types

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
