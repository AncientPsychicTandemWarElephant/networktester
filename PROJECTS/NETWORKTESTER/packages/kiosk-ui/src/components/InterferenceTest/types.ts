export type FeedbackType =
  | 'all_good'
  | 'video_choppy'
  | 'video_frozen'
  | 'control_lag'
  | 'control_lost'
  | 'connection_lost'
  | 'audio_issues'
  | 'custom';

export type FeedbackSeverity = 'info' | 'warning' | 'critical';

export interface FeedbackEntry {
  type: FeedbackType;
  severity: FeedbackSeverity;
  customText?: string;
  levelAtTime: number;
}

export interface TestEvent {
  timestamp: string;
  type: 'level_change' | 'feedback' | 'start' | 'stop';
  level?: number;
  feedback?: FeedbackEntry;
}

export interface AutoRampConfig {
  startPercent: number;
  endPercent: number;
  stepPercent: number;
  intervalSeconds: number;
  stopOnCritical: boolean;
  pauseForFeedback: boolean;
}

export interface InterferenceTestConfig {
  linkSpeedMbps: number;
  trafficType: 'tcp' | 'udp';
  autoRamp: AutoRampConfig;
  stopOnCritical: boolean;
  confirmBeforeStart: boolean;
  customFeedbackOptions: string[];
}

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

export const DEFAULT_CONFIG: InterferenceTestConfig = {
  linkSpeedMbps: 1000,
  trafficType: 'udp',
  autoRamp: {
    startPercent: 0,
    endPercent: 100,
    stepPercent: 10,
    intervalSeconds: 30,
    stopOnCritical: true,
    pauseForFeedback: false,
  },
  stopOnCritical: true,
  confirmBeforeStart: true,
  customFeedbackOptions: [],
};

export const FEEDBACK_OPTIONS: Array<{
  type: FeedbackType;
  label: string;
  icon: string;
  severity: FeedbackSeverity;
  color: string;
}> = [
  { type: 'all_good', label: 'ALL GOOD', icon: '✓', severity: 'info', color: 'green' },
  { type: 'video_choppy', label: 'VIDEO CHOPPY', icon: '⚠', severity: 'warning', color: 'yellow' },
  { type: 'control_lag', label: 'CONTROL LAG', icon: '⚠', severity: 'warning', color: 'yellow' },
  { type: 'connection_lost', label: 'LOST CONNECTION', icon: '✗', severity: 'critical', color: 'red' },
];

export const SNAP_POINTS = [0, 10, 25, 50, 75, 100];
export const SNAP_THRESHOLD = 3;
