// SOW-017: Production Test Redesign - Types

export type PortStatus = 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';

export interface PortState {
  port: string;                   // "CH 1", "CH 2", etc.
  isSelected: boolean;            // Whether port is enabled for testing
}

export interface LogEntry {
  timestamp: string;              // HH:MM:SS format for display
  message: string;
  level?: 'info' | 'success' | 'warning' | 'error';
}

export interface PortResult {
  port: string;                   // "CH 1", "CH 2", etc.
  status: PortStatus;
  speedMbps?: number;
}

// ChannelConfig type from SOW-018 (useTrafficEngine.ts)
// TrafficType from SOW-023 - 'bulk-tcp' is the preset for TCP MAX throughput
export type TrafficType =
  | 'off'
  | 'bulk-tcp'
  | 'video-4k30' | 'video-4k60' | 'video-1080p30' | 'video-1080p60' | 'video-720p30'
  | 'lidar-vlp16' | 'lidar-vlp32' | 'lidar-os1-64'
  | 'rs485-slow' | 'rs485-standard' | 'rs485-fast'
  | 'custom';

export interface ChannelConfig {
  channel: string;
  trafficType: TrafficType;
  isSelected?: boolean;
}
