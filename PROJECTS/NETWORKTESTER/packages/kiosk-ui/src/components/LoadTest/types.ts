// SOW-018: Load Test Redesign - Types
// SOW-026: Using shared CHANNELS constant

// Re-export shared types from ProductionTest
export type {
  TrafficType,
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
  status: 'active' | 'idle' | 'error';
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
export const TRAFFIC_TYPE_OPTIONS: TrafficTypeOption[] = [
  // Control
  { value: 'off', label: 'Off', category: 'control', description: 'No traffic' },
  // Bulk
  { value: 'bulk-tcp', label: 'Bulk TCP (MAX)', category: 'bulk', description: 'TCP MAX throughput', protocol: 'TCP', bandwidth: 'MAX' },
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
export function getTrafficTypeShortLabel(value: TrafficType): string {
  if (value === 'off') return 'off';
  if (value === 'bulk-tcp') return 'TCP MAX';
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
