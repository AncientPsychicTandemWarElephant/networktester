// SOW-018: Load Test Components - Exports
// SOW-026: Using shared DiagramPanel and CHANNELS
// SOW-027: Added PresetSelector and built-in presets
// SOW-031: Added ThroughputPlot

export { ChannelStatusTable, type ChannelStatusTableProps } from './ChannelStatusTable';
export { ChannelConfigPopup, type ChannelConfigPopupProps } from './ChannelConfigPopup';
// ChannelCountPopup removed - replaced with arrow-based control in DiagramPanel
export { TimelinePanel, type TimelinePanelProps } from './TimelinePanel';
export { TimelineEditorPopup, type TimelineEditorPopupProps } from './TimelineEditorPopup';
export { PresetSelector, type PresetSelectorProps } from './PresetSelector';
export { AggregateDisplay, type AggregateDisplayProps } from './AggregateDisplay'; // SOW-027

// SOW-031: Throughput Plot
export { ThroughputPlot, type ThroughputPlotProps, type ThroughputYAxisState, type ThroughputDataPoint } from './ThroughputPlot';

// SOW-106 R4: Analysis Time Estimate
export { AnalysisTimeEstimate, type AnalysisTimeEstimateProps } from './AnalysisTimeEstimate';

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
  ChannelStats,     // SOW-074
  LoadTestPageState,
  TrafficTypeOption,
  LoadTestPreset,  // SOW-027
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
  BUILT_IN_PRESETS,  // SOW-027
  getPresetById,     // SOW-027
  calculatePlanAnalysisTime,  // SOW-106 R4
} from './types';

// SOW-031: Plot constants
export {
  CHANNEL_COLORS,
  THROUGHPUT_Y_STEPS,
  DEFAULT_THROUGHPUT_Y_MAX,
  THROUGHPUT_WINDOW_SIZE,
  THROUGHPUT_PLOT_HEIGHT,
  THROUGHPUT_PLOT_PADDING,
} from './constants';

// SOW-035: Plot utilities for adaptive visualization
export {
  detectPlotMode,
  getPlotModeLabel,
  getPlotModeYAxisLabel,
  hasLidarTraffic,
  hasVideoTraffic,
} from './plotUtils';
