// SOW-019: Interference Test components index
// SOW-026: Using shared DiagramPanel
// SOW-027: Added MasterSlider for master level control
// SOW-075: Added FeedbackPanel, FeedbackLog, SystemSelector, InterferenceResults, constants
export * from './types';
export { WarningBanner, type WarningBannerProps } from './WarningBanner';
export { FeedbackButtons, type FeedbackButtonsProps } from './FeedbackButtons';
export { ChannelStatusTable, type ChannelStatusTableProps } from './ChannelStatusTable';
export { ChannelControlPopup, type ChannelControlPopupProps } from './ChannelControlPopup';
export { MasterSlider, type MasterSliderProps } from './MasterSlider';

// SOW-075: New components
export { FeedbackPanel, type FeedbackPanelProps } from './FeedbackPanel';
export { FeedbackLog, type FeedbackLogProps } from './FeedbackLog';
export { SystemSelector, type SystemSelectorProps } from './SystemSelector';
export { InterferenceResults, type InterferenceResultsProps, generateFeedbackCSV } from './InterferenceResults';
export { SYSTEMS_UNDER_TEST, FEEDBACK_SEVERITY_COLORS } from './constants';

// SOW-026: Re-export shared DiagramPanel for convenience
export { DiagramPanel, type DiagramPanelProps } from '../shared/DiagramPanel';
