// SOW-017: Production Test Components - Exports
// SOW-026: Renamed Port → Channel, using shared DiagramPanel

// Use shared DiagramPanel
export { DiagramPanel, type DiagramPanelProps } from '../shared/DiagramPanel';

export {
  ChannelStatusTable,
  type ChannelStatusTableProps,
} from './ChannelStatusTable';
export {
  ChannelSelectionPopup,
  type ChannelSelectionPopupProps,
} from './ChannelSelectionPopup';

// Types
export type {
  ChannelTestState,
  ChannelResult,
  ChannelStatus,
  LogEntry,
  TrafficType,
  ChannelConfig,
} from './types';

// Legacy exports for backward compatibility - can be removed if not used elsewhere
export { ResultOverlay, type ResultOverlayProps } from './ResultOverlay';
export {
  CurrentTestPanel,
  OverallProgressPanel,
  type CurrentTestProps,
  type OverallProgressProps,
} from './TestProgress';
