// SOW-062: Latency Distribution Histogram
// Shows jitter visibility via latency distribution

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

// SOW-062: Import unified type from ThroughputPlot
import type { MetricsSample } from './ThroughputPlot';

interface LatencyHistogramProps {
  data: MetricsSample[];
  bins?: number;
}

export function LatencyHistogram({ data, bins = 20 }: LatencyHistogramProps) {
  if (!data || data.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold text-lg mb-4">LATENCY DISTRIBUTION</h3>
        <div className="h-[200px] flex items-center justify-center text-gray-400">
          No latency data available
        </div>
      </div>
    );
  }

  // Extract all latency values
  const allLatency = data.flatMap((d) =>
    Object.values(d.channels || {}).map((ch) => ch.latency_ms || 0).filter((v) => v > 0)
  );

  if (allLatency.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold text-lg mb-4">LATENCY DISTRIBUTION</h3>
        <div className="h-[200px] flex items-center justify-center text-gray-400">
          No latency data available
        </div>
      </div>
    );
  }

  // Calculate histogram
  const minLatency = Math.min(...allLatency);
  const maxLatency = Math.max(...allLatency);
  const range = maxLatency - minLatency || 1;
  const binSize = range / bins;

  const histogram: { range: string; count: number; from: number; to: number }[] = [];
  for (let i = 0; i < bins; i++) {
    const from = minLatency + i * binSize;
    const to = minLatency + (i + 1) * binSize;
    const count = allLatency.filter((v) => v >= from && (i === bins - 1 ? v <= to : v < to)).length;
    histogram.push({
      range: `${from.toFixed(1)}-${to.toFixed(1)}`,
      count,
      from,
      to,
    });
  }

  // Calculate stats
  const mean = allLatency.reduce((a, b) => a + b, 0) / allLatency.length;
  const variance = allLatency.reduce((sum, v) => sum + Math.pow(v - mean, 2), 0) / allLatency.length;
  const stdDev = Math.sqrt(variance);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="latency-histogram">
      <h3 className="font-bold text-lg mb-4">LATENCY DISTRIBUTION</h3>
      <div className="h-[200px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={histogram} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis
              dataKey="range"
              stroke="#9ca3af"
              fontSize={10}
              interval="preserveStartEnd"
              tick={{ fontSize: 9 }}
            />
            <YAxis
              stroke="#9ca3af"
              label={{ value: 'Count', angle: -90, position: 'insideLeft', fill: '#9ca3af' }}
            />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151' }}
              formatter={(value: number, _name: string, props: { payload?: { from: number; to: number } }) => {
                const from = props.payload?.from ?? 0;
                const to = props.payload?.to ?? 0;
                return [`${value} samples`, `${from.toFixed(2)}-${to.toFixed(2)} ms`];
              }}
            />
            <Bar dataKey="count" fill="#3b82f6" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="flex gap-6 mt-2 text-sm text-gray-400">
        <span>Mean: <span className="text-white font-bold">{mean.toFixed(3)} ms</span></span>
        <span>Std Dev: <span className="text-white font-bold">{stdDev.toFixed(3)} ms</span></span>
        <span>Samples: <span className="text-white font-bold">{allLatency.length}</span></span>
      </div>
    </div>
  );
}

export type { LatencyHistogramProps };
