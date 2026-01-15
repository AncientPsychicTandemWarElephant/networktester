// SOW-026: Shared types used across all test pages
// SOW-027: Extended with consolidated types from regression remediation

/**
 * Tether connection status
 * SOW-027: Standardized to use 'active' not 'testing'
 */
export type TetherStatus = 'connected' | 'disconnected' | 'active';

/**
 * Tether display configuration per status
 */
export const TETHER_CONFIG: Record<TetherStatus, { color: string; icon: string; label: string }> = {
  connected: { color: 'text-green-500', icon: '●', label: 'CONNECTED' },
  disconnected: { color: 'text-red-500', icon: '○', label: 'DISCONNECTED' },
  active: { color: 'text-orange-500', icon: '▶', label: 'ACTIVE' },
};

/**
 * Log entry for activity logs (used by LiveLog component)
 * SOW-027: Consolidated icon type for all test pages
 * SOW-035: Extended with 'event' and 'summary' levels for rich logging
 */
export interface LogEntry {
  timestamp: string;
  message: string;
  icon?: '✓' | '⚠' | '✗' | '▶' | '═' | 'ℹ';  // Extended icon set
  level?: 'info' | 'success' | 'warning' | 'error' | 'event' | 'summary';
  // SOW-035: Optional rich log details
  details?: LogDetails;
}

/**
 * SOW-035: Rich log details for structured display
 * SOW-042: Extended with deferred analysis metadata
 */
export interface LogDetails {
  // For interval/segment results
  channels?: ChannelLogData[];
  aggregate?: { throughputMbps: number; efficiency?: number };
  // For events
  eventName?: string;
  configChanges?: Array<{ channel: string; from: string; to: string }>;
  // For warnings
  threshold?: { metric: string; value: number; limit: number };
  // SOW-042: Deferred analysis metadata
  deferredAnalysis?: {
    type: 'storage' | 'analysis' | 'buffering';
    values?: Record<string, number | string>;
  };
}

/**
 * SOW-035: Channel-specific log data
 */
export interface ChannelLogData {
  channel: string;
  trafficType: string;
  throughputMbps: number;
  jitterMs?: number;
  lossPercent?: number;
  rttMs?: number;
  status: 'ok' | 'warning' | 'error';
}

/**
 * Basic channel state (selected or not)
 */
export interface ChannelState {
  channel: string;
  isSelected: boolean;
}

/**
 * Channel display state for DiagramPanel
 * SOW-027: Extended with mode and level for interference test visualization
 */
export interface ChannelDisplayState {
  channel: string;
  isActive: boolean;
  indicator?: string;
  mode?: ChannelMode;     // SOW-027: For interference test mode display
  level?: number;         // SOW-027: 0-100 for interference level display
}

/**
 * SOW-027: Channel mode for interference test
 */
export type ChannelMode =
  | 'idle'
  | '10s' | '20s' | '30s'  // Ramp durations
  | 'const'
  | 'loop'
  | 'burst';

/**
 * SOW-027: Feedback types for interference test
 * Restored from SOW-009 (original had 7 types)
 */
export type FeedbackType =
  | 'all_good'
  | 'video_choppy'
  | 'video_frozen'     // Restored from SOW-009
  | 'ctrl_lag'
  | 'ctrl_lost'        // Restored from SOW-009
  | 'lost_conn'
  | 'audio_issues'     // Restored from SOW-009
  | 'custom';

/**
 * SOW-027: Feedback entry with severity
 */
export interface FeedbackEntry {
  type: FeedbackType;
  timestamp: string;
  elapsedSeconds: number;
  level: number;        // Current interference level when feedback given
  severity: 'info' | 'warning' | 'critical';
}

/**
 * SOW-027: Auto ramp configuration (restored from SOW-009)
 */
export interface AutoRampConfig {
  startPercent: number;      // Default: 0
  endPercent: number;        // Default: 100
  stepPercent: number;       // Default: 10
  intervalSeconds: number;   // Default: 30
  stopOnCritical: boolean;   // Default: true
  pauseForFeedback: boolean; // Default: false
}

/**
 * SOW-027: Default auto ramp config
 */
export const DEFAULT_AUTO_RAMP_CONFIG: AutoRampConfig = {
  startPercent: 0,
  endPercent: 100,
  stepPercent: 10,
  intervalSeconds: 30,
  stopOnCritical: true,
  pauseForFeedback: false,
};

/**
 * SOW-027: Interference test summary with headroom calculation
 */
export interface InterferenceTestSummary {
  duration: number;
  activeChannels: number;
  maxLevelReached: number;
  firstWarningLevel: number | null;
  firstCriticalLevel: number | null;
  headroomPercent: number;  // Level before first warning (or maxLevel if no warnings)
  feedbackCounts: {
    good: number;
    warning: number;
    critical: number;
  };
}

/**
 * SOW-027: Bulk TCP config with parallel streams and bandwidth options
 */
export interface BulkTcpConfigExtended {
  threshold: number;          // Pass/fail threshold in Mbps
  bandwidthMode: 'maximum' | 'fixed' | 'percentage';
  fixedMbps?: number;         // For fixed mode
  percentage?: number;        // For percentage mode (1-100)
  parallelStreams: number;    // 1-8, default 1
  bidirectional: boolean;     // Simultaneous upload+download
}

/**
 * SOW-027: Default bulk TCP config
 */
export const DEFAULT_BULK_TCP_CONFIG: BulkTcpConfigExtended = {
  threshold: 900,
  bandwidthMode: 'maximum',
  parallelStreams: 1,
  bidirectional: false,
};

/**
 * SOW-027: Traffic pattern for load test
 */
export type TrafficPattern = 'constant' | 'ramp' | 'burst';

/**
 * SOW-073 REQ-8: Log type constants for segment transition logging
 */
export const LOG_TYPES = {
  SEGMENT_ENDING: 'segment_ending',
  SEGMENT_COMPLETE: 'segment_complete',
  SEGMENT_STARTED: 'segment_started',
  METRICS: 'metrics',
  WARNING: 'warning',
  ERROR: 'error',
} as const;

export type LogType = typeof LOG_TYPES[keyof typeof LOG_TYPES];

/**
 * SOW-027: Production test port result with link info
 */
export interface PortResultExtended {
  port: string;               // 'TETHER' | 'CH 1' | 'CH 2' | etc.
  linkStatus: 'up' | 'down' | 'unknown';
  negotiatedSpeedMbps: number | null;  // 1000, 100, or null
  throughputMbps: number | null;
  status: 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';
  failReason?: 'link_down' | 'wrong_speed' | 'low_throughput';
}
