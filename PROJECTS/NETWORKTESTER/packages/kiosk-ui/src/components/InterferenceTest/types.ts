// SOW-019: Interference Test Redesign - Types
// SOW-026: Using shared CHANNELS constant and LogEntry type

// Re-export shared types
export { CHANNELS } from '../../constants/channels';
export type { LogEntry } from '../../types/shared';

import { CHANNELS } from '../../constants/channels';

// Channel modes for interference injection
export type ChannelMode = '10s' | '20s' | '30s' | 'const' | 'loop' | 'burst' | 'idle';

// Legacy snap points for slider (used by InterferenceSlider)
export const SNAP_POINTS = [0, 25, 50, 75, 100];
export const SNAP_THRESHOLD = 5;

// Channel state
export interface ChannelState {
  channel: string;                // "CH 1", "CH 2", etc.
  mode: ChannelMode;
  level: number;                  // 0-100
  isSelected?: boolean;
}

// Feedback types - SOW-027: Restored all 7 from SOW-009
export type FeedbackType =
  | 'all_good'
  | 'video_choppy'
  | 'video_frozen'     // SOW-027: Restored
  | 'ctrl_lag'
  | 'ctrl_lost'        // SOW-027: Restored
  | 'lost_conn'
  | 'audio_issues';    // SOW-027: Restored

export type FeedbackSeverity = 'info' | 'warning' | 'critical';

// Feedback entry
export interface FeedbackEntry {
  type: FeedbackType;
  severity: FeedbackSeverity;
  levelAtTime: number;
  timestamp: string;
}

// Test event for history (feedback uses legacy type for customText support)
export interface TestEvent {
  timestamp: string;
  type: 'level_change' | 'feedback' | 'start' | 'stop' | 'mode_change';
  channel?: string;
  level?: number;
  mode?: ChannelMode;
  feedback?: {
    type: FeedbackType | 'custom';
    severity: FeedbackSeverity;
    levelAtTime: number;
    customText?: string;
  };
}

// Feedback button configuration - SOW-027: Restored all 7 from SOW-009
export const FEEDBACK_BUTTONS: Array<{
  type: FeedbackType;
  label: string;
  icon: '✓' | '⚠' | '✗';
  color: string;
  severity: FeedbackSeverity;
}> = [
  { type: 'all_good', label: 'ALL GOOD', icon: '✓', color: 'green', severity: 'info' },
  { type: 'video_choppy', label: 'VIDEO CHOPPY', icon: '⚠', color: 'yellow', severity: 'warning' },
  { type: 'video_frozen', label: 'VIDEO FROZEN', icon: '✗', color: 'red', severity: 'critical' },
  { type: 'ctrl_lag', label: 'CTRL LAG', icon: '⚠', color: 'yellow', severity: 'warning' },
  { type: 'ctrl_lost', label: 'CTRL LOST', icon: '✗', color: 'red', severity: 'critical' },
  { type: 'lost_conn', label: 'LOST CONN', icon: '✗', color: 'red', severity: 'critical' },
  { type: 'audio_issues', label: 'AUDIO ISSUES', icon: '⚠', color: 'yellow', severity: 'warning' },
];

// Mode configuration for display
export const MODE_LABELS: Record<ChannelMode, { label: string; icon?: string }> = {
  '10s': { label: '10s', icon: '▲' },
  '20s': { label: '20s', icon: '▲' },
  '30s': { label: '30s', icon: '▲' },
  'const': { label: 'CONST' },
  'loop': { label: 'LOOP', icon: '↻' },
  'burst': { label: 'BURST', icon: '⚡' },
  'idle': { label: 'idle' },
};

// Create initial channel states
export function createInitialChannels(): ChannelState[] {
  return CHANNELS.map(ch => ({
    channel: ch,
    mode: 'idle',
    level: 0,
    isSelected: false,
  }));
}

// Mode buttons for popup
export const MODE_BUTTONS: Array<{ mode: ChannelMode | 'stop'; label: string }> = [
  { mode: '10s', label: '10s RAMP' },
  { mode: '20s', label: '20s RAMP' },
  { mode: '30s', label: '30s RAMP' },
  { mode: 'const', label: 'CONST' },
  { mode: 'loop', label: 'LOOP' },
  { mode: 'burst', label: 'BURST' },
  { mode: 'stop', label: 'STOP' },
];

// Get mode display string
export function getModeDisplay(mode: ChannelMode): string {
  const config = MODE_LABELS[mode];
  return config.icon ? `${config.label} ${config.icon}` : config.label;
}

// Legacy exports for backward compatibility
export type { FeedbackType as FeedbackTypeLegacy };
export const FEEDBACK_OPTIONS = FEEDBACK_BUTTONS.map(b => ({
  type: b.type,
  label: b.label,
  icon: b.icon,
  severity: b.severity,
  color: b.color,
}));

// Legacy FeedbackType with 'custom' option (used by useInterferenceTest and TestLog)
export type FeedbackTypeLegacyWithCustom = FeedbackType | 'custom';

// Legacy FeedbackEntry with customText (used by useInterferenceTest)
export interface FeedbackEntryLegacy {
  type: FeedbackTypeLegacyWithCustom;
  severity: FeedbackSeverity;
  levelAtTime: number;
  timestamp: string;
  customText?: string;
}

// Legacy InterferenceTestConfig (used by useInterferenceTest and ConfigScreen)
export interface InterferenceTestConfig {
  trafficType: string;
  linkSpeedMbps: number;
  autoRamp: {
    startPercent: number;
    stepPercent: number;
    intervalSeconds: number;
    endPercent: number;
    pauseForFeedback: boolean;
  };
  stopOnCritical: boolean;
  confirmBeforeStart: boolean;
  customFeedbackOptions: string[];
}

// Default configuration
export const DEFAULT_CONFIG: InterferenceTestConfig = {
  trafficType: 'bulk-tcp',
  linkSpeedMbps: 1000,
  autoRamp: {
    startPercent: 0,
    stepPercent: 5,
    intervalSeconds: 3,
    endPercent: 100,
    pauseForFeedback: false,
  },
  stopOnCritical: true,
  confirmBeforeStart: true,
  customFeedbackOptions: [],
};

// Legacy InterferenceTestResult (used by useInterferenceTest)
export interface InterferenceTestResult {
  config: InterferenceTestConfig;
  startTime: string;
  endTime: string;
  events: TestEvent[];
  summary: {
    maxLevelReached: number;
    firstWarningLevel: number | null;
    firstCriticalLevel: number | null;
    headroomPercent: number | null;
  };
}

// SOW-075: Extended feedback entry with throughput correlation
export interface InterferenceFeedbackEntry extends FeedbackEntry {
  id: string;                    // UUID for keying
  elapsedSeconds: number;        // Seconds from test start
  throughputAtTime?: number;     // Total Mbps when feedback logged (optional)
}

// SOW-075: System under test definition
export interface SystemUnderTest {
  id: string;
  label: string;
  ip: string;
  protocol: string;
}

// SOW-075: Interference test state for page
export interface InterferenceTestPageState {
  feedback: InterferenceFeedbackEntry[];
  systemUnderTest: SystemUnderTest | null;
}

// SOW-075: Feedback summary for results
export interface FeedbackSummary {
  total: number;
  byType: Record<FeedbackType, {
    count: number;
    avgThroughput: number;
    maxThroughput: number;
    minThroughput: number;
  }>;
}
