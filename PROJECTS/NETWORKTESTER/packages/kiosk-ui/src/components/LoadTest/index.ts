// SOW-018: Load Test Components - Exports
// SOW-026: Using shared DiagramPanel and CHANNELS

export { ChannelStatusTable, type ChannelStatusTableProps } from './ChannelStatusTable';
export { ChannelConfigPopup, type ChannelConfigPopupProps } from './ChannelConfigPopup';
export { TimelinePanel, type TimelinePanelProps } from './TimelinePanel';
export { TimelineEditorPopup, type TimelineEditorPopupProps } from './TimelineEditorPopup';

// SOW-025: Profile Management
export { ProfileMenu, type ProfileMenuProps } from './ProfileMenu';
export { ProfileSettingsPanel, type ProfileSettingsPanelProps } from './ProfileSettingsPanel';

// SOW-026: Re-export shared DiagramPanel for convenience
export { DiagramPanel, type DiagramPanelProps } from '../shared/DiagramPanel';

// Types
export type {
  TrafficType,
  ChannelConfig,
  LogEntry,
  LoadTestState,
  TimelineEvent,
  StressTestPlan,
  ChannelMetrics,
  LoadTestPageState,
  TrafficTypeOption,
} from './types';

// Utilities - SOW-026: CHANNELS now re-exported from shared
export {
  TRAFFIC_TYPE_OPTIONS,
  DURATION_OPTIONS,
  CHANNELS,
  getTrafficTypeOption,
  getTrafficTypeShortLabel,
  createDefaultChannelConfigs,
  createDefaultPlan,
} from './types';

// Legacy exports for backward compatibility - can be removed if not used elsewhere
export { ConfigPanel, type ConfigPanelProps, type LoadTestConfig, type BandwidthMode, type TrafficPattern } from './ConfigPanel';
export { RunningPanel, type RunningPanelProps, type PortMetrics, type TestMetrics } from './RunningPanel';
export { LoadTestDiagramPanel, type LoadTestDiagramPanelProps, type PortLoadStatus } from './LoadTestDiagramPanel';
export { LoadTestPortTable, type LoadTestPortTableProps } from './LoadTestPortTable';
export { MetricsPanel, type MetricsPanelProps } from './MetricsPanel';
