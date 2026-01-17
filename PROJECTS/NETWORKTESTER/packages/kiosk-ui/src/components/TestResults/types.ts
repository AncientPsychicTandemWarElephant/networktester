// SOW-020: Shared Results Page Types

// Channel activity data for visualization
export interface ChannelActivityData {
  channel: string;                     // "CH 1", "CH 2", etc.
  segments: ActivitySegment[];         // Time segments with levels
  summaryValue: string;                // "Max: 940 Mbps" or "Inactive"
}

export interface ActivitySegment {
  startTime: number;                   // Seconds from test start
  endTime: number;
  level: number;                       // 0-100 for interference, Mbps for load
  mode?: string;                       // "TCP", "UDP", "10s", "CONST", etc.
}

// Result event - unified for both test types
export interface ResultEvent {
  time: number;                        // Seconds from test start
  type: 'feedback' | 'plan_event' | 'config_change';
  icon: string;                        // '✓' | '⚠' | '✗' | '▶' | '▲' | '■' | '▼' | '○'
  label: string;                       // "ALL GOOD", "RAMP", etc.
  severity?: 'good' | 'warning' | 'critical' | 'info';
  context?: string;                    // "CH1: 80%", "CH1+2: TCP 500"
}

// Test summary
export interface TestSummary {
  duration: number;
  activeChannels: number;
  // Interference-specific
  feedbackCounts?: {
    good: number;
    warning: number;
    critical: number;
  };
  // SOW-027 § 3.9: Headroom analysis for interference tests
  maxLevelReached?: number;       // Highest interference level tested (0-100)
  firstWarningLevel?: number | null;  // % when first warning received
  firstCriticalLevel?: number | null; // % when first critical received
  headroomPercent?: number;       // Level before first issue (safe margin)
  // Load-specific
  planName?: string;
  avgThroughput?: number;
  peakThroughput?: number;
}

// Bidirectional analysis (optional - when agent data available)
export interface ChannelComparison {
  channel: string;                      // "CH 1", "CH 2", etc.
  trafficType: string;                  // "Bulk TCP", "Video", "Lidar"
  kioskSent: {
    packets: number;
    bytes: number;
  };
  agentReceived: {
    packets: number;
    bytes: number;
    jitter?: number;                    // ms, for video/lidar
  };
  verdict: {
    status: 'pass' | 'warn' | 'fail';
    lossPercent: number;
    message: string;                    // "PASS (network loss, agent OK)"
  };
}

// SOW-023: Import and re-export specialized metrics types from Results components
import type {
  VideoMetricsData as VideoMetrics,
  LidarMetricsData as LidarMetrics,
  Rs485MetricsData as Rs485Metrics,
} from '../Results';
import type { DiagnosticVerdict as DiagVerdict } from '../../types/profiles';

export type VideoMetricsData = VideoMetrics;
export type LidarMetricsData = LidarMetrics;
export type Rs485MetricsData = Rs485Metrics;
export type DiagnosticVerdict = DiagVerdict;

// Test results data passed via navigation state
export interface TestResultsState {
  testType: 'interference' | 'load';
  duration: number;                    // Total seconds
  channelActivity: ChannelActivityData[];
  events: ResultEvent[];
  summary: TestSummary;
  bidirectionalData?: ChannelComparison[];  // Optional - from SOW-023 agent collection
  // SOW-023: Specialized metrics
  videoMetrics?: VideoMetricsData[];
  lidarMetrics?: LidarMetricsData[];
  rs485Metrics?: Rs485MetricsData[];
  diagnosticVerdicts?: DiagnosticVerdict[];
}

// Time axis tick interval based on duration
export function getTickInterval(duration: number): { interval: number; formatFn: (s: number) => string } {
  if (duration < 120) {
    // < 2 min: 15 second intervals
    return { interval: 15, formatFn: formatMMSS };
  } else if (duration < 600) {
    // 2-10 min: 1 minute intervals
    return { interval: 60, formatFn: formatMMSS };
  } else if (duration < 1800) {
    // 10-30 min: 5 minute intervals
    return { interval: 300, formatFn: formatMMSS };
  } else {
    // > 30 min: 10 minute intervals
    return { interval: 600, formatFn: formatMMSS };
  }
}

// Format seconds as M:SS
// SOW-077 REQ-10: Added defensive check for NaN values
export function formatMMSS(seconds: number): string {
  if (typeof seconds !== 'number' || isNaN(seconds)) {
    return '—:——';
  }
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// Event icon colors
export const SEVERITY_COLORS: Record<string, string> = {
  good: 'text-green-400',
  warning: 'text-yellow-400',
  critical: 'text-red-400',
  info: 'text-blue-400',
};

// Get time ticks for the axis
export function getTimeTicks(duration: number): number[] {
  const { interval } = getTickInterval(duration);
  const ticks: number[] = [];
  for (let t = 0; t <= duration; t += interval) {
    ticks.push(t);
  }
  return ticks;
}

// SOW-082: Video plot metrics (frame timing for sparkline)
// Note: Different from VideoMetricsData which is per-test summary
export interface VideoPlotMetrics {
  frameCount: number;
  frameTimings: number[];      // Inter-frame intervals in ms (for sparkline)
  avgJitterMs: number;
  maxJitterMs: number;
  droppedFrames: number;
  targetIntervalMs: number;    // 33.3 for 30fps, 16.7 for 60fps
}

// SOW-082: Lidar plot metrics (scan timing for sparkline)
// Note: Different from LidarMetricsData which is per-test summary
export interface LidarPlotMetrics {
  scanCount: number;
  expectedScans: number;
  scanTimings: number[];       // Interval between scan completions (for sparkline)
  avgIntervalMs: number;
  packetsReceived: number;
  packetsExpected: number;
  packetsLost: number;
  lossPercent: number;
}

// SOW-082: RS485 plot metrics (RTT timeline for sparkline)
// Note: Different from Rs485MetricsData which is per-test summary
export interface Rs485PlotMetrics {
  commandCount: number;
  successCount: number;
  failCount: number;
  rttValues: number[];         // RTT for each command in ms (for sparkline)
  medianRttMs: number;
  p95RttMs: number;
  maxRttMs: number;
  avgRttMs: number;
}

// SOW-082: Union type for segment plot data
export type SegmentPlotData =
  | { type: 'video'; metrics: VideoPlotMetrics }
  | { type: 'lidar'; metrics: LidarPlotMetrics }
  | { type: 'rs485'; metrics: Rs485PlotMetrics }
  | { type: 'bulk'; metrics: null };
