// SOW-018: Load Test Redesign - Types
// SOW-026: Using shared CHANNELS constant

// Re-export shared types from ProductionTest
// SOW-027: Added TrafficPattern
export type {
  TrafficType,
  TrafficPattern,
  ChannelConfig,
  LogEntry,
} from '../ProductionTest/types';

// SOW-026: Re-export shared CHANNELS constant
export { CHANNELS } from '../../constants/channels';

// Import for use in this file
import type { TrafficType, ChannelConfig } from '../ProductionTest/types';
import { CHANNELS } from '../../constants/channels';

// Test state machine
export type LoadTestState = 'idle' | 'running' | 'paused' | 'completed';

// Timeline event for stress test planning
export interface TimelineEvent {
  time: number;                   // Seconds from start
  name: string;                   // Event label
  channelConfigs: ChannelConfig[];
  // SOW-073: When traffic actually started (seconds from test start)
  actualStartTime?: number;
  // SOW-041: Deferred analysis metadata (optional)
  requiresAnalysis?: boolean;     // True if event has video requiring deferred analysis
  estimatedAnalysisTime?: number; // Seconds - estimated analysis time
  isAutoSplitPart?: boolean;      // True if this is part of an auto-split event
  autoSplitInfo?: {
    partNumber: number;
    totalParts: number;
    originalEventName: string;
  };
}

// SOW-041: Video load calculation for deferred analysis
const VIDEO_DECODE_LOAD: Record<string, number> = {
  'video-hd': 1.0,
  'video-4k30': 2.2,
  'video-4k60': 4.5,
  'video-1080p30': 0.5,  // Lower resolution = lower load
  'video-1080p60': 0.7,
  'video-720p30': 0.3,
};

// SOW-042: Actual decode speeds from stress testing (Pi4 with 64GB SD)
// These represent how fast FFmpeg can decode each profile (multiplier of realtime)
export const VIDEO_DECODE_SPEED: Record<string, number> = {
  'video-hd': 4.8,        // 4.8x realtime
  'video-4k30': 2.7,      // 2.7x realtime
  'video-4k60': 1.4,      // 1.4x realtime
  'video-1080p30': 4.8,   // Same as video-hd
  'video-1080p60': 2.4,   // Estimated: half of 1080p30
  'video-720p30': 6.0,    // Estimated: faster than 1080p
};

// SOW-042: Video bitrates in Mbps for buffer size calculation
// Values match TRAFFIC_TYPE_OPTIONS definitions
export const VIDEO_BITRATE_MBPS: Record<string, number> = {
  'video-hd': 25,
  'video-4k30': 25,
  'video-4k60': 50,
  'video-1080p30': 8,
  'video-1080p60': 12,
  'video-720p30': 5,
};

// SOW-042: Stress test validated limits
export const DEFERRED_ANALYSIS_LIMITS = {
  maxEventDurationSeconds: 240,     // 300s tested, 80% safety margin
  maxConcurrent4KStreams: 4,        // Tested and passed
  minStoragePerStreamMB: 2048,      // 2GB for 300s of 4K30
  recommendedSDCardGB: 64,          // Minimum 32GB
  storageWarningMultiplier: 2.0,    // Warn if storage < 2x buffer size
  bufferEfficiency: 0.786,          // Actual size is 78.6% of theoretical
};

// Check if a traffic type is a video profile
export function isVideoProfile(trafficType: string): boolean {
  return trafficType in VIDEO_DECODE_LOAD;
}

// Calculate video decode load for an event
export function calculateVideoLoad(event: TimelineEvent): number {
  return event.channelConfigs
    .filter(c => isVideoProfile(c.trafficType))
    .reduce((sum, c) => sum + (VIDEO_DECODE_LOAD[c.trafficType] || 0), 0);
}

// Check if an event requires deferred analysis (load > 1.0)
export function eventRequiresDeferredAnalysis(event: TimelineEvent): boolean {
  return calculateVideoLoad(event) > 1.0;
}

/**
 * SOW-042: Estimate total analysis time for an event's video streams.
 * Analysis is sequential (one stream at a time).
 *
 * @param event - The timeline event
 * @param durationSeconds - Event duration in seconds
 * @returns Estimated analysis time in seconds
 */
export function estimateAnalysisTime(
  event: TimelineEvent,
  durationSeconds: number
): number {
  const videoConfigs = event.channelConfigs.filter(c => isVideoProfile(c.trafficType));

  return videoConfigs.reduce((total, config) => {
    const decodeSpeed = VIDEO_DECODE_SPEED[config.trafficType] || 1.0;
    return total + Math.ceil(durationSeconds / decodeSpeed);
  }, 0);
}

/**
 * SOW-042: Estimate buffer size required for an event's video streams.
 *
 * @param event - The timeline event
 * @param durationSeconds - Event duration in seconds
 * @returns Estimated buffer size in MB
 */
export function estimateBufferSizeMB(
  event: TimelineEvent,
  durationSeconds: number
): number {
  const videoConfigs = event.channelConfigs.filter(c => isVideoProfile(c.trafficType));

  const theoreticalMB = videoConfigs.reduce((total, config) => {
    const bitrateMbps = VIDEO_BITRATE_MBPS[config.trafficType] || 25;
    // MB = duration * bitrate / 8
    return total + (durationSeconds * bitrateMbps / 8);
  }, 0);

  // Apply efficiency factor from stress tests
  return Math.ceil(theoreticalMB * DEFERRED_ANALYSIS_LIMITS.bufferEfficiency);
}

/**
 * SOW-042: Calculate total additional analysis time for entire test plan.
 * Only includes events that require deferred analysis.
 *
 * @param events - Array of timeline events
 * @param planDuration - Total plan duration in seconds
 * @returns Total analysis time in seconds
 */
export function calculatePlanAnalysisTime(
  events: TimelineEvent[],
  planDuration: number
): number {
  let totalAnalysisTime = 0;

  for (let i = 0; i < events.length; i++) {
    const event = events[i];
    if (!eventRequiresDeferredAnalysis(event)) continue;

    // Calculate event duration (time until next event or end)
    const nextEventTime = events[i + 1]?.time ?? planDuration;
    const eventDuration = nextEventTime - event.time;

    totalAnalysisTime += estimateAnalysisTime(event, eventDuration);
  }

  return totalAnalysisTime;
}

// SOW-041: Analysis progress state
export interface AnalysisProgress {
  isAnalyzing: boolean;
  currentEventName: string | null;
  framesProcessed: number;
  framesTotal: number;
  percent: number;
}

// Stress test plan
export interface StressTestPlan {
  name?: string;
  duration: number;               // Total seconds
  events: TimelineEvent[];
}

// Real-time channel metrics
export interface ChannelMetrics {
  channel: string;
  throughputMbps: number;
  status: 'active' | 'idle' | 'error' | 'testing' | 'disconnected';
}

/**
 * SOW-074: Per-channel statistics for min/max/avg display
 */
export interface ChannelStats {
  channel: string;
  min: number | null;
  max: number | null;
  sum: number;
  count: number;
  segmentIndex: number;  // Reset when this changes
}

// Main page state
export interface LoadTestPageState {
  testState: LoadTestState;
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  plan: StressTestPlan;
  elapsed: number;                // Seconds elapsed
  logEntries: import('../ProductionTest/types').LogEntry[];
  isChannelPopupOpen: boolean;
  isTimelineEditorOpen: boolean;
}

// Traffic type display config for dropdown
export interface TrafficTypeOption {
  value: TrafficType;
  label: string;
  category: 'control' | 'bulk' | 'video' | 'lidar' | 'rs485' | 'custom';
  description: string;
  protocol?: 'TCP' | 'UDP';
  bandwidth?: string;
}

// All traffic type options with metadata
// SOW-027: Added bidirectional traffic types
export const TRAFFIC_TYPE_OPTIONS: TrafficTypeOption[] = [
  // Control
  { value: 'off', label: 'Off', category: 'control', description: 'No traffic' },
  // Bulk
  { value: 'bulk-tcp', label: 'Bulk TCP (MAX)', category: 'bulk', description: 'TCP MAX throughput', protocol: 'TCP', bandwidth: 'MAX' },
  { value: 'bulk-tcp-bidir', label: 'Bulk TCP Bidir', category: 'bulk', description: 'TCP MAX bidirectional (upload + download)', protocol: 'TCP', bandwidth: 'MAX' },
  { value: 'bulk-udp', label: 'Bulk UDP (MAX)', category: 'bulk', description: 'UDP MAX throughput', protocol: 'UDP', bandwidth: 'MAX' },
  { value: 'bulk-udp-bidir', label: 'Bulk UDP Bidir', category: 'bulk', description: 'UDP MAX bidirectional', protocol: 'UDP', bandwidth: 'MAX' },
  // Video
  { value: 'video-4k30', label: 'Video - 4K @ 30fps', category: 'video', description: 'UDP 25 Mbps, 1316 byte packets', protocol: 'UDP', bandwidth: '25 Mbps' },
  { value: 'video-4k60', label: 'Video - 4K @ 60fps', category: 'video', description: 'UDP 50 Mbps, 1316 byte packets', protocol: 'UDP', bandwidth: '50 Mbps' },
  { value: 'video-1080p30', label: 'Video - 1080p @ 30fps', category: 'video', description: 'UDP 8 Mbps, 1316 byte packets', protocol: 'UDP', bandwidth: '8 Mbps' },
  { value: 'video-1080p60', label: 'Video - 1080p @ 60fps', category: 'video', description: 'UDP 12 Mbps, 1316 byte packets', protocol: 'UDP', bandwidth: '12 Mbps' },
  { value: 'video-720p30', label: 'Video - 720p @ 30fps', category: 'video', description: 'UDP 5 Mbps, 1316 byte packets', protocol: 'UDP', bandwidth: '5 Mbps' },
  // Lidar
  { value: 'lidar-vlp16', label: 'Lidar - VLP-16', category: 'lidar', description: 'UDP 6.4 Mbps, bursted', protocol: 'UDP', bandwidth: '6.4 Mbps' },
  { value: 'lidar-vlp32', label: 'Lidar - VLP-32', category: 'lidar', description: 'UDP 12.8 Mbps, bursted', protocol: 'UDP', bandwidth: '12.8 Mbps' },
  { value: 'lidar-os1-64', label: 'Lidar - OS1-64', category: 'lidar', description: 'UDP 38 Mbps, bursted', protocol: 'UDP', bandwidth: '38 Mbps' },
  { value: 'lidar-mid360', label: 'Lidar - MID-360', category: 'lidar', description: 'UDP 25 Mbps, 10Hz rotation', protocol: 'UDP', bandwidth: '25 Mbps' },
  // RS485
  { value: 'rs485-slow', label: 'RS485 - 9600 baud', category: 'rs485', description: '9600 bps serial emulation', bandwidth: '9.6 kbps' },
  { value: 'rs485-standard', label: 'RS485 - 115200 baud', category: 'rs485', description: '115200 bps serial emulation', bandwidth: '115.2 kbps' },
  { value: 'rs485-fast', label: 'RS485 - 921600 baud', category: 'rs485', description: '921600 bps serial emulation', bandwidth: '921.6 kbps' },
  // Custom
  { value: 'custom', label: 'Custom', category: 'custom', description: 'User-defined parameters' },
];

// Get traffic type option by value
export function getTrafficTypeOption(value: TrafficType): TrafficTypeOption | undefined {
  return TRAFFIC_TYPE_OPTIONS.find(opt => opt.value === value);
}

// Get short label for channel display
// SOW-027: Added bidirectional traffic type labels
export function getTrafficTypeShortLabel(value: TrafficType): string {
  if (value === 'off') return 'off';
  if (value === 'bulk-tcp') return 'TCP MAX';
  if (value === 'bulk-tcp-bidir') return 'TCP BIDIR';
  if (value === 'bulk-udp') return 'UDP MAX';
  if (value === 'bulk-udp-bidir') return 'UDP BIDIR';
  if (value.startsWith('video-')) return value.replace('video-', 'Video ');
  if (value.startsWith('lidar-')) return value.replace('lidar-', 'Lidar ');
  if (value.startsWith('rs485-')) return value.replace('rs485-', 'RS485 ');
  if (value === 'custom') return 'Custom';
  return value;
}

// Duration options for dropdown (in seconds)
export const DURATION_OPTIONS = [
  { value: 60, label: '1:00' },
  { value: 120, label: '2:00' },
  { value: 180, label: '3:00' },
  { value: 300, label: '5:00' },
  { value: 600, label: '10:00' },
  { value: 900, label: '15:00' },
];

// Default channel config
export function createDefaultChannelConfigs(): ChannelConfig[] {
  return CHANNELS.map(ch => ({
    channel: ch,
    trafficType: 'off' as TrafficType,
    isSelected: false,
  }));
}

// Default plan
export function createDefaultPlan(): StressTestPlan {
  return {
    duration: 300, // 5 minutes
    events: [
      {
        time: 0,
        name: 'START',
        channelConfigs: createDefaultChannelConfigs(),
      },
    ],
  };
}

// SOW-027: Built-in presets for common test configurations
export interface LoadTestPreset {
  id: string;
  name: string;
  description: string;
  icon: string;
  plan: StressTestPlan;
}

// Create channel configs with specific traffic type
function createChannelConfigsWithType(
  trafficType: TrafficType,
  channels: readonly string[] = CHANNELS
): ChannelConfig[] {
  return CHANNELS.map((ch) => ({
    channel: ch,
    trafficType: channels.includes(ch) ? trafficType : ('off' as TrafficType),
    isSelected: false,
  }));
}

// SOW-027: Built-in presets
// SOW-068: Added Matrix Sweep for comprehensive stress testing
export const BUILT_IN_PRESETS: LoadTestPreset[] = [
  {
    id: 'matrix-sweep',
    name: 'Matrix Sweep',
    description: '59 events, 80 min - comprehensive stress test (1 Gbps)',
    icon: '🔬',
    plan: {
      name: 'Matrix Sweep - 1Gbps',
      duration: 4800,
      events: [
        // Single channel tests (CH1-CH4 at 25/50/75/MAX%)
        // NOTE: 25/50/75% = 250/500/750 Mbps, MAX = unlimited (true saturation test)
        { time: 0, name: 'CH1 @ 25%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 60, name: 'CH1 @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 120, name: 'CH1 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 180, name: 'CH1 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 240, name: 'CH2 @ 25%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 300, name: 'CH2 @ 50%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 360, name: 'CH2 @ 75%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 420, name: 'CH2 @ MAX', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 480, name: 'CH3 @ 25%', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 540, name: 'CH3 @ 50%', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 600, name: 'CH3 @ 75%', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 660, name: 'CH3 @ MAX', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 720, name: 'CH4 @ 25%', channelConfigs: [{ channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 780, name: 'CH4 @ 50%', channelConfigs: [{ channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 840, name: 'CH4 @ 75%', channelConfigs: [{ channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 900, name: 'CH4 @ MAX', channelConfigs: [{ channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        // Dual channel tests
        { time: 960, name: 'CH1+CH2 @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1020, name: 'CH1+CH2 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 1080, name: 'CH1+CH2 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1140, name: 'CH1+CH3 @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1200, name: 'CH1+CH3 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1260, name: 'CH1+CH4 @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1320, name: 'CH1+CH4 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1380, name: 'CH2+CH3 @ 50%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1440, name: 'CH2+CH3 @ MAX', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1500, name: 'CH2+CH4 @ 50%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1560, name: 'CH2+CH4 @ MAX', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1620, name: 'CH3+CH4 @ 50%', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 1680, name: 'CH3+CH4 @ MAX', channelConfigs: [{ channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1740, name: 'Asymmetric: CH1@MAX + CH2@25%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 1800, name: 'Asymmetric: CH1@25% + CH2@MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 1860, name: 'Cross: All 4 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        // Triple channel tests
        { time: 1920, name: 'CH1+CH2+CH3 @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 2010, name: 'CH1+CH2+CH3 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 2100, name: 'CH1+CH2+CH3 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 2190, name: 'CH1+CH2+CH4 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 2280, name: 'CH1+CH3+CH4 @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 2370, name: 'CH2+CH3+CH4 @ 75%', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 2460, name: 'CH1+CH2+CH4 @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 2550, name: 'CH2+CH3+CH4 @ MAX', channelConfigs: [{ channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        // All 4 channel tests
        { time: 2640, name: 'All @ 25%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 2730, name: 'All @ 50%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }] },
        { time: 2820, name: 'All @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }] },
        { time: 2910, name: 'All @ MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 3000, name: 'Gradient MAX/75/50/25', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 3090, name: 'Alternating MAX/25/MAX/25', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }] },
        { time: 3180, name: 'Reverse Gradient 25/50/75/MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        { time: 3270, name: 'Heavy Ends MAX/25/25/MAX', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 250, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false }] },
        // Traffic type variety tests
        { time: 3360, name: 'Video 1080p30 x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-1080p30', isSelected: false }, { channel: 'CH 2', trafficType: 'video-1080p30', isSelected: false }, { channel: 'CH 3', trafficType: 'video-1080p30', isSelected: false }, { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false }] },
        { time: 3420, name: 'Video 4K30 x2', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false }] },
        { time: 3480, name: 'Video 4K30 x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 3', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 4', trafficType: 'video-4k30', isSelected: false }] },
        { time: 3540, name: 'Lidar VLP-16 x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'lidar-vlp16', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-vlp16', isSelected: false }, { channel: 'CH 3', trafficType: 'lidar-vlp16', isSelected: false }, { channel: 'CH 4', trafficType: 'lidar-vlp16', isSelected: false }] },
        { time: 3600, name: 'Lidar MID-360 x2', channelConfigs: [{ channel: 'CH 1', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false }] },
        { time: 3660, name: 'Lidar MID-360 x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 3', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 4', trafficType: 'lidar-mid360', isSelected: false }] },
        { time: 3720, name: 'RS485 Standard x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'rs485-standard', isSelected: false }, { channel: 'CH 2', trafficType: 'rs485-standard', isSelected: false }, { channel: 'CH 3', trafficType: 'rs485-standard', isSelected: false }, { channel: 'CH 4', trafficType: 'rs485-standard', isSelected: false }] },
        { time: 3780, name: 'RS485 Fast x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'rs485-fast', isSelected: false }, { channel: 'CH 2', trafficType: 'rs485-fast', isSelected: false }, { channel: 'CH 3', trafficType: 'rs485-fast', isSelected: false }, { channel: 'CH 4', trafficType: 'rs485-fast', isSelected: false }] },
        { time: 3840, name: 'UDP @ 50% x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-udp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-udp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-udp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-udp', bandwidthMbps: 500, isSelected: false }] },
        { time: 3900, name: 'UDP @ MAX x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-udp', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-udp', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-udp', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-udp', isSelected: false }] },
        { time: 3960, name: 'Bidir TCP @ 50% x2', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 500, isSelected: false }] },
        { time: 4020, name: 'Bidir TCP @ 75% x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-tcp-bidir', bandwidthMbps: 750, isSelected: false }] },
        { time: 4080, name: 'Bidir UDP @ 50% x4', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-udp-bidir', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-udp-bidir', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-udp-bidir', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-udp-bidir', bandwidthMbps: 500, isSelected: false }] },
        { time: 4140, name: 'Video 4K60 x2', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k60', isSelected: false }, { channel: 'CH 2', trafficType: 'video-4k60', isSelected: false }] },
        { time: 4200, name: 'Lidar OS1-64 x2', channelConfigs: [{ channel: 'CH 1', trafficType: 'lidar-os1-64', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-os1-64', isSelected: false }] },
        { time: 4260, name: 'Mixed: Video + UDP @ 75%', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-udp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'video-1080p30', isSelected: false }, { channel: 'CH 4', trafficType: 'bulk-udp', bandwidthMbps: 750, isSelected: false }] },
        // Mixed traffic tests
        { time: 4320, name: 'Mix: Video + Lidar', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 3', trafficType: 'video-1080p30', isSelected: false }, { channel: 'CH 4', trafficType: 'lidar-vlp16', isSelected: false }] },
        { time: 4380, name: 'Mix: Video + RS485 + Bulk', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'rs485-standard', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false }, { channel: 'CH 4', trafficType: 'rs485-fast', isSelected: false }] },
        { time: 4440, name: 'Mix: Lidar + Bulk Heavy', channelConfigs: [{ channel: 'CH 1', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 750, isSelected: false }, { channel: 'CH 4', trafficType: 'lidar-vlp16', isSelected: false }] },
        { time: 4500, name: 'Realistic: Camera + Lidar + Control', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 3', trafficType: 'rs485-standard', isSelected: false }, { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false }] },
        { time: 4560, name: 'Maximum Stress: All Types', channelConfigs: [{ channel: 'CH 1', trafficType: 'video-4k60', isSelected: false }, { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false }, { channel: 'CH 4', trafficType: 'rs485-fast', isSelected: false }] },
        { time: 4620, name: 'Maximum Stress: Bidir + Video', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp-bidir', isSelected: false }, { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false }, { channel: 'CH 3', trafficType: 'bulk-tcp-bidir', isSelected: false }, { channel: 'CH 4', trafficType: 'video-4k30', isSelected: false }] },
        { time: 4680, name: 'Cool Down: Light Load', channelConfigs: [{ channel: 'CH 1', trafficType: 'bulk-tcp', bandwidthMbps: 100, isSelected: false }, { channel: 'CH 2', trafficType: 'bulk-tcp', bandwidthMbps: 100, isSelected: false }] },
        { time: 4740, name: 'Test Complete', channelConfigs: [] },
      ],
    },
  },
  {
    id: 'max-load',
    name: 'MAX Load',
    description: 'All channels at bulk TCP MAX throughput',
    icon: '⚡',
    plan: {
      name: 'MAX Load',
      duration: 300,
      events: [
        {
          time: 0,
          name: 'All MAX',
          channelConfigs: createChannelConfigsWithType('bulk-tcp'),
        },
      ],
    },
  },
  {
    id: 'video-sim',
    name: 'Video Simulation',
    description: 'Multiple video streams on all channels',
    icon: '🎬',
    plan: {
      name: 'Video Simulation',
      duration: 300,
      events: [
        {
          time: 0,
          name: 'Video Streams',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-1080p60', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'stress-ramp',
    name: 'Stress Ramp',
    description: 'Gradually add channels to stress test the network',
    icon: '📈',
    plan: {
      name: 'Stress Ramp',
      duration: 300,
      events: [
        {
          time: 0,
          name: 'CH 1 Only',
          channelConfigs: createChannelConfigsWithType('bulk-tcp', ['CH 1']),
        },
        {
          time: 60,
          name: 'CH 1-2',
          channelConfigs: createChannelConfigsWithType('bulk-tcp', ['CH 1', 'CH 2']),
        },
        {
          time: 120,
          name: 'CH 1-3',
          channelConfigs: createChannelConfigsWithType('bulk-tcp', ['CH 1', 'CH 2', 'CH 3']),
        },
        {
          time: 180,
          name: 'CH 1-4',
          channelConfigs: createChannelConfigsWithType('bulk-tcp', ['CH 1', 'CH 2', 'CH 3', 'CH 4']),
        },
        {
          time: 240,
          name: 'ALL MAX',
          channelConfigs: createChannelConfigsWithType('bulk-tcp'),
        },
      ],
    },
  },
  {
    id: 'lidar-test',
    name: 'Lidar Mix',
    description: 'Multiple lidar sensors on all channels',
    icon: '📡',
    plan: {
      name: 'Lidar Mix',
      duration: 300,
      events: [
        {
          time: 0,
          name: 'Lidar Sensors',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'lidar-os1-64', isSelected: false },
            { channel: 'CH 2', trafficType: 'lidar-vlp32', isSelected: false },
            { channel: 'CH 3', trafficType: 'lidar-vlp16', isSelected: false },
            { channel: 'CH 4', trafficType: 'lidar-mid360', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'mixed-workload',
    name: 'Mixed Workload',
    description: 'Video + Lidar + Bulk for realistic testing',
    icon: '🔀',
    plan: {
      name: 'Mixed Workload',
      duration: 300,
      events: [
        {
          time: 0,
          name: 'Mixed Start',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'rs485-standard', isSelected: false },
          ],
        },
      ],
    },
  },
  // SOW-088: New test profiles for comprehensive coverage
  {
    id: 'dual-camera',
    name: 'Dual Camera',
    description: '4K front + 1080p rear - standard robot camera setup',
    icon: '📷',
    plan: {
      name: 'Dual Camera',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'Dual Cameras',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 3', trafficType: 'off', isSelected: false },
            { channel: 'CH 4', trafficType: 'off', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'camera-control',
    name: 'Camera + Control',
    description: 'Video stream + RS485 commands - remote operation',
    icon: '🎮',
    plan: {
      name: 'Camera + Control',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'Video + Serial',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'rs485-standard', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 4', trafficType: 'rs485-fast', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'argus-config',
    name: 'Argus Config',
    description: 'MID-360 lidar + video + serial - typical Argus load',
    icon: '🤖',
    plan: {
      name: 'Argus Config',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'Argus Sensors',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'lidar-mid360', isSelected: false },
            { channel: 'CH 3', trafficType: 'rs485-standard', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'bandwidth-headroom',
    name: 'Bandwidth Headroom',
    description: 'Video streams + bulk fill - test remaining capacity',
    icon: '📊',
    plan: {
      name: 'Bandwidth Headroom',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'Video + Bulk Fill',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false },
            { channel: 'CH 4', trafficType: 'bulk-tcp', bandwidthMbps: 500, isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'latency-sensitive',
    name: 'Latency Sensitive',
    description: 'RS485-fast on all channels - control system stress',
    icon: '⏱️',
    plan: {
      name: 'Latency Sensitive',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'All RS485 Fast',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'rs485-fast', isSelected: false },
            { channel: 'CH 2', trafficType: 'rs485-fast', isSelected: false },
            { channel: 'CH 3', trafficType: 'rs485-fast', isSelected: false },
            { channel: 'CH 4', trafficType: 'rs485-fast', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'progressive-video',
    name: 'Progressive Video',
    description: '720p → 1080p → 4K30 → 4K60 quality ramp',
    icon: '📶',
    plan: {
      name: 'Progressive Video',
      duration: 600,
      events: [
        {
          time: 0,
          name: '720p Start',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-720p30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-720p30', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-720p30', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-720p30', isSelected: false },
          ],
        },
        {
          time: 150,
          name: '1080p Upgrade',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false },
          ],
        },
        {
          time: 300,
          name: '4K30 Upgrade',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-4k30', isSelected: false },
          ],
        },
        {
          time: 450,
          name: '4K60 Maximum',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k60', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-4k60', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-4k30', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'failover-test',
    name: 'Failover Test',
    description: '4 channels → 2 channels → restore - link failure sim',
    icon: '🔄',
    plan: {
      name: 'Failover Test',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'All Active',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false },
          ],
        },
        {
          time: 120,
          name: 'CH3-4 Fail',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 3', trafficType: 'off', isSelected: false },
            { channel: 'CH 4', trafficType: 'off', isSelected: false },
          ],
        },
        {
          time: 240,
          name: 'CH1-2 Fail',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'off', isSelected: false },
            { channel: 'CH 2', trafficType: 'off', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false },
          ],
        },
        {
          time: 360,
          name: 'Partial Restore',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'off', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'off', isSelected: false },
          ],
        },
        {
          time: 480,
          name: 'Full Restore',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false },
          ],
        },
      ],
    },
  },
  {
    id: 'asymmetric-load',
    name: 'Asymmetric Load',
    description: 'Heavy on CH1-2, light on CH3-4 - unbalanced traffic',
    icon: '⚖️',
    plan: {
      name: 'Asymmetric Load',
      duration: 600,
      events: [
        {
          time: 0,
          name: 'Heavy CH1-2',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-4k60', isSelected: false },
            { channel: 'CH 3', trafficType: 'rs485-slow', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-720p30', isSelected: false },
          ],
        },
        {
          time: 200,
          name: 'Swap Heavy',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'rs485-slow', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-720p30', isSelected: false },
            { channel: 'CH 3', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-4k60', isSelected: false },
          ],
        },
        {
          time: 400,
          name: 'Diagonal Heavy',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 2', trafficType: 'rs485-standard', isSelected: false },
            { channel: 'CH 3', trafficType: 'rs485-standard', isSelected: false },
            { channel: 'CH 4', trafficType: 'bulk-tcp', isSelected: false },
          ],
        },
      ],
    },
  },
];

// Get preset by ID
export function getPresetById(id: string): LoadTestPreset | undefined {
  return BUILT_IN_PRESETS.find((p) => p.id === id);
}
