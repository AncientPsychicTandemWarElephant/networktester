// SOW-019: Interference Test Redesign - Types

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

// Feedback types (SOW-019 simplified from original)
export type FeedbackType = 'all_good' | 'video_choppy' | 'ctrl_lag' | 'lost_conn';

export type FeedbackSeverity = 'info' | 'warning' | 'critical';

// Log entry with optional feedback icon
export interface LogEntry {
  timestamp: string;              // HH:MM:SS format for display
  message: string;
  icon?: '✓' | '⚠' | '✗';        // Optional icon for feedback entries
  level?: 'info' | 'success' | 'warning' | 'error';
}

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

// Feedback button configuration
export const FEEDBACK_BUTTONS: Array<{
  type: FeedbackType;
  label: string;
  icon: '✓' | '⚠' | '✗';
  color: string;
  severity: FeedbackSeverity;
}> = [
  { type: 'all_good', label: 'ALL GOOD', icon: '✓', color: 'green', severity: 'info' },
  { type: 'video_choppy', label: 'VIDEO CHOPPY', icon: '⚠', color: 'yellow', severity: 'warning' },
  { type: 'ctrl_lag', label: 'CTRL LAG', icon: '⚠', color: 'yellow', severity: 'warning' },
  { type: 'lost_conn', label: 'LOST CONN', icon: '✗', color: 'red', severity: 'critical' },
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

// Channels constant
export const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'];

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
