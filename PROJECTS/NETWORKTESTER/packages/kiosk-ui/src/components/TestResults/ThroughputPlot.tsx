// SOW-062: Throughput Over Time Plot
// Line chart showing per-channel and aggregate throughput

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

// SOW-062: Unified metrics sample type with all metric fields
interface MetricsSample {
  timestamp_ms: number;
  channels: Record<string, {
    throughput_mbps?: number;
    loss_percent?: number;
    latency_ms?: number;
    jitter_ms?: number;
  }>;
  aggregate?: {
    throughput_mbps?: number;
    loss_percent?: number;
  };
}

interface ThroughputPlotProps {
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

export function ThroughputPlot({ data, channels }: ThroughputPlotProps) {
  if (!data || data.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold text-lg mb-4">THROUGHPUT OVER TIME</h3>
        <div className="h-[200px] flex items-center justify-center text-gray-400">
          No throughput data available
        </div>
      </div>
    );
  }

  // Transform data for recharts
  const chartData = data.map((sample) => {
    const point: Record<string, number> = {
      time: sample.timestamp_ms / 1000, // Convert to seconds
    };
    channels.forEach((ch) => {
      point[ch] = sample.channels?.[ch]?.throughput_mbps || 0;
    });
    point.aggregate = sample.aggregate?.throughput_mbps || 0;
    return point;
  });

  // Calculate stats
  const aggregateValues = data.map((d) => d.aggregate?.throughput_mbps || 0);
  const meanThroughput = aggregateValues.reduce((a, b) => a + b, 0) / aggregateValues.length;
  const maxThroughput = Math.max(...aggregateValues);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="throughput-plot">
      <h3 className="font-bold text-lg mb-4">THROUGHPUT OVER TIME</h3>
      <div className="h-[250px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis
              dataKey="time"
              stroke="#9ca3af"
              tickFormatter={(v: number) => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}`}
            />
            <YAxis stroke="#9ca3af" tickFormatter={(v: number) => `${v}`} label={{ value: 'Mbps', angle: -90, position: 'insideLeft', fill: '#9ca3af' }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151' }}
              labelFormatter={(v: string | number) => `Time: ${Math.floor(Number(v) / 60)}:${String(Math.floor(Number(v) % 60)).padStart(2, '0')}`}
              formatter={(value: number) => [`${value.toFixed(1)} Mbps`]}
            />
            <Legend />
            {channels.map((ch, i) => (
              <Line
                key={ch}
                type="monotone"
                dataKey={ch}
                stroke={CHANNEL_COLORS[i % CHANNEL_COLORS.length]}
                strokeWidth={1}
                dot={false}
              />
            ))}
            <Line
              type="monotone"
              dataKey="aggregate"
              stroke="#ffffff"
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={false}
              name="Total"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="flex gap-6 mt-2 text-sm text-gray-400">
        <span>Mean: <span className="text-white font-bold">{meanThroughput.toFixed(1)} Mbps</span></span>
        <span>Peak: <span className="text-white font-bold">{maxThroughput.toFixed(1)} Mbps</span></span>
      </div>
    </div>
  );
}

export type { ThroughputPlotProps, MetricsSample };
