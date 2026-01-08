// SOW-017: Production Test Components - Exports

export { DiagramPanel, type DiagramPanelProps } from './DiagramPanel';
export {
  PortStatusTable,
  type PortStatusTableProps,
} from './PortStatusTable';
export {
  PortSelectionPopup,
  type PortSelectionPopupProps,
} from './PortSelectionPopup';

// Types
export type {
  PortState,
  PortResult,
  PortStatus,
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
