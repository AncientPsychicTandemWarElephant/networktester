// SOW-029: Test Page Unification - Shared Types

import type { TrafficProfile, ChannelName, TrafficType } from '../../types/profiles';
import type { ChannelConfig, LogEntry } from '../ProductionTest/types';

// Re-export ChannelConfig from ProductionTest for compatibility with LoadTest types
export type { ChannelConfig, TrafficType, LogEntry } from '../ProductionTest/types';
export type { ChannelName, TrafficProfile } from '../../types/profiles';

// Test mode configuration
export type TestMode = 'load' | 'production';
// SOW-055: Added 'cooldown' state for RX metrics display phase
export type TestState = 'idle' | 'running' | 'paused' | 'completed' | 'cooldown';

// Configuration for each test mode
export interface TestPageConfig {
  mode: TestMode;
  title: string;
  profileSelectable: boolean;
  showRecentProfiles: boolean;
  showTimelinePanel: boolean;
  reportType: 'load-analysis' | 'production-certification';
  actionButtonLabel: string;
  resultsButtonLabel: string;
  resultsPath: string;
}

export const LOAD_TEST_CONFIG: TestPageConfig = {
  mode: 'load',
  title: 'LOAD TEST',
  profileSelectable: true,
  showRecentProfiles: true,
  showTimelinePanel: true,
  reportType: 'load-analysis',
  actionButtonLabel: 'RUN PLAN',
  resultsButtonLabel: 'VIEW RESULTS',
  resultsPath: '/test-results', // SOW-062: Updated path (results is now index page)
};

export const PRODUCTION_TEST_CONFIG: TestPageConfig = {
  mode: 'production',
  title: 'PRODUCTION TEST',
  profileSelectable: false,
  showRecentProfiles: false,
  showTimelinePanel: false,
  reportType: 'production-certification',
  actionButtonLabel: 'RUN TEST',
  resultsButtonLabel: 'VIEW REPORT',
  resultsPath: '/production-results',
};

// Note: LogEntry is re-exported from ProductionTest/types

// Channel metrics for load test
export interface ChannelMetrics {
  channel: string;
  throughputMbps: number;
  status: 'idle' | 'active' | 'error' | 'testing' | 'disconnected';
}

// Channel result for production test
export interface ChannelResult {
  channel: string;
  status: 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';
  speedMbps?: number;
}

// Unified channel result for display
export interface UnifiedChannelResult {
  channel: ChannelName;
  trafficType: TrafficType;
  throughputMbps: number;
  status: 'active' | 'idle' | 'pass' | 'fail' | 'error' | 'pending' | 'testing' | 'skipped' | 'disconnected';
  threshold?: number;
  passed?: boolean;
}

// Timeline event for load test
export interface TimelineEvent {
  id?: string;
  time: number;
  name: string;
  channelConfigs: ChannelConfig[];
}

// Stress test plan
export interface StressTestPlan {
  duration: number;
  events: TimelineEvent[];
}

// Props for TestPageLayout
export interface TestPageLayoutProps {
  config: TestPageConfig;
  // Profile
  profile: TrafficProfile | null;
  onProfileChange?: (profile: TrafficProfile) => void;
  profiles?: TrafficProfile[];
  // Test state
  testState: TestState;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest: () => void;
  onViewResults: () => void;
  // Data
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelResults?: ChannelResult[];
  currentTestingChannel?: string | null;
  channelCount: number;
  onChannelCountChange: (count: number) => void;
  plan: StressTestPlan;
  elapsed: number;
  logEntries: LogEntry[];
  threshold?: number;
  // Timeline editing (load test only)
  onEditPlan?: () => void;
  onUpdateDuration?: (duration: number) => void;
  onAddEvent?: (event: TimelineEvent) => void;
  onUpdateEvent?: (index: number, event: TimelineEvent) => void;
  onDeleteEvent?: (index: number) => void;
  // Profile management (load test only)
  onCreateProfile?: () => void;
  onOpenProfileSettings?: () => void;
  onUpdateProfileName?: (name: string) => void;
  onSetProductionProfile?: (isProduction: boolean) => void;
  // Agent status
  isAgentConnected: boolean;
  cpuTemp?: number | null;
  cpuPercent?: number | null;
  // System checks (load test only)
  systemReady?: boolean;
  isCheckingSystem?: boolean;
}

// Props for TestPageHeader
export interface TestPageHeaderProps {
  title: string;
  isAgentConnected: boolean;
  cpuTemp?: number | null;
  cpuPercent?: number | null;
  onBack: () => void;
}

// Preset type for quick-load buttons (defined here to avoid circular import)
export interface TestPresetConfig {
  id: string;
  name: string;
  icon: string;
  duration: number;
  channels: ChannelConfig[];
  events?: TimelineEvent[]; // Optional events for preset - if provided, overrides default
}

// Props for TestPageFooter (simplified - profile controls moved to TimelinePanel)
export interface TestPageFooterProps {
  config: TestPageConfig;
  testState: TestState;
  profile?: TrafficProfile | null;
  isAgentConnected?: boolean;
  canStartTest: boolean;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest?: () => void;
  onViewResults?: () => void;
}

// Channel name transformation utilities
export function toApiChannelName(channel: ChannelName | string): string {
  // "CH 1" -> "ch1" (for metrics matching)
  return channel.toLowerCase().replace(' ', '');
}

export function toBackendPort(channel: ChannelName | string): string {
  // "CH 1" -> "port1" (for backend API requests)
  // Backend PORT_INTERFACE_MAP uses port1, port2, etc. (not eth1, eth2)
  const num = channel.replace(/\D/g, '');
  return `port${num}`;
}

export function fromApiChannelName(apiChannel: string): ChannelName {
  const num = apiChannel.replace('ch', '');
  return `CH ${num}` as ChannelName;
}

// Transform to unified result format
export function toUnifiedResult(
  mode: TestMode,
  metrics: ChannelMetrics[] | null,
  results: ChannelResult[] | null,
  configs: ChannelConfig[]
): UnifiedChannelResult[] {
  if (mode === 'load' && metrics) {
    return metrics.map((m) => {
      const config = configs.find((c) => toApiChannelName(c.channel) === toApiChannelName(m.channel));
      return {
        channel: fromApiChannelName(m.channel),
        trafficType: config?.trafficType || 'off',
        throughputMbps: m.throughputMbps,
        status: m.status,
      };
    });
  }
  if (mode === 'production' && results) {
    return results.map((r) => ({
      channel: r.channel as ChannelName,
      trafficType: 'bulk-tcp',
      throughputMbps: r.speedMbps || 0,
      status: r.status,
      passed: r.status === 'pass',
    }));
  }
  return [];
}

// Format timestamp helper
export function formatTimestamp(): string {
  return new Date().toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}
