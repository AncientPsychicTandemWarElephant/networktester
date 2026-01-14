// SOW-062: Latency Over Time Plot
// Shows latency trends throughout test

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

// SOW-062: Import unified type from ThroughputPlot
import type { MetricsSample } from './ThroughputPlot';

interface LatencyPlotProps {
  data: MetricsSample[];
  channels: string[];
}

const CHANNEL_COLORS = [
  '#3b82f6', // blue
  '#22c55e', // green
  '#f59e0b', // amber
  '#ef4444', // red
  '#8b5cf6', // purple
  '#06b6d4', // cyan
];

export function LatencyPlot({ data, channels }: LatencyPlotProps) {
  if (!data || data.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold text-lg mb-4">LATENCY OVER TIME</h3>
        <div className="h-[200px] flex items-center justify-center text-gray-400">
          No latency data available
        </div>
      </div>
    );
  }

  // Transform data for recharts
  const chartData = data.map((sample) => {
    const point: Record<string, number> = {
      time: sample.timestamp_ms / 1000,
    };
    channels.forEach((ch) => {
      point[ch] = sample.channels?.[ch]?.latency_ms || 0;
    });
    return point;
  });

  // Calculate stats
  const allLatency = data.flatMap((d) =>
    Object.values(d.channels || {}).map((ch) => ch.latency_ms || 0).filter((v) => v > 0)
  );
  const meanLatency = allLatency.length > 0 ? allLatency.reduce((a, b) => a + b, 0) / allLatency.length : 0;
  const sortedLatency = [...allLatency].sort((a, b) => a - b);
  const p95 = sortedLatency[Math.floor(sortedLatency.length * 0.95)] || 0;
  const p99 = sortedLatency[Math.floor(sortedLatency.length * 0.99)] || 0;
  const maxLatency = Math.max(...allLatency, 0);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="latency-plot">
      <h3 className="font-bold text-lg mb-4">LATENCY OVER TIME</h3>
      <div className="h-[200px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis
              dataKey="time"
              stroke="#9ca3af"
              tickFormatter={(v: number) => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}`}
            />
            <YAxis
              stroke="#9ca3af"
              tickFormatter={(v: number) => `${v.toFixed(1)}`}
              label={{ value: 'ms', angle: -90, position: 'insideLeft', fill: '#9ca3af' }}
            />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151' }}
              labelFormatter={(v: string | number) => `Time: ${Math.floor(Number(v) / 60)}:${String(Math.floor(Number(v) % 60)).padStart(2, '0')}`}
              formatter={(value: number) => [`${value.toFixed(3)} ms`]}
            />
            <Legend />
            {channels.map((ch, i) => (
              <Line
                key={ch}
                type="monotone"
                dataKey={ch}
                stroke={CHANNEL_COLORS[i % CHANNEL_COLORS.length]}
                strokeWidth={1.5}
                dot={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="flex gap-6 mt-2 text-sm text-gray-400">
        <span>Mean: <span className="text-white font-bold">{meanLatency.toFixed(3)} ms</span></span>
        <span>P95: <span className="text-white font-bold">{p95.toFixed(3)} ms</span></span>
        <span>P99: <span className="text-yellow-400 font-bold">{p99.toFixed(3)} ms</span></span>
        <span>Max: <span className="text-red-400 font-bold">{maxLatency.toFixed(3)} ms</span></span>
      </div>
    </div>
  );
}

export type { LatencyPlotProps };
