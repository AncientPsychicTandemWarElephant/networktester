// SOW-019: Interference Test components index
export * from './types';
export { WarningBanner, type WarningBannerProps } from './WarningBanner';
export { FeedbackButtons, type FeedbackButtonsProps } from './FeedbackButtons';
export { DiagramPanel, type DiagramPanelProps } from './DiagramPanel';
export { ChannelStatusTable, type ChannelStatusTableProps } from './ChannelStatusTable';
export { ChannelControlPopup, type ChannelControlPopupProps } from './ChannelControlPopup';

// Legacy exports (kept for backward compatibility)
export { InterferenceSlider, type InterferenceSliderProps } from './InterferenceSlider';
export { TestLog, type TestLogProps } from './TestLog';
export { ResultsTimeline, type ResultsTimelineProps } from './ResultsTimeline';
export { TrafficIndicator, type TrafficIndicatorProps } from './TrafficIndicator';
