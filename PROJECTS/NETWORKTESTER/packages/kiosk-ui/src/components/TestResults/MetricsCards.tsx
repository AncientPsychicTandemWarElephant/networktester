// SOW-062: Key Metrics Cards Component
// Displays 4 summary metric cards

interface MetricCard {
  label: string;
  value: string | number;
  unit?: string;
  highlight?: boolean;
}

interface MetricsCardsProps {
  testType: 'load' | 'interference';
  // Load test metrics
  aggregateMbps?: number;
  peakMbps?: number;
  packetLossPercent?: number;
  duration?: number;
  // Interference test metrics
  headroomPercent?: number;
  breakingPoint?: number | null;
  feedbackCount?: number;
}

export function MetricsCards({
  testType,
  aggregateMbps = 0,
  peakMbps = 0,
  packetLossPercent = 0,
  duration = 0,
  headroomPercent,
  breakingPoint,
  feedbackCount = 0,
}: MetricsCardsProps) {
  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    if (mins === 0) return `${secs}s`;
    return `${mins}m ${secs}s`;
  };

  const cards: MetricCard[] =
    testType === 'load'
      ? [
          {
            label: 'Aggregate',
            value: aggregateMbps.toFixed(1),
            unit: 'Mbps',
          },
          {
            label: 'Peak',
            value: peakMbps.toFixed(1),
            unit: 'Mbps',
          },
          {
            label: 'Packet Loss',
            value: packetLossPercent.toFixed(3),
            unit: '%',
            highlight: packetLossPercent > 0.1,
          },
          {
            label: 'Duration',
            value: formatDuration(duration),
          },
        ]
      : [
          {
            label: 'Headroom',
            value: headroomPercent !== undefined ? headroomPercent.toFixed(0) : '—',
            unit: '%',
          },
          {
            label: 'Breaking Point',
            value: breakingPoint !== null && breakingPoint !== undefined ? breakingPoint : '—',
            unit: breakingPoint !== null && breakingPoint !== undefined ? '%' : undefined,
          },
          {
            label: 'Feedback',
            value: feedbackCount,
            unit: 'responses',
          },
          {
            label: 'Duration',
            value: formatDuration(duration),
          },
        ];

  return (
    <div className="grid grid-cols-4 gap-4" data-testid="metrics-cards">
      {cards.map((card, index) => (
        <div
          key={index}
          className={`
            bg-card border border-card-border rounded-lg p-4 text-center
            ${card.highlight ? 'border-red-500' : ''}
          `}
          data-testid={`metric-card-${index}`}
        >
          <div className="text-2xl font-bold">
            {card.value}
            {card.unit && <span className="text-sm text-gray-400 ml-1">{card.unit}</span>}
          </div>
          <div className="text-sm text-gray-400">{card.label}</div>
        </div>
      ))}
    </div>
  );
}

export type { MetricsCardsProps };
