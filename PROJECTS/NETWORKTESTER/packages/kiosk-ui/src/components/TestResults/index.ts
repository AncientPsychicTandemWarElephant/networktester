// SOW-020: Test Results components index
// SOW-027: Added HeadroomAnalysisPanel
// SOW-062: Added Results Page Redesign components
export * from './types';
export { ChannelActivityChart, type ChannelActivityChartProps } from './ChannelActivityChart';
export { SummaryPanel, type SummaryPanelProps } from './SummaryPanel';
export { EventLogPanel, type EventLogPanelProps } from './EventLogPanel';
export { EventMarker, type EventMarkerProps } from './EventMarker';
export { BidirectionalAnalysisPanel, type BidirectionalAnalysisPanelProps } from './BidirectionalAnalysisPanel';
export { HeadroomAnalysisPanel, type HeadroomAnalysisPanelProps } from './HeadroomAnalysisPanel'; // SOW-027

// SOW-062: New components for Results Page Redesign
export { PassFailBanner, type PassFailBannerProps } from './PassFailBanner';
export { HeaderInfo, type HeaderInfoProps, DEVICE_TYPES, type DeviceType } from './HeaderInfo';
export { MetricsCards, type MetricsCardsProps } from './MetricsCards';
export { PortDetailsTable, type PortDetailsTableProps, type PortResult } from './PortDetailsTable';
export { ThroughputPlot, type ThroughputPlotProps, type MetricsSample } from './ThroughputPlot';
export { PacketLossPlot, type PacketLossPlotProps } from './PacketLossPlot';
export { LatencyPlot, type LatencyPlotProps } from './LatencyPlot';
export { LatencyHistogram, type LatencyHistogramProps } from './LatencyHistogram';
export { FailureAnalysisPanel, type FailureAnalysisPanelProps, type PortFailure } from './FailureAnalysisPanel';
// SOW-063: Print Header
export { PrintHeader, type PrintHeaderProps } from './PrintHeader';
// SOW-079 Part F: Segment Results Panel (replaces PortDetailsTable for database results)
export { SegmentResultsPanel, type SegmentResultsPanelProps, type SegmentResult, type ChannelResult } from './SegmentResultsPanel';
// SOW-079 Part M: Export Menu with browser download options
export { ExportMenu, type ExportMenuProps } from './ExportMenu';
// SOW-081: Event-based Failure Analysis Grid
export { EventFailureGrid, type EventFailureGridProps } from './EventFailureGrid';
// SOW-082: Per-Segment Inline Plots
export { Sparkline, type SparklineProps } from './Sparkline';
export { VideoPlot } from './VideoPlot';
export { LidarPlot } from './LidarPlot';
export { Rs485Plot } from './Rs485Plot';
export { SegmentPlot, type SegmentPlotProps } from './SegmentPlot';
// SOW-107 REQ-4: Stress Test Report Card
export { StressTestReportCard, type StressTestReportCardProps } from './StressTestReportCard';
