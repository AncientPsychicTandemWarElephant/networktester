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
  status: 'active' | 'idle' | 'error' | 'testing';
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
export const BUILT_IN_PRESETS: LoadTestPreset[] = [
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
    description: 'Multiple 4K video streams on different channels',
    icon: '🎬',
    plan: {
      name: 'Video Simulation',
      duration: 300,
      events: [
        {
          time: 0,
          name: '4K Streams',
          channelConfigs: [
            { channel: 'CH 1', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 2', trafficType: 'video-4k30', isSelected: false },
            { channel: 'CH 3', trafficType: 'video-1080p60', isSelected: false },
            { channel: 'CH 4', trafficType: 'video-1080p30', isSelected: false },
            { channel: 'CH 5', trafficType: 'video-720p30', isSelected: false },
            { channel: 'CH 6', trafficType: 'off', isSelected: false },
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
    description: 'Multiple lidar sensors on different channels',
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
            { channel: 'CH 4', trafficType: 'lidar-vlp16', isSelected: false },
            { channel: 'CH 5', trafficType: 'off', isSelected: false },
            { channel: 'CH 6', trafficType: 'off', isSelected: false },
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
            { channel: 'CH 2', trafficType: 'video-1080p60', isSelected: false },
            { channel: 'CH 3', trafficType: 'lidar-vlp32', isSelected: false },
            { channel: 'CH 4', trafficType: 'lidar-vlp16', isSelected: false },
            { channel: 'CH 5', trafficType: 'bulk-tcp', isSelected: false },
            { channel: 'CH 6', trafficType: 'bulk-tcp', isSelected: false },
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
