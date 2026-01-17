// SOW-023: Advanced Traffic Profiles Type Definitions
// SOW-027: Added bidirectional traffic types

// All traffic types available in dropdown
export type TrafficType =
  // Basic
  | 'off'
  | 'bulk-tcp'
  | 'bulk-tcp-bidir'    // SOW-027: Bidirectional TCP
  | 'bulk-udp'
  | 'bulk-udp-bidir'    // SOW-027: Bidirectional UDP
  // Video presets
  | 'video-4k30'
  | 'video-4k60'
  | 'video-1080p30'
  | 'video-1080p60'
  | 'video-720p30'
  // Lidar presets
  | 'lidar-vlp16'
  | 'lidar-vlp32'
  | 'lidar-os1-64'
  | 'lidar-mid360'
  // RS485 presets
  | 'rs485-slow'
  | 'rs485-standard'
  | 'rs485-fast'
  // Full control
  | 'custom';

export type TrafficPattern = 'continuous' | 'burst-pause' | 'rotation';
export type TrafficMetric = 'jitter' | 'loss' | 'out-of-order' | 'rtt';
export type AgentMetric = 'bytes' | 'packets' | 'timestamps' | 'cpu' | 'memory';
// SOW-087: Fixed to match backend VALID_CHANNELS (4 channels)
export type ChannelName = 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4';
export type TimelineAction = 'start' | 'stop' | 'modify';
export type TestMode = 'sequential' | 'parallel';

// SOW-034: Test execution method
export type TestMethod = 'continuous' | 'event-chunked';

export interface CustomConfig {
  protocol: 'tcp' | 'udp';
  bandwidthMbps: number;
  packetSize: number;
  pattern: TrafficPattern;
  burstOnMs?: number;
  burstOffMs?: number;
  rotationHz?: number;
  metrics: TrafficMetric[];
}

export interface BulkTcpConfig {
  threshold: number; // Pass/fail threshold in Mbps
}

export interface ChannelConfig {
  channel: ChannelName;
  trafficType: TrafficType;
  /**
   * SOW-067: Optional bandwidth override in Mbps.
   * If omitted or 0, uses traffic profile default.
   * Valid range: 1-10000.
   */
  bandwidthMbps?: number;
  /**
   * SOW-107 REQ-5: Optional bandwidth as percentage of link speed.
   * Use for portable profiles that adapt to link speed.
   * Valid range: 1-100. Takes precedence if bandwidthMbps is not set.
   */
  bandwidthPercent?: number;
  bulkTcpConfig?: BulkTcpConfig;
  customConfig?: CustomConfig;
}

export interface TimelineEvent {
  id: string;
  time: number; // seconds from start
  action: TimelineAction;
  channels: string[];
  config?: Partial<ChannelConfig>;
}

export interface ThresholdConfig {
  bulkTcp: {
    minThroughputMbps: number;
    maxRetransmitPercent: number;
  };
  video: {
    maxJitterMs: number;
    maxPacketLossPercent: number;
    maxBurstLossPackets: number;
  };
  lidar: {
    maxPacketLossPercent: number;
    maxOutOfOrderPercent: number;
  };
  rs485: {
    maxRttMs: number;
    maxJitterPercent: number;
  };
}

export interface AgentCollectionConfig {
  enabled: boolean;
  collectInterval: number;
  metrics: AgentMetric[];
}

// Simple event format for LoadTest (stored in settings)
// SOW-067: Added optional bandwidthMbps for bandwidth override
export interface LoadTestEvent {
  time: number;
  name: string;
  channelConfigs: Array<{
    channel: string;
    trafficType: TrafficType;
    bandwidthMbps?: number;  // SOW-067: Optional bandwidth override (1-10000 Mbps)
  }>;
}

export interface ProfileSettings {
  testMode: TestMode;
  testMethod?: TestMethod;  // SOW-034: 'continuous' | 'event-chunked'
  duration: number;
  thresholds: ThresholdConfig;
  agentCollection: AgentCollectionConfig;
  // LoadTest events (simple format)
  loadTestEvents?: LoadTestEvent[];
}

export interface TrafficProfile {
  id: string;
  name: string;
  description?: string;
  isProductionProfile?: boolean; // SOW-025: Only one profile can be production
  createdAt: string;
  modifiedAt: string;
  settings: ProfileSettings;
  channels: ChannelConfig[];
  timeline: TimelineEvent[];
}

export interface ProfileStorage {
  profiles: TrafficProfile[];
  activeProfileId: string | null;
  lastLoadedId: string | null; // SOW-025: Remember last loaded profile
  lastModified: string;
}

// Preset Specifications
export interface PresetSpec {
  type: TrafficType;
  label: string;
  category: 'basic' | 'video' | 'lidar' | 'rs485';
  protocol: 'tcp' | 'udp';
  bandwidthMbps: number;
  bandwidthLabel: string;
  packetSize: number;
  pattern: TrafficPattern;
  patternLabel: string;
  metrics: string[];
}

// All preset specifications
// SOW-027: Added bidirectional traffic presets
export const TRAFFIC_PRESETS: PresetSpec[] = [
  // Basic
  { type: 'off', label: 'OFF', category: 'basic', protocol: 'tcp', bandwidthMbps: 0, bandwidthLabel: '-', packetSize: 0, pattern: 'continuous', patternLabel: '-', metrics: [] },
  { type: 'bulk-tcp', label: 'Bulk TCP', category: 'basic', protocol: 'tcp', bandwidthMbps: 0, bandwidthLabel: 'MAX', packetSize: 1500, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Throughput', 'Retransmits'] },
  { type: 'bulk-tcp-bidir', label: 'Bulk TCP Bidir', category: 'basic', protocol: 'tcp', bandwidthMbps: 0, bandwidthLabel: 'MAX', packetSize: 1500, pattern: 'continuous', patternLabel: 'Bidirectional', metrics: ['Throughput', 'Retransmits'] },
  { type: 'bulk-udp', label: 'Bulk UDP', category: 'basic', protocol: 'udp', bandwidthMbps: 0, bandwidthLabel: 'MAX', packetSize: 1500, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Throughput', 'Packet Loss'] },
  { type: 'bulk-udp-bidir', label: 'Bulk UDP Bidir', category: 'basic', protocol: 'udp', bandwidthMbps: 0, bandwidthLabel: 'MAX', packetSize: 1500, pattern: 'continuous', patternLabel: 'Bidirectional', metrics: ['Throughput', 'Packet Loss'] },

  // Video
  { type: 'video-4k30', label: 'Video - 4K @ 30fps', category: 'video', protocol: 'udp', bandwidthMbps: 25, bandwidthLabel: '25 Mbps', packetSize: 1316, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Jitter', 'Packet Loss', 'Burst Loss', 'Frame Loss'] },
  { type: 'video-4k60', label: 'Video - 4K @ 60fps', category: 'video', protocol: 'udp', bandwidthMbps: 40, bandwidthLabel: '40 Mbps', packetSize: 1316, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Jitter', 'Packet Loss', 'Burst Loss', 'Frame Loss'] },
  { type: 'video-1080p30', label: 'Video - 1080p @ 30fps', category: 'video', protocol: 'udp', bandwidthMbps: 8, bandwidthLabel: '8 Mbps', packetSize: 1316, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Jitter', 'Packet Loss', 'Burst Loss', 'Frame Loss'] },
  { type: 'video-1080p60', label: 'Video - 1080p @ 60fps', category: 'video', protocol: 'udp', bandwidthMbps: 15, bandwidthLabel: '15 Mbps', packetSize: 1316, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Jitter', 'Packet Loss', 'Burst Loss', 'Frame Loss'] },
  { type: 'video-720p30', label: 'Video - 720p @ 30fps', category: 'video', protocol: 'udp', bandwidthMbps: 4, bandwidthLabel: '4 Mbps', packetSize: 1316, pattern: 'continuous', patternLabel: 'Continuous', metrics: ['Jitter', 'Packet Loss', 'Burst Loss', 'Frame Loss'] },

  // Lidar - SOW-049: Aligned with backend traffic_profiles.py (actual sensor data rates)
  { type: 'lidar-vlp16', label: 'Lidar - Velodyne VLP-16', category: 'lidar', protocol: 'udp', bandwidthMbps: 7, bandwidthLabel: '7 Mbps', packetSize: 1248, pattern: 'rotation', patternLabel: '20Hz rotation', metrics: ['Packet Loss', 'Out-of-Order', 'Scan Line Integrity'] },
  { type: 'lidar-vlp32', label: 'Lidar - Velodyne VLP-32', category: 'lidar', protocol: 'udp', bandwidthMbps: 14, bandwidthLabel: '14 Mbps', packetSize: 1248, pattern: 'rotation', patternLabel: '20Hz rotation', metrics: ['Packet Loss', 'Out-of-Order', 'Scan Line Integrity'] },
  { type: 'lidar-os1-64', label: 'Lidar - Ouster OS1-64', category: 'lidar', protocol: 'udp', bandwidthMbps: 40, bandwidthLabel: '40 Mbps', packetSize: 1456, pattern: 'rotation', patternLabel: '20Hz rotation', metrics: ['Packet Loss', 'Out-of-Order', 'Scan Line Integrity'] },
  { type: 'lidar-mid360', label: 'Lidar - Livox MID-360', category: 'lidar', protocol: 'udp', bandwidthMbps: 25, bandwidthLabel: '25 Mbps', packetSize: 1400, pattern: 'rotation', patternLabel: '10Hz rotation', metrics: ['Packet Loss', 'Out-of-Order', 'Scan Line Integrity'] },

  // RS485 - SOW-049: Aligned with backend traffic_profiles.py (actual baud rates)
  { type: 'rs485-slow', label: 'RS485 - Slow (9600 baud)', category: 'rs485', protocol: 'tcp', bandwidthMbps: 0.010, bandwidthLabel: '10 Kbps', packetSize: 100, pattern: 'burst-pause', patternLabel: 'Request/Response', metrics: ['RTT Latency', 'Jitter', 'Command Success'] },
  { type: 'rs485-standard', label: 'RS485 - Standard (115200 baud)', category: 'rs485', protocol: 'tcp', bandwidthMbps: 0.115, bandwidthLabel: '115 Kbps', packetSize: 100, pattern: 'burst-pause', patternLabel: 'Request/Response', metrics: ['RTT Latency', 'Jitter', 'Command Success'] },
  { type: 'rs485-fast', label: 'RS485 - Fast (921600 baud)', category: 'rs485', protocol: 'tcp', bandwidthMbps: 0.921, bandwidthLabel: '921 Kbps', packetSize: 100, pattern: 'burst-pause', patternLabel: 'Request/Response', metrics: ['RTT Latency', 'Jitter', 'Command Success'] },
];

// Get preset by type
export function getPreset(type: TrafficType): PresetSpec | undefined {
  return TRAFFIC_PRESETS.find((p) => p.type === type);
}

// Default profile settings
export const DEFAULT_PROFILE_SETTINGS: ProfileSettings = {
  testMode: 'sequential',
  testMethod: 'continuous',  // SOW-034: Default to continuous method
  duration: 60,
  thresholds: {
    bulkTcp: {
      minThroughputMbps: 900,
      maxRetransmitPercent: 0.1,
    },
    video: {
      maxJitterMs: 5,
      maxPacketLossPercent: 0.1,
      maxBurstLossPackets: 3,
    },
    lidar: {
      maxPacketLossPercent: 0.5,
      maxOutOfOrderPercent: 0.1,
    },
    rs485: {
      maxRttMs: 10,
      maxJitterPercent: 20,
    },
  },
  agentCollection: {
    enabled: true,
    collectInterval: 1000,
    metrics: ['bytes', 'packets', 'timestamps'],
  },
};

// Default channel configs
// SOW-087: Fixed to match backend VALID_CHANNELS (4 channels)
export const DEFAULT_CHANNELS: ChannelConfig[] = [
  { channel: 'CH 1', trafficType: 'off' },
  { channel: 'CH 2', trafficType: 'off' },
  { channel: 'CH 3', trafficType: 'off' },
  { channel: 'CH 4', trafficType: 'off' },
];

// Create new profile
export function createNewProfile(name: string): TrafficProfile {
  const now = new Date().toISOString();
  return {
    id: `profile-${Date.now()}`,
    name,
    createdAt: now,
    modifiedAt: now,
    settings: DEFAULT_PROFILE_SETTINGS,
    channels: [...DEFAULT_CHANNELS],
    timeline: [],
  };
}

// Bidirectional Analysis Types
export interface ChannelMetrics {
  channel: ChannelName;
  trafficType: TrafficType;
  kioskSent: {
    packets: number;
    bytes: number;
    timestamps: number[];
  };
  agentReceived: {
    packets: number;
    bytes: number;
    timestamps: number[];
    outOfOrder: number;
    cpuPercent?: number;
    memoryPercent?: number;
  };
}

export interface AnalysisResult {
  channel: ChannelName;
  trafficType: TrafficType;
  packetLossPercent: number;
  byteLossPercent: number;
  jitterMs?: number;
  rttMs?: number;
  burstLossEvents?: number;
  frameLossPercent?: number;
  outOfOrderPercent?: number;
  scanLineLoss?: number;
  verdict: 'pass' | 'fail' | 'warning';
  recommendation: string;
}

export type DiagnosticCategory =
  | 'agent-bottleneck'
  | 'network-issue'
  | 'buffer-queue'
  | 'congestion'
  | 'converter-latency'
  | 'resolution-issue'
  | 'ok';

export interface DiagnosticVerdict {
  category: DiagnosticCategory;
  severity: 'critical' | 'warning' | 'info' | 'ok';
  title: string;
  description: string;
  recommendation: string;
}
