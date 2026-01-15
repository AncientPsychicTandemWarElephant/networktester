// SOW-026: Types barrel export
// SOW-027: Extended with regression remediation types

export type {
  TetherStatus,
  LogEntry,
  ChannelState,
  ChannelDisplayState,
  // SOW-027 additions
  ChannelMode,
  FeedbackType,
  FeedbackEntry,
  AutoRampConfig,
  InterferenceTestSummary,
  BulkTcpConfigExtended,
  TrafficPattern,
  PortResultExtended,
  // SOW-035 additions
  LogDetails,
  ChannelLogData,
} from './shared';

export {
  TETHER_CONFIG,
  // SOW-027 additions
  DEFAULT_AUTO_RAMP_CONFIG,
  DEFAULT_BULK_TCP_CONFIG,
  // SOW-073: Log type constants for segment transition logging
  LOG_TYPES,
} from './shared';

// SOW-073: Re-export LogType type
export type { LogType } from './shared';

export type { TrafficProfile, TimelineEvent, ChannelConfig, TimelineAction, TestMethod } from './profiles';

// SOW-035: Plot metrics types
export type {
  PlotMode,
  ChannelMetricsSnapshot,
  MetricsDataPoint,
  ThroughputDataPoint,
  SegmentBoundary,
} from './plotMetrics';

export {
  toThroughputDataPoint,
  extractQualityMetrics,
  extractLatencyMetrics,
} from './plotMetrics';
