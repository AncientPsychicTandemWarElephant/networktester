// SOW-062: Packet Loss Over Time Plot
// Shows when/where packet loss occurred

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts';

// SOW-062: Import unified type from ThroughputPlot
import type { MetricsSample } from './ThroughputPlot';

interface PacketLossPlotProps {
  data: MetricsSample[];
  channels: string[];
  threshold?: number; // Default 0.1%
}

const CHANNEL_COLORS = [
  '#3b82f6', // blue
  '#22c55e', // green
  '#f59e0b', // amber
  '#ef4444', // red
  '#8b5cf6', // purple
  '#06b6d4', // cyan
];

export function PacketLossPlot({ data, channels, threshold = 0.1 }: PacketLossPlotProps) {
  if (!data || data.length === 0) {
    return (
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold text-lg mb-4">PACKET LOSS OVER TIME</h3>
        <div className="h-[200px] flex items-center justify-center text-gray-400">
          No packet loss data available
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
      point[ch] = sample.channels?.[ch]?.loss_percent || 0;
    });
    point.aggregate = sample.aggregate?.loss_percent || 0;
    return point;
  });

  // Calculate stats
  const allLoss = data.flatMap((d) =>
    Object.values(d.channels || {}).map((ch) => ch.loss_percent || 0)
  );
  const maxLoss = Math.max(...allLoss, 0);
  const avgLoss = allLoss.length > 0 ? allLoss.reduce((a, b) => a + b, 0) / allLoss.length : 0;

  // Determine Y-axis max
  const yMax = Math.max(maxLoss * 1.2, threshold * 2, 0.5);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="packet-loss-plot">
      <h3 className="font-bold text-lg mb-4">PACKET LOSS OVER TIME</h3>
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
              domain={[0, yMax]}
              tickFormatter={(v: number) => `${v.toFixed(2)}`}
              label={{ value: '%', angle: -90, position: 'insideLeft', fill: '#9ca3af' }}
            />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151' }}
              labelFormatter={(v: string | number) => `Time: ${Math.floor(Number(v) / 60)}:${String(Math.floor(Number(v) % 60)).padStart(2, '0')}`}
              formatter={(value: number) => [`${value.toFixed(4)}%`]}
            />
            <Legend />
            <ReferenceLine y={threshold} stroke="#ef4444" strokeDasharray="3 3" label={{ value: 'Threshold', fill: '#ef4444', fontSize: 10 }} />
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
        <span>Avg: <span className={`font-bold ${avgLoss > threshold ? 'text-red-400' : 'text-white'}`}>{avgLoss.toFixed(4)}%</span></span>
        <span>Max: <span className={`font-bold ${maxLoss > threshold ? 'text-red-400' : 'text-white'}`}>{maxLoss.toFixed(4)}%</span></span>
        <span>Threshold: <span className="text-red-400 font-bold">{threshold}%</span></span>
      </div>
    </div>
  );
}

export type { PacketLossPlotProps };
