/**
 * SOW-107: Test Automation & Reporting Types
 *
 * Types for stress test reports, thresholds, and category testing.
 */

// =============================================================================
// Part 1: StressTestReport Schema (REQ-1)
// =============================================================================

export type TestVerdict = 'PASS' | 'FAIL' | 'WARN';
export type AnomalyType = 'throughput_low' | 'latency_high' | 'packet_loss' | 'timeout' | 'error';
export type ChannelStatus = 'pass' | 'fail' | 'warn';
export type SegmentStatus = 'pass' | 'fail' | 'skip';
export type TestMethod = 'continuous' | 'event-chunked';

export interface ChannelResult {
  channel: string;              // "CH 1", "CH 2", etc.
  trafficType: string;
  avgThroughput: number;
  status: ChannelStatus;
}

export interface SegmentResult {
  eventIndex: number;
  eventName: string;
  startTime: number;
  endTime: number;
  status: SegmentStatus;
  metrics: Record<string, number>;
}

export interface ReportConfig {
  ports: string[];
  events: Array<{ time: number; name: string }>;
  thresholds: Record<string, number>;
}

export interface ReportSummary {
  totalEvents: number;
  completedEvents: number;
  failedEvents: number;
  passRate: number;
}

export interface Anomaly {
  eventIndex: number;
  eventName: string;
  channel?: string;             // Which channel had the anomaly
  type: AnomalyType;
  expected: number;
  actual: number;
  deviation: number;
  timestamp: string;
}

export interface ReportMetrics {
  avgThroughput: number;
  minThroughput: number;
  maxThroughput: number;
  avgLatency: number;
  maxLatency: number;
  totalPacketLoss: number;
}

export interface StressTestReport {
  // Correlation fields
  id: string;
  sessionId: string;              // Links to session_manager session
  schemaVersion: string;          // For future schema evolution (e.g., "1.0")

  // Test identification
  timestamp: string;
  profileName: string;
  profileId?: string;
  testMethod: TestMethod;
  duration: number;

  // Per-channel breakdown
  channels: ChannelResult[];

  // Segment-level data for event-chunked tests
  segments?: SegmentResult[];

  // Configuration snapshot for reproducibility
  config: ReportConfig;

  // Summary
  summary: ReportSummary;

  // Anomalies detected
  anomalies: Anomaly[];

  // Aggregate metrics
  metrics: ReportMetrics;

  // Recommendations
  recommendations: string[];

  // Final verdict
  verdict: TestVerdict;
}

// =============================================================================
// Part 2: Bandwidth Percentage (REQ-5)
// =============================================================================

export interface BandwidthConfig {
  bandwidthMbps?: number;      // Absolute value
  bandwidthPercent?: number;   // Percentage of link speed (1-100)
}

// =============================================================================
// Part 3: Traffic Type Thresholds (REQ-9)
// =============================================================================

export interface ThresholdConfig {
  // iPerf3 TCP/UDP thresholds
  minThroughputPercent?: number;  // ≥X% of target
  maxLatencyMs?: number;
  maxPacketLossPercent?: number;

  // RS485 thresholds
  minResponseRate?: number;       // ≥X% responses
  maxResponseTimeMs?: number;

  // Lidar thresholds
  minPacketRate?: number;         // ≥X% packets received
  maxJitterMs?: number;

  // Video thresholds
  minFrameRate?: number;          // ≥X% of target FPS
  maxDecodeErrors?: number;
}

export type TrafficType =
  | 'iperf3_tcp'
  | 'iperf3_udp'
  | 'rs485'
  | 'lidar'
  | 'video';

export type TrafficThresholds = Record<TrafficType, ThresholdConfig>;

// Default thresholds per SOW-107 REQ-9
export const DEFAULT_TRAFFIC_THRESHOLDS: TrafficThresholds = {
  iperf3_tcp: {
    minThroughputPercent: 95,
    maxLatencyMs: 50,
    maxPacketLossPercent: 0.1,
  },
  iperf3_udp: {
    minThroughputPercent: 90,
    maxLatencyMs: 20,
    maxPacketLossPercent: 1.0,
  },
  rs485: {
    minResponseRate: 99.5,
    maxResponseTimeMs: 100,
  },
  lidar: {
    minPacketRate: 99.0,
    maxJitterMs: 5,
  },
  video: {
    minFrameRate: 95,
    maxDecodeErrors: 0,
  },
};

// =============================================================================
// Part 4: Category Testing (REQ-12)
// =============================================================================

export interface TestCategory {
  id: string;                    // e.g., 'A', 'B', 'C'
  name: string;                  // e.g., 'Single Channel iPerf3 TCP'
  description: string;
  profiles: string[];            // Profile IDs to run
  channels: number[];            // Required channels
  estimatedDuration: number;     // Minutes
  prerequisites: string[];       // Category IDs that must pass first
}

export type CategoryStatus = 'pending' | 'running' | 'passed' | 'failed' | 'skipped';

export interface CategoryResult {
  categoryId: string;
  status: CategoryStatus;
  profilesRun: number;
  profilesPassed: number;
  durationSeconds: number;
  error?: string;
  profileResults: ProfileResult[];
}

export interface ProfileResult {
  profileId: string;
  passed: boolean;
  durationSeconds: number;
  error?: string;
}

export interface SuiteProgress {
  currentCategory: string | null;
  currentProfile: string | null;
  categoriesCompleted: number;
  totalCategories: number;
  overallProgress: number;  // 0-100
}

// =============================================================================
// Part 5: Pre-Flight Checks (REQ-16)
// =============================================================================

export type PreFlightStatus = 'pending' | 'checking' | 'pass' | 'fail' | 'warn';

export interface PreFlightCheck {
  id: string;
  name: string;
  status: PreFlightStatus;
  message?: string;
  details?: Record<string, unknown>;
  remediation?: string;
}

// Standard pre-flight checks
export const PRE_FLIGHT_CHECK_IDS = [
  'agent_connection',
  'channel_status',
  'storage_space',
  'udp_buffer',
  'link_speed',
  'thermal_status',
] as const;

export type PreFlightCheckId = typeof PRE_FLIGHT_CHECK_IDS[number];

// =============================================================================
// Export Format Types
// =============================================================================

export type ExportFormat = 'json' | 'markdown' | 'csv';

export interface ExportOptions {
  format: ExportFormat;
  includeAnomalies?: boolean;
  includeMetricsHistory?: boolean;
}
