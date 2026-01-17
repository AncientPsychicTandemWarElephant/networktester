// SOW-017: Production Test Redesign - Types
// SOW-026: Renamed Port → Channel for consistency

// Re-export shared LogEntry type
export type { LogEntry } from '../../types/shared';

export type ChannelStatus = 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';

export interface ChannelTestState {
  channel: string;                // "CH 1", "CH 2", etc.
  isSelected: boolean;            // Whether channel is enabled for testing
}

export interface ChannelResult {
  channel: string;                // "CH 1", "CH 2", etc.
  status: ChannelStatus;
  speedMbps?: number;
}

// ChannelConfig type from SOW-018 (useTrafficEngine.ts)
// TrafficType from SOW-023 - 'bulk-tcp' is the preset for TCP MAX throughput
// SOW-027: Added bidirectional traffic types
export type TrafficType =
  | 'off'
  // Bulk
  | 'bulk-tcp'
  | 'bulk-tcp-bidir'    // SOW-027: Bidirectional TCP
  | 'bulk-udp'
  | 'bulk-udp-bidir'    // SOW-027: Bidirectional UDP
  // Video
  | 'video-4k30' | 'video-4k60' | 'video-1080p30' | 'video-1080p60' | 'video-720p30'
  // Lidar
  | 'lidar-vlp16' | 'lidar-vlp32' | 'lidar-os1-64' | 'lidar-mid360'
  // RS485
  | 'rs485-slow' | 'rs485-standard' | 'rs485-fast'
  // Custom
  | 'custom';

// SOW-027: Traffic pattern for load test
export type TrafficPattern = 'constant' | 'ramp' | 'burst';

export interface ChannelConfig {
  channel: string;
  trafficType: TrafficType;
  isSelected?: boolean;
  pattern?: TrafficPattern;           // SOW-027: Traffic pattern
  burstIntervalSeconds?: number;      // SOW-027: For burst mode
  bandwidthMbps?: number;             // SOW-067: Bandwidth override (1-10000 Mbps)
}
