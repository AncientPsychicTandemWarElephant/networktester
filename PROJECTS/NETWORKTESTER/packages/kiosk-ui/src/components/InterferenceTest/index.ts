// SOW-019: Interference Test components index
// SOW-026: Using shared DiagramPanel
export * from './types';
export { WarningBanner, type WarningBannerProps } from './WarningBanner';
export { FeedbackButtons, type FeedbackButtonsProps } from './FeedbackButtons';
export { ChannelStatusTable, type ChannelStatusTableProps } from './ChannelStatusTable';
export { ChannelControlPopup, type ChannelControlPopupProps } from './ChannelControlPopup';

// SOW-026: Re-export shared DiagramPanel for convenience
export { DiagramPanel, type DiagramPanelProps } from '../shared/DiagramPanel';

// Legacy exports (kept for backward compatibility)
export { InterferenceSlider, type InterferenceSliderProps } from './InterferenceSlider';
export { TestLog, type TestLogProps } from './TestLog';
export { ResultsTimeline, type ResultsTimelineProps } from './ResultsTimeline';
export { TrafficIndicator, type TrafficIndicatorProps } from './TrafficIndicator';
