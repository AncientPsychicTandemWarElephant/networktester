// SOW-082: Router component for traffic type plots

import { VideoPlot } from './VideoPlot';
import { LidarPlot } from './LidarPlot';
import { Rs485Plot } from './Rs485Plot';
import type { SegmentPlotData } from './types';

export interface SegmentPlotProps {
  channel: string;
  trafficType: string;
  plotData?: SegmentPlotData;
}

export function SegmentPlot({ channel, trafficType, plotData }: SegmentPlotProps) {
  if (!plotData || plotData.type === 'bulk' || !plotData.metrics) {
    return null;
  }

  const lowerType = trafficType.toLowerCase();

  if (lowerType.includes('video') && plotData.type === 'video') {
    return <VideoPlot channel={channel} metrics={plotData.metrics} />;
  }

  if (lowerType.includes('lidar') && plotData.type === 'lidar') {
    return <LidarPlot channel={channel} metrics={plotData.metrics} />;
  }

  if (lowerType.includes('rs485') && plotData.type === 'rs485') {
    return <Rs485Plot channel={channel} metrics={plotData.metrics} />;
  }

  return null;
}
